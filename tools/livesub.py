"""Live movie subtitles (DECISIONS 27): the movies stay untouched; the game program draws our subtitles onto each
decoded movie picture (tools/livesub_asm.py, hook in the movie player). This tool turns the finished subtitle files
(work/movies/subs/<movie>.ass, the same ones the burned movies were made from) into compact data the program reads
from the movie table (gop_movie strComment):
  - one script per movie: events (start, end, fades, motion) with draw commands (boxes, text lines already laid
    out: font, position, colours), in the record of that movie;
  - one font bank (all glyph pictures, 2-bit fill + 2-bit outline, run-length coded) in R_MOVIEANIME_3401 (the
    short field clip 401, which has no speech).
Strings in the table must be zero-free UTF-8, so numbers are written in a 64-letter alphabet (no backslash).
usage: python -X utf8 tools/livesub.py [preview MOVIE T]   -> work/livesub/livesub.json (+ preview png)"""
import json, os, re, sys
from PIL import Image, ImageDraw, ImageFont
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUBS = os.path.join(ROOT, "work", "movies", "subs")
OUT = os.path.join(ROOT, "work", "livesub")
FONTDIR = "C:/Windows/Fonts/"
FONTFILES = {("Arial", 1, 0): "arialbd.ttf", ("Arial", 0, 0): "arial.ttf", ("Verdana", 1, 0): "verdanab.ttf",
             ("Segoe UI Black", 1, 1): "seguibli.ttf", ("Segoe UI Black", 1, 0): "seguibl.ttf"}
GLYPHS = [chr(c) for c in range(0x20, 0x7f)] + ["\u25b7"]   # 96 glyphs: ASCII + the topic arrow (code 0x7f)
BANK_RECORD = "R_MOVIEANIME_3401"

# ---- 64-letter alphabet ------------------------------------------------------------------------------------------
def e6(v):
    assert 0 <= v < 64, v
    return chr(0x30 + v) if v < 44 else chr(0x31 + v)   # 0x30..0x5b, 0x5d..0x70 (no backslash)
def num(v, k):
    assert 0 <= v < 64 ** k, (v, k)
    return "".join(e6((v >> (6 * (k - 1 - i))) & 63) for i in range(k))
def snum(v, k): return num(v + (64 ** k) // 2, k)

# ---- colours: ASS &HAABBGGRR -> limited-range BT.709 YUV -------------------------------------------------------------
def yuv(r, g, b):
    r, g, b = r / 255, g / 255, b / 255
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return (round(16 + 219 * y), round(128 + 224 * (b - y) / 1.8556), round(128 + 224 * (r - y) / 1.5748))
def ass_col(s):
    v = int(s.strip("&H").rstrip("&"), 16)
    return (v & 0xff, (v >> 8) & 0xff, (v >> 16) & 0xff), (v >> 24) & 0xff   # (r, g, b), ass alpha (0 = opaque)

# ---- fonts ----------------------------------------------------------------------------------------------------------
class Atlas:
    """One font at one pixel size with one outline width; glyph pictures for GLYPHS."""
    def __init__(self, file, size, outline):
        self.file, self.size, self.outline = file, size, outline
        probe = ImageFont.truetype(FONTDIR + file, 1000); a, d = probe.getmetrics()
        self.em = size * 1000 / (a + d) if size > 0 else -size   # ASS font size = ascent + descent (libass); <0: em

        self.font = ImageFont.truetype(FONTDIR + file, round(self.em))
        self.asc, self.desc = self.font.getmetrics()
        self.glyphs = {}
    def adv(self, ch): return self.font.getlength(ch if ch != "\x7f" else "\u25b7")
    def glyph(self, ch):
        if ch in self.glyphs: return self.glyphs[ch]
        c = "\u25b7" if ch == "\x7f" else ch
        pad = self.outline + 4; w = int(self.adv(c)) + 2 * pad + int(self.em * 1.3); h = self.asc + self.desc + 2 * pad
        fill = Image.new("L", (w, h)); ImageDraw.Draw(fill).text((pad, pad + self.asc), c, font=self.font, fill=255, anchor="ls")
        out = Image.new("L", (w, h))
        if self.outline:
            ImageDraw.Draw(out).text((pad, pad + self.asc), c, font=self.font, fill=255, anchor="ls",
                                     stroke_width=self.outline, stroke_fill=255)
        f = (np.asarray(fill).astype(int) * 3 + 127) // 255; o = (np.asarray(out).astype(int) * 3 + 127) // 255
        m = (f > 0) | (o > 0)
        if not m.any(): g = (0, 0, 0, 0, np.zeros((0, 0), int))
        else:
            ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            g = (x0 - pad, y0 - (pad + self.asc), x1 - x0, y1 - y0, (f[y0:y1, x0:x1] << 2) | o[y0:y1, x0:x1])
        self.glyphs[ch] = g; return g
    def encode(self):
        """Glyph table (96 x 13 letters: data offset 3, advance in 1/4 px 2, x0 2, y0 2, w 2, h 2) + RLE data."""
        table, data = [], []
        for ch in GLYPHS:
            code = "\x7f" if ch == "\u25b7" else ch
            x0, y0, w, h, px = self.glyph(code)
            off = sum(len(d) for d in data)
            table.append(num(off, 3) + num(round(self.adv(ch) * 4), 2) + snum(x0, 2) + snum(y0, 2) + num(w, 2) + num(h, 2))
            toks, prev, run = [], 0, 0
            for v in px.flatten().tolist():
                if v == prev and run < 48: run += 1; continue
                if run: toks.append(e6(15 + run)); run = 0
                if v == prev: run = 1; continue
                toks.append(e6(v)); prev = v
            if run: toks.append(e6(15 + run))
            data.append("".join(toks))
        return "".join(table) + "".join(data)

ATLASES = {}
def atlas(file, size, outline):
    k = (file, size, outline)
    if k not in ATLASES: ATLASES[k] = Atlas(*k)
    return ATLASES[k]

# ---- ASS reading ----------------------------------------------------------------------------------------------------
def ts(s):
    h, m, x = s.split(":"); return round((int(h) * 3600 + int(m) * 60 + float(x)) * 100)   # centiseconds
def read_ass(path):
    styles, events = {}, []
    for line in open(path, encoding="utf-8-sig"):
        line = line.rstrip("\n")
        if line.startswith("Style:"):
            f = [x.strip() for x in line[6:].split(",")]
            styles[f[0]] = dict(font=f[1], size=float(f[2]), col=ass_col(f[3]), ocol=ass_col(f[5]), bold=f[7] == "-1",
                                italic=f[8] == "-1", outline=float(f[16]), align=int(f[18]), ml=int(f[19]), mr=int(f[20]), mv=int(f[21]))
        elif line.startswith("Dialogue:"):
            f = line[9:].split(",", 9)
            events.append(dict(layer=int(f[0]), t0=ts(f[1]), t1=ts(f[2]), style=f[3].strip(), mv=int(f[7]), text=f[9]))
    return styles, events

def movie_size(name):
    return (640, 368) if name.upper().startswith("SEMI") else (1280, 720)

# ---- layout -> draw commands ----------------------------------------------------------------------------------------
def convert(name):
    styles, evs = read_ass(os.path.join(SUBS, name + ".ass"))
    W, H = movie_size(name); sx, sy = W / 1280, H / 720
    out = []
    for ev in evs:
        st = styles[ev["style"]]; txt = ev["text"]
        tags = "".join(re.findall(r"{([^}]*)}", txt)); body = re.sub(r"{[^}]*}", "", txt)
        pos = re.search(r"\\pos\(([-\d.]+),([-\d.]+)\)", tags)
        mv = re.search(r"\\move\(([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)\)", tags)
        fad = re.search(r"\\fad\((\d+),(\d+)\)", tags)
        fs = re.search(r"\\fs([\d.]+)", tags); col = re.search(r"\\c(&H[0-9A-Fa-f]+&)", tags)
        fin, fout = (int(fad.group(1)) // 10, int(fad.group(2)) // 10) if fad else (0, 0)
        dx = dy = 0
        if mv:
            x0, y0, x1, y1 = map(float, mv.groups()); pos = None; px, py = x0, y0; dx, dy = round((x1 - x0) * sx), round((y1 - y0) * sy)
        elif pos: px, py = map(float, pos.groups())
        else: px = py = None
        cmds = []
        rgb, aa = ass_col(col.group(1)) if col else st["col"]
        opac = round(256 * (255 - st["col"][1]) / 255)
        if "\\p1" in tags:   # a drawing: our boxes are rectangles "m x y l x y l x y l x y"
            pts = list(map(float, re.findall(r"[-\d.]+", body)))
            xs, ys = pts[0::2], pts[1::2]
            ox, oy = (px or 0), (py or 0)
            x0, x1 = round((min(xs) + ox) * sx), round((max(xs) + ox) * sx); y0, y1 = round((min(ys) + oy) * sy), round((max(ys) + oy) * sy)
            Y, U, V = yuv(*rgb)
            cmds.append("R" + snum(x0, 3) + snum(y0, 3) + num(x1 - x0, 2) + num(y1 - y0, 2) + num(Y, 2) + num(U, 2) + num(V, 2) + num(opac, 2))
        else:
            size = float(fs.group(1)) if fs else st["size"]
            key = (st["font"], 1 if st["bold"] else 0, 1 if st["italic"] else 0)
            a = atlas(FONTFILES[key], max(6, round(size * sy)), round(st["outline"] * sy))
            lines = body.replace("\u00a9", "(C)").replace("\u25b7", "\x7f").split("\\N")
            lh = a.asc + a.desc
            if pos or mv:   # alignment 5 (centre) at the given point (our Cap/Logo/Card styles)
                cx = px * sx; top = py * sy - lh * len(lines) / 2
            else:           # Sub: bottom centre, margin from the event or the style
                cx = W / 2; m = ev["mv"] or st["mv"]
                if st["align"] == 8 or "\\an8" in tags: top = m * sy
                else: top = H - m * sy - lh * len(lines)
            fY, fU, fV = yuv(*rgb); oY, oU, oV = yuv(*st["ocol"][0])
            for i, ln in enumerate(lines):
                width = sum(round(a.adv(c) * 4) for c in ln) / 4
                x = round(cx - width / 2); base = round(top + i * lh + a.asc)
                cmds.append("T" + e6(fid(a)) + snum(x, 3) + snum(base, 3) + num(fY, 2) + num(fU, 2) + num(fV, 2)
                            + num(oY, 2) + num(oU, 2) + num(oV, 2) + num(opac, 2) + num(len(ln), 2) + ln)
        out.append((ev["t0"], ev["layer"], event(ev["t0"], ev["t1"], fin, fout, dx, dy, cmds)))
    if name == "320": out += roll_events()
    return "".join(e for _, _, e in sorted(out, key=lambda e: e[:2]))

def event(t0, t1, fin, fout, dx, dy, cmds):
    body_s = num(t0, 3) + num(t1, 3) + num(fin, 2) + num(fout, 2) + snum(dx, 3) + snum(dy, 3) + "".join(cmds)
    return num(len(body_s) + 3, 3) + body_s

def roll_events():
    """Ending 320: the English staff roll (tools/roll320.py layout) as moving events, one per block (box + lines),
    scrolling up 2.22972 px per frame like the movie's own roll (roll y = screen y + 2.22972 * frame)."""
    import roll320
    boxes, texts = roll320.layout(); S = roll320.SPEED; FPS = 30000 / 1001; out = []
    WH = yuv(255, 255, 255); HD = yuv(*roll320.HEAD); GL = yuv(*roll320.GLOW); BK = yuv(0, 0, 0)
    for b in boxes:
        x0, y0, x1, y1 = [round(v) for v in b]; x0 += roll320.X0; x1 += roll320.X0
        n0 = max(0, (y0 - 720) / S); n1 = y1 / S + 1
        t0 = round(n0 * 100 / FPS); t1 = round(n1 * 100 / FPS); n0 = t0 * FPS / 100; n1 = t1 * FPS / 100
        sy0 = round(-S * n0); dy = round(-S * (n1 - n0))
        cmds = ["R" + snum(x0, 3) + snum(y0 + sy0, 3) + num(x1 - x0, 2) + num(y1 - y0, 2) + num(BK[0], 2) + num(BK[1], 2) + num(BK[2], 2) + num(256, 2)]
        for x, base, t, hd, cap in texts:
            if not (y0 <= base <= y1): continue
            em = roll320.font_for(cap).size
            a = atlas("verdanab.ttf", -em, 1); f = HD if hd else WH
            cmds.append("T" + e6(fid(a)) + snum(round(x) + roll320.X0, 3) + snum(base + sy0, 3) + num(f[0], 2) + num(f[1], 2) + num(f[2], 2)
                        + num(GL[0], 2) + num(GL[1], 2) + num(GL[2], 2) + num(256, 2) + num(len(t), 2) + t)
        out.append((t0, 0, event(t0, t1, 0, 0, 0, dy, cmds)))
    return out

FIDS = []
def fid(a):
    if a not in FIDS: FIDS.append(a)
    return FIDS.index(a)

def bank():
    """e6(count) + count x 3-letter offsets (from the bank start) + atlases."""
    parts = [a.encode() for a in FIDS]
    head = 1 + 3 * len(parts); offs, o = [], head
    for p in parts: offs.append(num(o, 3)); o += len(p)
    return e6(len(parts)) + "".join(offs) + "".join(parts)

def records():
    """{gop_movie record id: strComment} for every movie with subtitles + the font bank."""
    from gop import Gop
    g = Gop(open(os.path.join(ROOT, "work", "gop", "gop_movie.gop"), "rb").read())
    rec = {}
    for line in dump_rows(g):
        rid, fn = line[0], line[2]
        name = fn.split(".")[0].upper()
        if os.path.exists(os.path.join(SUBS, name + ".ass")): rec[rid] = convert(name)
    rec[BANK_RECORD] = bank()
    return rec

def dump_rows(g):
    rows = {}
    for r, fi, si in g.string_fields(): rows.setdefault(r, []).append(g.strings[si])
    return [rows[r] for r in sorted(rows)]

# ---- reference renderer (the same maths as the program), for checking ------------------------------------------------
def d6(c): o = ord(c); return o - 0x30 if o < 0x5c else o - 0x31
def rnum(s, i, k):
    v = 0
    for j in range(k): v = (v << 6) | d6(s[i + j])
    return v, i + k
def render(script, bankstr, t, frame):
    """frame: (Y, U, V) uint8 arrays; draws the events active at t (centiseconds) like the program does."""
    Y, U, V = [p.astype(int) for p in frame]; H, W = Y.shape
    nat = d6(bankstr[0]); aoff = [rnum(bankstr, 1 + 3 * k, 3)[0] for k in range(nat)]
    def blend(px, py, val, oc, fc, a):
        o, f = val & 3, val >> 2
        for w, c in ((o * 85 * a >> 8, oc), (f * 85 * a >> 8, fc)):
            if not w: continue
            Y[py, px] += (c[0] - Y[py, px]) * w >> 8
            if not (px & 1) and not (py & 1):
                U[py >> 1, px >> 1] += (c[1] - U[py >> 1, px >> 1]) * w >> 8; V[py >> 1, px >> 1] += (c[2] - V[py >> 1, px >> 1]) * w >> 8
    i = 0
    while i < len(script):
        ln, j = rnum(script, i, 3); end = i + ln; i = j
        t0, i = rnum(script, i, 3); t1, i = rnum(script, i, 3)
        if t0 > t: break
        if t >= t1: i = end; continue
        fin, i = rnum(script, i, 2); fout, i = rnum(script, i, 2)
        dx, i = rnum(script, i, 3); dy, i = rnum(script, i, 3); dx -= 64 ** 3 // 2; dy -= 64 ** 3 // 2
        a = 256
        if fin and t < t0 + fin: a = 256 * (t - t0) // fin
        if fout and t > t1 - fout: a = 256 * (t1 - t) // fout
        ox = dx * (t - t0) // (t1 - t0); oy = dy * (t - t0) // (t1 - t0)
        while i < end:
            c = script[i]; i += 1
            if c == "R":
                x, i = rnum(script, i, 3); y, i = rnum(script, i, 3); w, i = rnum(script, i, 2); h, i = rnum(script, i, 2)
                cy, i = rnum(script, i, 2); cu, i = rnum(script, i, 2); cv, i = rnum(script, i, 2); al, i = rnum(script, i, 2)
                x += ox - 64 ** 3 // 2; y += oy - 64 ** 3 // 2; wa = al * a >> 8
                for py in range(max(0, y), min(H, y + h)):
                    for px in range(max(0, x), min(W, x + w)):        # weight 0..256 (as the program)
                        Y[py, px] += (cy - Y[py, px]) * wa >> 8
                        if not (px | py) & 1:
                            U[py >> 1, px >> 1] += (cu - U[py >> 1, px >> 1]) * wa >> 8; V[py >> 1, px >> 1] += (cv - V[py >> 1, px >> 1]) * wa >> 8
            else:
                f = d6(script[i]); i += 1
                x, i = rnum(script, i, 3); y, i = rnum(script, i, 3)
                col = []
                for _ in range(6): v, i = rnum(script, i, 2); col.append(v)
                al, i = rnum(script, i, 2); n, i = rnum(script, i, 2); txt = script[i:i + n]; i += n
                x += ox - 64 ** 3 // 2; y += oy - 64 ** 3 // 2; wa = al * a >> 8; penq = x * 4
                for ch in txt:
                    g = aoff[f] + 13 * (ord(ch) - 0x20)
                    off, _ = rnum(bankstr, g, 3); adv, _ = rnum(bankstr, g + 3, 2); gx, _ = rnum(bankstr, g + 5, 2)
                    gy, _ = rnum(bankstr, g + 7, 2); gw, _ = rnum(bankstr, g + 9, 2); gh, _ = rnum(bankstr, g + 11, 2)
                    gx -= 2048; gy -= 2048; p = aoff[f] + 13 * 96 + off; prev = 0; run = 0
                    for k in range(gw * gh):
                        if run: run -= 1; v = prev
                        else:
                            tok = d6(bankstr[p]); p += 1
                            if tok < 16: v = prev = tok
                            else: run = tok - 16; v = prev
                        if v:
                            px = (penq >> 2) + gx + k % gw; py = y + gy + k // gw
                            if 0 <= px < W and 0 <= py < H: blend(px, py, v, col[3:6], col[0:3], wa)
                    penq += adv
    return [np.clip(p, 0, 255).astype(np.uint8) for p in (Y, U, V)]

def main():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    os.makedirs(OUT, exist_ok=True)
    rec = records()
    json.dump(rec, open(os.path.join(OUT, "livesub.json"), "w", encoding="utf-8"), ensure_ascii=False)
    sizes = {k: len(v) for k, v in rec.items()}
    print(f"{len(rec) - 1} movie scripts, {sum(sizes.values()) - sizes[BANK_RECORD]} letters; font bank "
          f"{sizes[BANK_RECORD]} letters, {len(FIDS)} fonts: " + ", ".join(f"{a.file} {a.size}px o{a.outline}" for a in FIDS))
    if len(sys.argv) > 3 and sys.argv[1] == "preview":
        name, t = sys.argv[2].upper(), int(float(sys.argv[3]) * 100)
        rid = next(k for k, v in rec.items() if k != BANK_RECORD and v == convert(name))
        W, H = movie_size(name)
        fr = (np.full((H, W), 90, np.uint8), np.full((H // 2, W // 2), 128, np.uint8), np.full((H // 2, W // 2), 128, np.uint8))
        Y, U, V = render(rec[rid], rec[BANK_RECORD], t, fr)
        Image.fromarray(Y).save(os.path.join(OUT, f"preview_{name}_{sys.argv[3]}.png")); print("preview written")

if __name__ == "__main__":
    main()
