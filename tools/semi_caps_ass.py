"""English boxes over the Japanese captions burned into the Seminar lecture movies.
Input script/en/semi_caps.tsv (movie, first_s, last_s, x0 y0 x1 y1 in 640x360 frame pixels, kind, ja, en, note;
read from the one-frame-per-second pictures of tools/semi_frames.py). For each caption:
- its pixels = where the reference frame (middle second) differs from the frame a second before it appears, inside
  the given box -> the box is tightened to them (+ margin);
- exact frames: the whole movie is decoded small (320x180 grey); the caption is on screen where that area is closer
  to the reference than to the frame before (score < 0.5), searched around first_s / last_s;
- a black box over it with the English, written to script/en/movie_extra/<movie>.ass (merged with the speech
  subtitles by tools/movie_ass.py).
usage: python -X utf8 tools/semi_caps_ass.py [movie ...]   (writes work/movies/semi_caps_check/<movie>.txt too)"""
import csv, glob, os, subprocess, sys
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "ps3")]
FF = "D:/claude/SubtitleEdit-Windows-x64/SpeechToText/Purfview-Faster-Whisper-XXL/ffmpeg.exe"
FR = os.path.join(ROOT, "work", "movies", "semi_frames")
FPS = 30000 / 1001
W, H = 320, 180            # decode size for timing

HEADER = """[Script Info]
; Seminar lecture {movie}: English over the Japanese captions burned into the picture (title cards, name plates,
; info bars, topic captions), each on a black box over the caption. Made by tools/semi_caps_ass.py from
; script/en/semi_caps.tsv - edit that, not this file.
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: CapBox,Arial,20,&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Cap,Arial,28,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
CRAWL = 560   # px per second of the scrolling staff credits (measured ~280 px/s on 640-wide frames)
COLOUR = {"topic": "&H0080FFC0&"}   # topic captions: light green text like most originals; others white

def rows():
    with open(os.path.join(ROOT, "script", "en", "semi_caps.tsv"), encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["movie"].startswith("#"): continue
            for k in ("first_s", "last_s", "x0", "y0", "x1", "y1"): r[k] = int(r[k])
            yield r

def jpg(movie, s):
    p = os.path.join(FR, movie, f"s{s + 1:04d}.jpg")
    return np.asarray(Image.open(p).convert("L"), dtype=np.float32) if os.path.exists(p) else None

def decode(movie):
    """whole movie as (n, 180, 320) uint8 grey, from the original disc"""
    import build, iso_extract, movies, pamf_mux
    tmp = os.path.join(ROOT, "work", "movies", "semi_caps_check", "_" + movie)
    with open(build.ORIG, "rb") as iso:
        movies.extract(iso, iso_extract.files(iso), movie, tmp + ".PAM")
    es = pamf_mux.parse(tmp + ".PAM")["es"]; os.remove(tmp + ".PAM")
    v = tmp + (".m2v" if pamf_mux.is_mpeg2(es) else ".h264"); open(v, "wb").write(es)
    raw = subprocess.run([FF, "-v", "error", "-i", v, "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    os.remove(v)
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W)

def tighten(r):
    """the given box (the readers' boxes are tight; the automatic tightening below mis-cut sliding plates)"""
    return (r["x0"], r["y0"], r["x1"], r["y1"]), (r["first_s"] + r["last_s"]) // 2

def tighten_auto(r):
    """caption pixels (640x360) inside the given box: where the middle frame differs from the second before"""
    mid = (r["first_s"] + r["last_s"]) // 2
    ref, pre = jpg(r["movie"], mid), jpg(r["movie"], r["first_s"] - 1)
    x0, y0, x1, y1 = r["x0"], r["y0"], r["x1"], r["y1"]
    if pre is None: return (x0, y0, x1, y1), mid
    m = np.abs(ref - pre)[y0:y1, x0:x1] > 40
    ys, xs = np.where(m)
    if len(xs) < 30: return (x0, y0, x1, y1), mid           # nothing clear: keep the given box
    return (x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1), mid

def frames_on(V, r, box, mid):
    """first and last frame on which any part of the caption shows. Only the caption's own pixels count (where the
    middle frame differs from the clean picture 2 s before first_s), so motion around it does not; the caption
    shows while those pixels differ from the clean picture before (start) / after (end) by > 1/4 of its contrast."""
    x0, y0, x1, y1 = [v // 2 for v in box]
    x1, y1 = max(x1, x0 + 2), max(y1, y0 + 2)
    reg = lambda n: V[min(max(n, 0), len(V) - 1), y0:y1, x0:x1].astype(np.float32)
    ref = reg(round(mid * FPS + FPS / 2))
    n_pre, n_post = round((r["first_s"] - 2) * FPS), round((r["last_s"] + 2) * FPS)
    pre, post = reg(n_pre), reg(n_post)
    m = (np.abs(ref - pre) > 30) & (np.abs(ref - post) > 30) & (np.abs(pre - post) < 20)   # background unchanged there
    if m.sum() < 8: m = np.ones_like(ref, bool)
    d = lambda x, y: np.abs(x - y)[m].mean()
    bpre, bpost = d(pre, ref) + 1e-3, d(post, ref) + 1e-3
    a = round(r["first_s"] * FPS)
    show = lambda n, clean, base: (lambda x: d(x, clean) / base > 0.1 and d(x, ref) < 0.93 * base)(reg(n))
    lo, hi = round((r["first_s"] - (0.3 if r["kind"] == "title" else 1)) * FPS), round((r["last_s"] + 2.5) * FPS)   # fades take < 1 s (the frame list runs ~1 s early at the end, so +2.5); title text comes with the logo after a white flash
    while a > max(lo, 0) and show(a - 1, pre, bpre): a -= 1
    b = min(round(r["last_s"] * FPS), len(V) - 1)
    while b < min(hi, len(V) - 1) and show(b + 1, post, bpost): b += 1
    return a, b, min(bpre, bpost)

def ts(t):
    t = max(0.0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def main():
    allr = list(rows()); names = sys.argv[1:] or sorted({r["movie"] for r in allr})
    out = os.path.join(ROOT, "work", "movies", "semi_caps_check"); os.makedirs(out, exist_ok=True)
    for movie in names:
        rs = [r for r in allr if r["movie"] == movie]
        if not rs: continue
        V = decode(movie); ev = []; log = []
        crawl = [r for r in rs if r["kind"] == "crawl"]
        if crawl:   # staff credits scrolling right to left along the bottom: one black band, English scrolling on it
            t0, t1 = min(r["first_s"] for r in crawl) - 0.2, max(r["last_s"] for r in crawl) + 1.0
            Y0, Y1 = min(r["y0"] for r in crawl) * 2, max(r["y1"] for r in crawl) * 2; yc = (Y0 + Y1) / 2
            ev.append(f"Dialogue: 2,{ts(t0)},{ts(t1)},CapBox,,0,0,0,,{{\\pos(0,0)\\p1}}m 0 {Y0} l 1280 {Y0} l 1280 {Y1} l 0 {Y1}{{\\p0}}")
            for r in crawl:
                tc = (r["first_s"] + r["last_s"] + 1) / 2 + 0.18      # centre crosses x=640 (measured 100 px late)
                a, b = max(tc - 2.6, t0), min(tc + 2.6, t1)            # across the whole width, inside the band
                xa, xb = 640 - CRAWL * (a - tc), 640 - CRAWL * (b - tc)
                ev.append(f"Dialogue: 3,{ts(a)},{ts(b)},Cap,,0,0,0,,{{\\move({xa:.0f},{yc:.0f},{xb:.0f},{yc:.0f})\\fs22}}{r['en']}")
                log.append(f"crawl {a}-{b}s  {r['en']}")
        timed = []
        for r in rs:
            if r["kind"] == "crawl": continue
            box, mid = tighten(r)
            timed.append([r, box, *frames_on(V, r, box, mid)])
        for t in timed:     # a caption replaced by another in the same place ends where the next one starts
            for u in timed:
                (x0, y0, x1, y1), (u0, v0, u1, v1) = t[1], u[1]
                if u is not t and x0 < u1 and u0 < x1 and y0 < v1 and v0 < y1 and t[2] < u[2] <= t[3]:
                    t[3] = u[2] - 1
        for r, box, a, b, base in timed:
            X0, Y0, X1, Y1 = [v * 2 for v in box]
            X0, Y0, X1, Y1 = X0 - 6, Y0 - 5, X1 + 6, Y1 + 5
            lines = r["en"].split("\\N"); n = len(lines)
            fs = min((Y1 - Y0) / n * 0.78, 34)
            longest = max(len(l) for l in lines)
            need = longest * 0.56 * fs + 20                                # Arial Bold ~0.56 em per character
            if X1 - X0 < need:        # too narrow for the English: widen evenly (kept on screen), then shrink the text
                cx = (X0 + X1) / 2; half = min(need, 1260) / 2
                cx = min(max(cx, 10 + half), 1270 - half); X0, X1 = cx - half, cx + half
                fs = min(fs, (X1 - X0 - 20) / (longest * 0.56))
            fs = max(fs, 16)
            col = COLOUR.get(r["kind"], "")
            t0, t1 = a / FPS - 0.01, (b + 1) / FPS - 0.01
            ev.append(f"Dialogue: 2,{ts(t0)},{ts(t1)},CapBox,,0,0,0,,{{\\pos(0,0)\\p1}}m {X0:.0f} {Y0:.0f} l {X1:.0f} {Y0:.0f} l {X1:.0f} {Y1:.0f} l {X0:.0f} {Y1:.0f}{{\\p0}}")
            ev.append(f"Dialogue: 3,{ts(t0)},{ts(t1)},Cap,,0,0,0,,{{\\pos({(X0 + X1) / 2:.0f},{(Y0 + Y1) / 2:.0f})\\fs{fs:.0f}" + (f"\\c{col}" if col else "") + f"}}{r['en']}")
            log.append(f"{r['first_s']}-{r['last_s']}s -> frames {a}-{b} ({t0:.2f}-{t1:.2f} s) box {X0:.0f},{Y0:.0f},{X1:.0f},{Y1:.0f} fs {fs:.0f} base {base:.0f}  {r['en']}")
        with open(os.path.join(ROOT, "script", "en", "movie_extra", movie + ".ass"), "w", encoding="utf-8") as f:
            f.write(HEADER.format(movie=movie) + "\n".join(ev) + "\n")
        open(os.path.join(out, movie + ".txt"), "w", encoding="utf-8").write("\n".join(log) + "\n")
        print(movie, len(rs), "captions", flush=True)

if __name__ == "__main__":
    main()
