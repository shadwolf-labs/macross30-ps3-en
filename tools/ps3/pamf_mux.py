"""Rebuild a PS3 PAMF movie with a new video stream, keeping the original audio packets.
Game-independent: H.264 (checked on Megazone 23 movies, PAMF0041, H.264 I/P only + LPCM) and MPEG-2 with B
pictures (Macross 30, + ATRAC3plus; chosen automatically when the video starts with a sequence header; the MPEG-2
rules - GOP index, mid-GOP timestamps, SCR - are in Macross 30's NOTES.md "PAMF with MPEG-2 video" and in mux()).
The description below is the H.264 case.

Layout of the originals (all packs exactly 2048 bytes, pack header with constant mux rate):
- each GOP starts a new pack: [pack hdr][0xBB system header][0xBF GOP index][0xE0 PES with PTS+DTS+ext]
  GOP index = 01 E0, u16 x4 "pack count from the GOP start to the end of the 1st..4th reference picture",
  4 zero bytes, u16 len (= 2 + 4n), u16 n (pictures in GOP), n x u32 (0x800000 | picture size in bytes,
  measured from its access unit delimiter).
- then packs of one 0xE0 PES (no timestamps, except: the PES in which frame 16, 32, ... of the GOP starts
  gets PTS+DTS of that frame - a timestamp at least every ~0.5 s; frames are 3003 ticks apart, PTS = DTS+6006) or one audio PES (copied as they were); the last video pack of a
  GOP is completed with a 0xBE padding PES.
The new video must have the same number of frames and the same GOP starts (same timestamps per GOP).

  python -X utf8 -I tools/ps3/pamf_mux.py ORIG.pam NEW.h264 OUT.pam   (OUT padded to the size of ORIG)
  python -X utf8 -I tools/ps3/pamf_mux.py --selftest ORIG.pam         (remux ORIG's own video, compare)"""
import bisect, re, struct, sys
PENDING = True    # MPEG-2 mid-GOP timestamp: any picture after the target may take it

PACK = 2048
FRAME = 3003      # 29.97 fps in 90 kHz ticks


def scr_of(b):
    return (((b[0] >> 3) & 7) << 30 | (b[0] & 3) << 28 | b[1] << 20 | (b[2] >> 3) << 15 | (b[2] & 3) << 13
            | b[3] << 5 | b[4] >> 3)


def scr_bytes(v, ext=0):
    return bytes([0x44 | ((v >> 30) & 7) << 3 | (v >> 28) & 3, (v >> 20) & 0xFF,
                  ((v >> 15) & 0x1F) << 3 | 4 | (v >> 13) & 3, (v >> 5) & 0xFF, (v & 0x1F) << 3 | 4 | (ext >> 7) & 3,
                  (ext & 0x7F) << 1 | 1])


def full_scr(p):
    b = p[4:10]; return scr_of(b) * 300 + ((b[4] & 3) << 7 | b[5] >> 1)


def ts_of(b):
    return ((b[0] >> 1) & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | b[4] >> 1


def ts_bytes(v, prefix):
    return bytes([prefix << 4 | ((v >> 30) & 7) << 1 | 1, (v >> 22) & 0xFF, ((v >> 15) & 0x7F) << 1 | 1,
                  (v >> 7) & 0xFF, (v & 0x7F) << 1 | 1])


def parse(path):
    """-> dict(header, packs=[(sids, bytes)], es, gops=[dict(es_off, pts, dts, ext, sysh)], audio=[...])"""
    d = open(path, "rb").read()
    hdr = d[:PACK]; size = struct.unpack(">I", d[12:16])[0]
    packs, es, gops, audio, scr0 = [], bytearray(), [], [], None
    for k in range(size):
        p = d[PACK * (k + 1):PACK * (k + 2)]
        assert p[:4] == b"\0\0\1\xba", (path, k)
        if scr0 is None: scr0 = scr_of(p[4:10]); scr0_full = full_scr(p); pack_tail = p[10:14]
        j = 14 + (p[13] & 7); sids = []
        while j < PACK and p[j:j + 3] == b"\0\0\1":
            sid = p[j + 3]; ln = struct.unpack(">H", p[j + 4:j + 6])[0]; sids.append(sid)
            if sid == 0xBB: sysh = p[j:j + 6 + ln]
            if sid == 0xE0:
                hl = p[j + 8]
                if p[j + 7] & 0xC0 == 0xC0 and 0xBF in sids:
                    gops.append(dict(es_off=len(es), pts=ts_of(p[j + 9:j + 14]), dts=ts_of(p[j + 14:j + 19]),
                                     hdrdata=p[j + 6:j + 9 + hl], sysh=sysh))
                es += p[j + 9 + hl:j + 6 + ln]
            if sid == 0xBD:
                audio.append(dict(pack=p, es_pos=len(es), pts=ts_of(p[j + 9:j + 14]) if p[j + 7] & 0x80 else None))
            j += 6 + ln
        packs.append((tuple(sids), p))
    return dict(data=d, header=hdr, size=size, packs=packs, es=bytes(es), gops=gops, audio=audio, scr0=scr0,
                scr0_full=scr0_full, pack_tail=pack_tail)


def is_mpeg2(es):
    """True if the video is MPEG-2 (starts with a sequence header), False for H.264 (Annex-B)."""
    return es[:4] == b"\0\0\1\xb3"


def access_units(es):
    """Split the video into pictures in decode order -> [(start, end, type)].
    H.264: split at access unit delimiters, type = primary_pic_type (0 = I).
    MPEG-2: a picture runs from its picture start code (00 00 01 00), or from the sequence / GOP header just
    before it, to the next picture; type = picture_coding_type (1 = I, 2 = P, 3 = B)."""
    if is_mpeg2(es): return _access_units_m2v(es)
    starts = []
    for m in re.finditer(b"\x00\x00\x01\x09", es):
        s = m.start()
        if s > 0 and es[s - 1] == 0: s -= 1        # 4-byte start code
        starts.append((s, es[m.start() + 4] >> 5))
    assert starts and starts[0][0] == 0, "stream must start with an access unit delimiter"
    return [(s, (starts[i + 1][0] if i + 1 < len(starts) else len(es)), t) for i, (s, t) in enumerate(starts)]


def _access_units_m2v(es):
    starts = []; hdr = None
    for m in re.finditer(b"\x00\x00\x01[\x00\xb3\xb8]", es):
        c = es[m.start() + 3]
        if c == 0:
            starts.append((m.start() if hdr is None else hdr, (es[m.start() + 5] >> 3) & 7)); hdr = None
        elif hdr is None: hdr = m.start()
    assert starts and starts[0][0] == 0, "stream must start with a sequence header"
    return [(s, (starts[i + 1][0] if i + 1 < len(starts) else len(es)), t) for i, (s, t) in enumerate(starts)]


def m2v_temporal_refs(es, aus):
    """temporal_reference (display position in its GOP) of each MPEG-2 picture."""
    out = []
    for a, b, _ in aus:
        p = es.index(b"\0\0\1\0", a, b); out.append(es[p + 4] << 2 | es[p + 5] >> 6)
    return out


def gop_index(sizes, is_ref, ref_end_packs, types=None):
    """GOP index (0xBF private stream 2). H.264: picture entries 0x800000 | size, unused reference slots 0.
    MPEG-2 (types given): entries picture_coding_type << 29 | size, unused reference slots 0xFFFF."""
    n = len(sizes)
    if types is None:
        refs = (list(ref_end_packs) + [0, 0, 0, 0])[:4]; ents = [0x800000 | s for s in sizes]
    else:
        refs = (list(ref_end_packs) + [0xFFFF] * 4)[:4]; ents = [t << 29 | s for t, s in zip(types, sizes)]
    body = b"\x01\xe0" + b"".join(struct.pack(">H", r) for r in refs) + b"\0\0\0\0"
    body += struct.pack(">HH", 2 + 4 * n, n) + b"".join(struct.pack(">I", e) for e in ents)
    return body


def mux(orig, new_es):
    """orig = parse(ORIG); new_es = video (H.264 Annex-B, or MPEG-2 if the original is MPEG-2) with the same
    frame count and I frames at the GOP starts (MPEG-2: I frames with the same temporal_reference)."""
    m2 = is_mpeg2(orig["es"])
    assert m2 == is_mpeg2(new_es), "new video must use the same codec as the original"
    old_aus = access_units(orig["es"]); new_aus = access_units(new_es)
    assert len(old_aus) == len(new_aus), f"frame count differs: {len(old_aus)} vs {len(new_aus)}"
    gop_first = [next(i for i, a in enumerate(old_aus) if a[0] == g["es_off"]) for g in orig["gops"]]
    for gi, i in enumerate(gop_first):
        assert new_aus[i][2] == (1 if m2 else 0), f"new video: frame {i} (GOP {gi} start) is not an I frame"
    if m2:
        old_tr = m2v_temporal_refs(orig["es"], old_aus); new_tr = m2v_temporal_refs(new_es, new_aus)
        for gi, i in enumerate(gop_first):     # the GOP's first PES keeps the original PTS of its I frame
            assert old_tr[i] == new_tr[i], f"new video: GOP {gi} I frame has another display position"
    # audio placement: each audio pack followed a certain byte of the old video; put it after the byte at the
    # same relative place (same frame, same fraction of the frame) of the new video
    old_starts = [a[0] for a in old_aus]
    import bisect
    for a in orig["audio"]:
        f = max(0, bisect.bisect_left(old_starts, a["es_pos"]) - 1)
        os_, oe = old_aus[f][0], old_aus[f][1]; ns, ne = new_aus[f][0], new_aus[f][1]
        a["thr"] = ns + (a["es_pos"] - os_) * (ne - ns) / max(1, oe - os_)

    out = []                       # (kind, payload bytes without pack header)
    ai = 0; audio = orig["audio"]
    bounds = gop_first + [len(new_aus)]
    for gi in range(len(orig["gops"])):
        g = orig["gops"][gi]; f0, f1 = bounds[gi], bounds[gi + 1]
        aus = new_aus[f0:f1]; data = new_es[aus[0][0]:aus[-1][1]]
        sizes = [b - a for a, b, _ in aus]
        if m2:
            types = [t for _, _, t in aus]; is_ref = [t != 3 for t in types]
            disp0 = g["pts"] - old_tr[f0] * FRAME      # display time of temporal_reference 0 of this GOP
        else:
            types = None; is_ref = [True] * len(aus)  # I/P only (checked: no B frames in these streams)
        # cut video into packs; remember for each frame end which pack (counted from GOP start, incl. audio)
        first_hdr = g["hdrdata"]                    # flags, hl, PTS, DTS, extension (copied)
        index_len = 6 + len(gop_index(sizes, is_ref, [0, 0, 0, 0], types))
        # timestamps in the middle of the GOP. H.264: the PES in which frame 16, 32, ... starts. MPEG-2: the first
        # PES whose first starting picture is shown 16 (32, ...) or more frames after the GOP's I frame; it gets
        # that picture's PTS/DTS
        stamped = list(range(16, len(aus), 16)); next_thr = 16; rel = [a[0] - aus[0][0] for a in aus]
        sysh = g["sysh"]
        pos = 0; packs_g = []; first = True; frame_at = []
        while pos < len(data):
            # audio packs that came before this much video in the original
            while ai < len(audio) and audio[ai]["thr"] <= aus[0][0] + pos and not first:
                packs_g.append(("A", audio[ai])); ai += 1
            room = PACK - 14 - (len(sysh) + index_len if first else 0) - 6 - len(first_hdr if first else b"\x81\x00\x00")
            hdrdata = first_hdr if first else b"\x81\x00\x00"; cut = False
            if not first:     # a frame 16, 32, ... starting in this packet gets a timestamp
                room0 = PACK - 14 - 6 - 13
                if m2:
                    # q = first picture (decode order) shown >= next_thr frames after the I picture
                    q = next((i for i in range(len(aus)) if new_tr[f0 + i] - new_tr[f0] >= next_thr), None)
                    mid = [i for i in range(len(aus)) if pos <= rel[i] and rel[i] + 3 <= pos + room0][:1]
                    if q is not None and mid and mid[0] >= q and (PENDING or new_tr[f0 + mid[0]] - new_tr[f0] >= next_thr):
                        next_thr += 16
                        while new_tr[f0 + mid[0]] - new_tr[f0] >= next_thr: next_thr += 16
                    else:
                        mid = []
                        # still no timestamp 2 pictures after q: end this PES (padding) just before picture q + 2
                        # if another picture starts before it, so that q + 2 starts the next PES with a timestamp
                        if q is not None and q + 2 < len(aus) and pos < rel[q + 2] < pos + room and \
                                any(pos <= rel[i] < rel[q + 2] for i in range(len(aus))):
                            room = rel[q + 2] - pos; cut = True
                else: mid = [i for i in stamped if pos <= aus[i][0] - aus[0][0] < pos + room0]
                if mid:
                    dts = g["dts"] + mid[0] * FRAME
                    pts = disp0 + new_tr[f0 + mid[0]] * FRAME if m2 else dts + (g["pts"] - g["dts"])
                    hdrdata = (b"\x81\xc0\x0a" + ts_bytes(pts, 3) + ts_bytes(dts, 1) if pts != dts else
                               b"\x81\x80\x05" + ts_bytes(pts, 2))     # B picture: PTS only
                    room = PACK - 14 - 6 - len(hdrdata)
            chunk = data[pos:pos + room]
            gap = room - len(chunk)
            if 0 < gap < 8 and m2:          # gap too small for a padding packet with >= 2 bytes: MPEG-2 originals
                hdrdata = hdrdata[:2] + bytes([hdrdata[2] + gap]) + hdrdata[3:] + b"\xff" * gap   # stuff the header
            elif 0 < gap < 6 and len(chunk) > 6:
                chunk = chunk[:-6]                            # leave the last 6 bytes for the next packet
            pes = b"\0\0\1\xe0" + struct.pack(">H", len(hdrdata) + len(chunk)) + hdrdata + chunk
            packs_g.append(("V", pes, first, pos, pos + len(chunk), gap > 0 or cut))
            pos += len(chunk); first = False
        while ai < len(audio) and audio[ai]["thr"] <= aus[0][0] + pos:
            packs_g.append(("A", audio[ai])); ai += 1
        # reference picture end positions (index of the pack holding its last byte, from the GOP's first pack = 0)
        ends = []; acc = 0
        for s, r in zip(sizes, is_ref):
            acc += s
            if not r: continue
            if len(ends) == 4: break
            n = 0
            for k, p in enumerate(packs_g):
                if p[0] == "V" and p[3] < acc <= p[4]: n = k; break
            ends.append(n)
        idx = gop_index(sizes, is_ref, ends, types)
        for k, p in enumerate(packs_g):
            if p[0] == "A": out.append(("A", p[1]["pack"])); continue
            body = (sysh + b"\0\0\1\xbf" + struct.pack(">H", len(idx)) + idx if p[2] else b"") + p[1]
            out.append(("V", body, p[5] or k == max(i for i, q in enumerate(packs_g) if q[0] == "V")))
    while ai < len(audio): out.append(("A", audio[ai]["pack"])); ai += 1
    # assemble packs. SCR (27 MHz): an audio pack keeps its original SCR (it may have to move later if the
    # new video needs more packs before it). H.264: a video pack is the previous pack's SCR + one pack at the
    # mux rate. MPEG-2 (Macross 30 originals): all packs sit on a grid of one pack at the mux rate (SCR multiple
    # of the step); a video pack goes in the first free slot (never slot 0) at or after DTS - lead of the
    # picture holding its last byte (a pack ended early with padding/stuffing, as the GOP's last one: of the
    # next picture), like a real-time encoder's output; lead = 0.75 s or 1 s, measured from the original
    # (m2v_lead). A pack is held back further while the video buffer is full (same as H.264).
    rate = orig["pack_tail"][0] << 14 | orig["pack_tail"][1] << 6 | orig["pack_tail"][2] >> 2   # 50 bytes/s
    step = PACK * 27000000 // (rate * 50)
    # video buffer model: frame i leaves the buffer at its DTS
    dts27 = []
    for gi, g in enumerate(orig["gops"]):
        dts27 += [(g["dts"] + i * FRAME) * 300 for i in range(bounds[gi + 1] - bounds[gi])]
    ends = [e for _, e, _ in new_aus]
    lead = m2v_lead(orig, step) if m2 else 0
    def slot(t): return -(-t // step) * step
    bmax = orig.get("bmax") or video_buffer_peak(orig)
    res = bytearray(orig["header"]); cur = None; sent = 0; late = []
    for k, (kind, body, *gop_end) in enumerate(out):
        if kind == "A":
            a = full_scr(body); cur = a if cur is None or a > cur + step else cur + step
            p = bytearray(body); p[4:10] = scr_bytes(cur // 300, cur % 300); res += p; continue
        n = _video_bytes(body)
        if m2:
            f = bisect.bisect_left(ends, sent + n) + (1 if gop_end[0] else 0)
            f = min(f, len(dts27) - 1)               # the last pack of the movie: no next picture to wait for
            cur = max(step, slot(dts27[f] - lead)) if cur is None else max(cur + step, slot(dts27[f] - lead))
        else:
            cur = orig["scr0_full"] if cur is None else cur + step
        # wait until enough frames have been decoded for this pack to fit in the buffer
        i = bisect.bisect_right(dts27, cur)
        while sent + n - (ends[i - 1] if i else 0) > bmax:
            cur = slot(dts27[i]) if m2 else dts27[i]; i += 1
        sent += n
        # this pack must arrive before the frame it completes is decoded
        f = bisect.bisect_left(ends, sent)
        if f < len(dts27) and cur > dts27[f]: late.append((k, f, (cur - dts27[f]) / 27e6))
        v, ext = cur // 300, cur % 300
        p = b"\0\0\1\xba" + scr_bytes(v, ext) + orig["pack_tail"] + body
        if len(p) < PACK:
            pad = PACK - len(p)
            if pad < 6: raise ValueError("padding < 6")
            p += b"\0\0\1\xbe" + struct.pack(">H", pad - 6) + b"\xff" * (pad - 6)
        assert len(p) == PACK; res += p
    if late: raise ValueError(f"{len(late)} video packs would arrive after their decode time, first {late[0]}")
    npacks = len(out)
    res[12:16] = struct.pack(">I", npacks)
    return bytes(res), npacks


def m2v_lead(orig, step):
    """How long before its DTS a picture's last pack may be sent in the original (27 MHz ticks), fitted to the
    original's SCRs (see mux): the largest DTS - SCR of any video pack (0.75 s or 1 s in Macross 30)."""
    if "lead" in orig: return orig["lead"]
    aus = access_units(orig["es"]); ends = [e for _, e, _ in aus]
    gf = [next(i for i, a in enumerate(aus) if a[0] == g["es_off"]) for g in orig["gops"]] + [len(aus)]
    dts = []
    for gi, g in enumerate(orig["gops"]): dts += [(g["dts"] + i * FRAME) * 300 for i in range(gf[gi + 1] - gf[gi])]
    vid = [k for k, (s, p) in enumerate(orig["packs"]) if 0xE0 in s]
    nxt = {a: b for a, b in zip(vid, vid[1:])}
    lo = -10 ** 18; sent = 0
    for k, (sids, p) in enumerate(orig["packs"]):
        v = full_scr(p)
        if 0xE0 in sids:
            sent += _video_bytes(p[14 + (p[13] & 7):])
            f = bisect.bisect_left(ends, sent)
            if 0xBE in sids or (k in nxt and 0xBF in orig["packs"][nxt[k]][0]): f += 1   # ended early
            if f < len(dts):
                lo = max(lo, dts[f] - v)                                    # v >= dts - lead
    # (packs sent later than that were held back by the video buffer: only the earliest sending counts)
    q = -(-lo // 6750000) * 6750000                  # a multiple of 0.25 s within one pack time: take that
    orig["lead"] = q if q - lo < step else lo if lo > 0 else 20250000
    return orig["lead"]


def _video_bytes(body):
    n = 0; j = 0
    while j < len(body) and body[j:j + 3] == b"\0\0\1":
        ln = struct.unpack(">H", body[j + 4:j + 6])[0]
        if body[j + 3] == 0xE0: n += ln - 3 - body[j + 8]
        j += 6 + ln
    return n


def video_buffer_peak(orig):
    """Largest amount of video waiting in the decoder buffer in the original (bytes)."""
    aus = access_units(orig["es"]); ends = [e for _, e, _ in aus]
    gf = [next(i for i, a in enumerate(aus) if a[0] == g["es_off"]) for g in orig["gops"]] + [len(aus)]
    dts = []
    for gi, g in enumerate(orig["gops"]): dts += [(g["dts"] + i * FRAME) * 300 for i in range(gf[gi + 1] - gf[gi])]
    sent = 0; peak = 0
    for _, p in orig["packs"]:
        n = _video_bytes(p[14 + (p[13] & 7):])
        if n:
            i = bisect.bisect_right(dts, full_scr(p)); sent += n; peak = max(peak, sent - (ends[i - 1] if i else 0))
    return peak


def _frame_of(aus, pos, f0):
    base = aus[0][0]
    for i, (a, b, _) in enumerate(aus):
        if a - base <= pos < b - base: return i
    return len(aus) - 1


def build(orig_path, es_path, out_path):
    o = parse(orig_path); new = open(es_path, "rb").read()
    data, n = mux(o, new)
    full = len(o["data"])
    if len(data) > full: raise ValueError(f"new movie too big by {len(data) - full} bytes: lower the bitrate")
    open(out_path, "wb").write(data + b"\0" * (full - len(data)))
    return n, o["size"]


def selftest(path):
    o = parse(path); data, n = mux(o, o["es"]); r = parse_bytes(data)
    print(f"{path}: {'MPEG-2' if is_mpeg2(o['es']) else 'H.264'}, packs: original {o['size']}, remux {n}")
    # compare GOP index packets
    gi_o = [_bf(p) for s, p in o["packs"] if 0xBF in s]; gi_n = [x for x in map(_bf, r) if x is not None]
    same = sum(a == b for a, b in zip(gi_o, gi_n)); print(f"  GOP index packets identical: {same}/{len(gi_o)}")
    for a, b in zip(gi_o, gi_n):
        if a != b: print("    orig", a[:12].hex(), " new", b[:12].hex()); break
    print("  video ES identical:", parse_bytes_es(data) == o["es"])
    same = sum(a[1] == b for a, b in zip(o["packs"], r))
    same_noscr = sum(a[1][:4] + a[1][10:] == b[:4] + b[10:] for a, b in zip(o["packs"], r))
    print(f"  packs byte-identical: {same}/{o['size']} (ignoring the SCR: {same_noscr})")
    full = data + b"\0" * (len(o["data"]) - len(data))
    print("  whole file identical:", full == o["data"])


def _bf(p):
    """Payload of the pack's 0xBF GOP index packet, or None."""
    j = 14 + (p[13] & 7)
    while j < PACK and p[j:j + 3] == b"\0\0\1":
        ln = struct.unpack(">H", p[j + 4:j + 6])[0]
        if p[j + 3] == 0xBF: return p[j + 6:j + 6 + ln]
        if p[j + 3] not in (0xBB, 0xBF): return None
        j += 6 + ln
    return None


def parse_bytes(data):
    n = struct.unpack(">I", data[12:16])[0]; return [data[PACK * (k + 1):PACK * (k + 2)] for k in range(n)]


def parse_bytes_es(data):
    es = bytearray()
    for p in parse_bytes(data):
        j = 14 + (p[13] & 7)
        while j < PACK and p[j:j + 3] == b"\0\0\1":
            sid = p[j + 3]; ln = struct.unpack(">H", p[j + 4:j + 6])[0]
            if sid == 0xE0: hl = p[j + 8]; es += p[j + 9 + hl:j + 6 + ln]
            j += 6 + ln
    return bytes(es)


if __name__ == "__main__":
    if sys.argv[1] == "--selftest":
        for f in sys.argv[2:]: selftest(f)
    else: print("packs new/original:", build(*sys.argv[1:4]))
