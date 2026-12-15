"""Burn subtitles into a PS3 PAMF movie: decode its video, draw an .ass subtitle file on it, re-encode in the
same shape as the original, then remux with the original audio (pamf_mux) at the original file size.
- H.264 originals: x264, same frames, I frames at the same GOP starts, no B frames, High@4.1, 4 slices,
  2 refs, HRD timing SEI, BT.709.
- MPEG-2 originals (chosen automatically): ffmpeg's mpeg2video, two passes; the second pass gets the
  original's picture types (I/P/B per frame, in display order) through the first pass's statistics file, so
  every GOP has the same length and the same I/P/B pattern (an I picture inside a GOP, which ffmpeg can only
  write as a new GOP, becomes a P picture). Same profile/level, matrices, DC precision, quantiser type,
  VBV buffer, max bitrate field, colour flags, aspect code, time codes; vbv_delay 0xFFFF as the originals.

  python -X utf8 -I tools/ps3/pamf_burn.py ORIG.PAM SUBS.ass OUT.PAM [workdir] [--kbps N]
--kbps: video bitrate (default: as much as fits in the original file size). The rest of the file is zero
padding, so a lower bitrate means a smaller patch.
Needs ffmpeg with libass, and libx264 (H.264) or mpeg2video (MPEG-2), on PATH."""
import os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pamf_mux as M


def ff_path(p):
    """Path inside an ffmpeg filter argument: forward slashes, ':' escaped."""
    return os.path.abspath(p).replace("\\", "/").replace(":", "\\:")


def burn(orig_path, ass_path, out_path, work, overlay=None, crf=None, kbps=None):
    """overlay = (png path, x expression, y expression): a picture laid over the video before the subtitles,
    moved per frame (ffmpeg overlay expressions, n = frame number), e.g. a scrolling credits roll.
    kbps = video bitrate (default: fill the original file size)."""
    os.makedirs(work, exist_ok=True)
    o = M.parse(orig_path)
    if M.is_mpeg2(o["es"]): return burn_m2v(o, ass_path, out_path, work, overlay, kbps)
    aus = M.access_units(o["es"])
    gop_first = [next(i for i, a in enumerate(aus) if a[0] == g["es_off"]) for g in o["gops"]]
    nframes = len(aus)
    src = os.path.join(work, "orig.h264"); open(src, "wb").write(o["es"])
    dur = nframes * 1001 / 30000
    budget = len(o["data"]) - M.PACK                       # bytes available for packs
    audio_bytes = len(o["audio"]) * M.PACK
    # video bitrate target: what the original video used, minus a margin for pack overhead
    vbytes = budget - audio_bytes
    kbps = kbps or int(vbytes * 8 / dur / 1000 * 0.90)
    # I frames exactly at the original GOP starts: a list of times, each just before its frame (a long
    # -force_key_frames expr: fails to parse for movies with many GOPs; x264's qpfile is ignored by ffmpeg)
    force = ",".join(f"{max(0, i * 1001 / 30000 - 0.002):.4f}" for i in gop_first)
    out_es = os.path.join(work, "new.h264")
    for attempt in range(4):
        x264 = ("ref=2:bframes=0:slices=4:aud=1:nal-hrd=vbr:pic-struct=1:keyint=9999:min-keyint=9999:scenecut=0:"
                f"vbv-maxrate={min(kbps * 2, 38000)}:vbv-bufsize={min(kbps * 2, 38000)}:"
                "colorprim=bt709:transfer=bt709:colormatrix=bt709:sar=1/1")
        inputs = ["-r", "30000/1001", "-f", "h264", "-i", src]
        chain = "[0:v]"
        if overlay:
            inputs += ["-i", overlay[0]]
            chain += f"[1:v]overlay=x='{overlay[1]}':y='{overlay[2]}':eval=frame:eof_action=repeat"
        else: chain += "null"
        if ass_path: chain += f",subtitles='{ff_path(ass_path)}'"
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs + [
               "-filter_complex", chain + "[v]", "-map", "[v]", "-frames:v", str(nframes),
               "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.1", "-pix_fmt", "yuv420p",
               "-preset", "slow"] + (["-crf", str(crf)] if crf else ["-b:v", f"{kbps}k"]) + ["-force_key_frames", force,
               "-x264-params", x264, "-r", "30000/1001", "-f", "h264", out_es]
        subprocess.run(cmd, check=True)
        try:
            data, n = M.mux(o, open(out_es, "rb").read())
        except ValueError as e:
            print(f"  {kbps} kbps: {e}"); kbps = int(kbps * 0.85); crf = None; continue
        if len(data) <= len(o["data"]):
            open(out_path, "wb").write(data + b"\0" * (len(o["data"]) - len(data)))
            print(f"  {os.path.basename(out_path)}: {nframes} frames, {'crf %s' % crf if crf else '%d kbps' % kbps}, packs {n}/{o['size']}")
            return True
        print(f"  {kbps} kbps: too big by {len(data) - len(o['data'])} bytes"); kbps = int(kbps * 0.9); crf = None
    raise SystemExit("could not fit the movie")


ZIGZAG = [0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7,
          14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39,
          46, 53, 60, 61, 54, 47, 55, 62, 63]


class Bits:
    def __init__(self, b): self.v = int.from_bytes(b, "big"); self.n = len(b) * 8
    def __call__(self, off, k): return (self.v >> (self.n - off - k)) & ((1 << k) - 1)


def m2v_info(es):
    """Sequence-level settings of an MPEG-2 stream (first sequence header, its extensions, first picture)."""
    s = es.index(b"\0\0\1\xb3"); r = Bits(es[s + 4:s + 4 + 140])
    i = dict(width=r(0, 12), height=r(12, 12), aspect=r(24, 4), frc=r(28, 4), bitrate400=r(32, 18),
             vbv16k=r(51, 10))
    o = 63
    def matrix(o):
        if not r(o - 1, 1): return None, o
        zz = [r(o + 8 * k, 8) for k in range(64)]; nat = [0] * 64
        for k, z in enumerate(zz): nat[ZIGZAG[k]] = z
        return nat, o + 512
    i["intra"], o = matrix(o); i["inter"], o = matrix(o + 1)
    x = es.index(b"\0\0\1\xb5", s); r = Bits(es[x + 4:x + 10])
    i.update(profile=r(4, 8) >> 4 & 7, level=r(4, 8) & 15, progressive=r(12, 1))
    g = es.index(b"\0\0\1\xb8", s); r = Bits(es[g + 4:g + 8])
    i.update(drop=r(0, 1), tc=(r(1, 5), r(6, 6), r(13, 6), r(19, 6)))
    p = es.index(b"\0\0\1\0", s); x = es.index(b"\0\0\1\xb5", p); r = Bits(es[x + 4:x + 9])
    i.update(dc=r(20, 2), qst=r(27, 1), ivlc=r(28, 1), alt=r(29, 1))
    d = es.find(b"\0\0\1\xb5", s, p)
    while d >= 0 and es[d + 4] >> 4 != 2: d = es.find(b"\0\0\1\xb5", d + 4, p)
    if d >= 0:
        r = Bits(es[d + 4:d + 12]); i.update(video_format=r(4, 3), colour=r(8, 8) if r(7, 1) else None)
    return i


def m2v_display_types(es, aus, gop_first):
    """Picture type (1 I, 2 P, 3 B) of each frame in display order. I pictures that do not start a GOP
    become P (ffmpeg starts a new GOP at every I picture)."""
    tr = M.m2v_temporal_refs(es, aus); out = {}; base = 0
    bounds = list(gop_first) + [len(aus)]
    for gi in range(len(gop_first)):
        f0, f1 = bounds[gi], bounds[gi + 1]
        for i in range(f0, f1):
            t = aus[i][2]
            out[base + tr[i]] = 2 if t == 1 and i != f0 else t
        base += max(tr[f0:f1]) + 1
    assert sorted(out) == list(range(len(aus))), "temporal references do not cover every frame"
    return [out[k] for k in range(len(aus))]


def m2v_patch(es, info):
    """Write the original's aspect code in every sequence header and vbv_delay 0xFFFF in every picture."""
    b = bytearray(es)
    for m in re.finditer(b"\x00\x00\x01\xb3", es): b[m.start() + 7] = info["aspect"] << 4 | b[m.start() + 7] & 15
    for m in re.finditer(b"\x00\x00\x01\x00", es):
        j = m.start() + 4               # tref 10 bits, type 3 bits, vbv_delay 16 bits
        v = int.from_bytes(b[j:j + 4], "big") | 0xFFFF << 3; b[j:j + 4] = v.to_bytes(4, "big")
    return bytes(b)


def burn_m2v(o, ass_path, out_path, work, overlay=None, kbps=None):
    es = o["es"]; aus = M.access_units(es)
    gop_first = [next(i for i, a in enumerate(aus) if a[0] == g["es_off"]) for g in o["gops"]]
    nframes = len(aus); info = m2v_info(es)
    types = m2v_display_types(es, aus, gop_first)
    tr = M.m2v_temporal_refs(es, aus); disp_first = []; base = 0
    for gi, f0 in enumerate(gop_first):          # display position of each GOP's first I picture
        f1 = (gop_first + [nframes])[gi + 1]; disp_first.append(base + tr[f0]); base += max(tr[f0:f1]) + 1
    src = os.path.join(work, "orig.m2v"); open(src, "wb").write(es)
    dur = nframes * 1001 / 30000
    budget = len(o["data"]) - M.PACK - len(o["audio"]) * M.PACK
    auto = not kbps
    kbps = kbps or int(budget * 8 / dur / 1000 * 0.985)     # packing overhead ~1%
    maxrate = info["bitrate400"] * 400; bufsize = info["vbv16k"] * 16384
    kbps = min(kbps, maxrate // 1000)
    force = ",".join(f"{max(0, d * 1001 / 30000 - 0.002):.4f}" for d in disp_first)
    inputs = ["-r", "30000/1001", "-f", "mpegvideo", "-i", src]
    chain = "[0:v]"
    if overlay:
        inputs += ["-i", overlay[0]]
        chain += f"[1:v]overlay=x='{overlay[1]}':y='{overlay[2]}':eval=frame:eof_action=repeat"
    else: chain += "null"
    if ass_path: chain += f",subtitles='{M_ff(ass_path)}'"
    tc = info["tc"]; tcs = f"{tc[0]:02d}:{tc[1]:02d}:{tc[2]:02d}{';' if info['drop'] else ':'}{tc[3]:02d}"
    enc = ["-c:v", "mpeg2video", "-profile:v", str(info["profile"]), "-level:v", str(info["level"]),
           "-pix_fmt", "yuv420p", "-maxrate", str(maxrate), "-bufsize", str(bufsize), "-bf", "2", "-b_strategy", "0",
           "-g", "1000", "-sc_threshold", "1000000000", "-intra_dc_precision", str(info["dc"]),
           "-non_linear_quant", str(info["qst"]), "-intra_vlc", str(info["ivlc"]), "-alternate_scan", str(info["alt"]),
           "-mbd", "rd", "-trellis", "1", "-cmp", "2", "-subcmp", "2", "-qmin", "1", "-lmin", "118", "-qmax", "28" if info["qst"] else "31",
           "-gop_timecode", tcs, "-force_key_frames", force, "-r", "30000/1001"]
    if info["intra"]: enc += ["-intra_matrix", ",".join(map(str, info["intra"]))]
    if info["inter"]: enc += ["-inter_matrix", ",".join(map(str, info["inter"]))]
    if info.get("colour") is not None:
        enc += ["-seq_disp_ext", "1", "-video_format", str(info["video_format"])]
        if info["colour"] == 1: enc += ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
    log = os.path.join(work, "pass")
    def run(pass_no, rate, out):
        cmd = (["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs +
               ["-filter_complex", chain + "[v]", "-map", "[v]", "-frames:v", str(nframes)] + enc +
               ["-b:v", f"{rate}k", "-pass", str(pass_no), "-passlogfile", log] +
               (["-f", "null", "-"] if pass_no == 1 else ["-f", "mpeg2video", out]))
        subprocess.run(cmd, check=True)
    run(1, kbps, None)
    # second pass: the original's picture types, by display number ("in:") in the statistics file
    st = log + "-0.log"; lines = open(st).read().split(";")
    for k, l in enumerate(lines):
        m = re.search(r"in:(\d+)", l)
        if m: lines[k] = re.sub(r"type:\d", "type:%d" % types[int(m.group(1))], l)
    open(st, "w").write(";".join(lines))
    out_es = os.path.join(work, "new.m2v")
    for attempt in range(5):
        run(2, kbps, out_es)
        new = m2v_patch(open(out_es, "rb").read(), info)
        nau = M.access_units(new)
        got = m2v_display_types(new, nau, [i for i, a in enumerate(nau) if new[a[0] + 3] != 0])
        if got != types or len(nau) != nframes:
            bad = next((k for k in range(min(len(got), nframes)) if got[k] != types[k]), None)
            raise SystemExit(f"new video has another shape: {len(nau)} frames, first type difference at frame {bad}")
        open(out_es, "wb").write(new)
        try:
            data, n = M.mux(o, new)
        except ValueError as e:
            print(f"  {kbps} kbps: {e}"); kbps = int(kbps * 0.9); continue
        if len(data) <= len(o["data"]):
            open(out_path, "wb").write(data + b"\0" * (len(o["data"]) - len(data)))
            vb = len(new) * 8 / dur / 1000
            print(f"  {os.path.basename(out_path)}: {nframes} frames, target {kbps} kbps, got {vb:.0f} kbps, "
                  f"packs {n}/{o['size']} ({n * M.PACK + M.PACK} bytes used of {len(o['data'])})")
            return True
        over = len(data) - len(o["data"])
        print(f"  {kbps} kbps: too big by {over} bytes")
        if not auto: raise SystemExit("the movie does not fit at this bitrate")
        kbps = int(kbps * min(0.99, len(o["data"]) / len(data) * 0.995))
    raise SystemExit("could not fit the movie")


def M_ff(p): return ff_path(p)


if __name__ == "__main__":
    a = sys.argv[1:]; kbps = None
    if "--kbps" in a: k = a.index("--kbps"); kbps = int(a[k + 1]); del a[k:k + 2]
    burn(a[0], a[1], a[2], a[3] if len(a) > 3 else os.path.splitext(a[2])[0] + "_work", kbps=kbps)
