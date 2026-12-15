"""English staff roll for the ending movie 320 (its Japanese roll is burned into the picture).
The roll scrolls up at a constant 2.22972 px per frame (measured, tools note in NOTES.md "Ending roll"). Each of
its 380 text lines was located in a background-free picture of the whole roll (work/movies/roll320/roll_min.png:
the darkest value of every point over frames aligned with the roll, so only the text is left) and paired in order
with script/en/roll320.txt. Every Japanese line gets a black box with the English line on it at the same place;
lines already in English (K) are left alone. Output: work/movies/roll320/roll_en.png (RGBA, the whole roll), laid
over the movie by tools/movies.py with y = -2.22972 * frame.
usage: python -X utf8 tools/roll320.py [preview]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "work", "movies", "roll320")
SPEED = 2.22972          # px per frame
CROP_X = 280             # roll pictures are cut from x = 280..999 of the 1280-wide frame
X0 = 40                  # roll_en.png starts at this frame x (width 1200)
W = 1200
FONT = "C:/Windows/Fonts/verdanab.ttf"
CAP = 18                 # cap height in px (the roll's own Latin capitals are ~20 px with their glow)
HEAD = (170, 255, 255)   # role headings are light cyan in the original, names white
GLOW = (40, 200, 220)

def entries():
    out = []
    for l in open(os.path.join(ROOT, "script", "en", "roll320.txt"), encoding="utf-8"):
        l = l.rstrip("\n")
        if l[:1] in "CKT": out.append(l.replace(" (?)", "").split("\t"))   # (?) = reading to confirm, not shown
    return out

def font_for(size_px):
    ref = ImageFont.truetype(FONT, 1000); top, bot = ref.getbbox("H", anchor="ls")[1::2]
    return ImageFont.truetype(FONT, round(size_px * 1000 / (bot - top)))

def gap_split(mask_row):
    """x (roll-crop coordinates) of the middle of the widest empty run inside a two-column line."""
    cols = np.where(mask_row.any(0))[0]; best = (0, 0)
    for a, b in zip(cols, cols[1:]):
        if b - a > best[1] - best[0]: best = (a, b)
    return best

def layout():
    """-> (boxes, texts) in roll_en.png coordinates: boxes [x0, y0, x1, y1] (one per block of lines 30 px apart);
    texts (x left, baseline, text, heading?, cap height px)."""
    ents = entries(); bands = np.load(os.path.join(D, "bands.npy"))
    assert len(ents) == len(bands), (len(ents), len(bands))
    mn = np.asarray(Image.open(os.path.join(D, "roll_min.png"))) > 200
    f = font_for(CAP); rects = []; texts = []
    tl = lambda t, fs: fs.getlength(t)
    for (kind, *text), (y0, y1, x0, x1) in zip(ents, bands):
        if kind == "K": continue
        base = y1 - 2 if y1 - y0 <= 26 else (y0 + y1) // 2 + CAP // 2   # baseline: the Japanese line's bottom
        jx0, jx1 = x0 + CROP_X - X0, x1 + CROP_X - X0                   # Japanese extent in roll_en x
        if kind == "C":
            t = text[0]; cap = CAP; fs = f; w = tl(t, fs)
            if w > W - 40: cap = CAP * (W - 40) / w; fs = font_for(cap); w = tl(t, fs)
            cx = 640 - X0; ex0, ex1 = cx - w / 2, cx + w / 2
            texts.append((ex0, base, t, t.startswith(("[", "- ")), cap))
        else:
            a, b = gap_split(mn[y0:y1, :])
            gl, gr = a + CROP_X - X0 + 6, b + CROP_X - X0 - 6       # end of the left column, start of the right
            wl, wr = tl(text[0], f), tl(text[1], f)
            texts.append((gl - wl, base, text[0], False, CAP)); texts.append((gr, base, text[1], False, CAP))
            ex0, ex1 = gl - wl, gr + wr
        rects.append([min(jx0, ex0) - 10, y0 - 6, max(jx1, ex1) + 10, y1 + 5])
    blocks = []                      # lines 30 px apart form one block with one even box
    for r in rects:
        if blocks and r[1] - blocks[-1][-1][3] <= 8: blocks[-1].append(r)
        else: blocks.append([r])
    boxes = [[min(r[0] for r in bl), bl[0][1], max(r[2] for r in bl), bl[-1][3]] for bl in blocks]
    return boxes, texts

def main():
    boxes, texts = layout()
    H = np.asarray(Image.open(os.path.join(D, "roll_min.png"))).shape[0]
    box = Image.new("L", (W, H), 0); txt = Image.new("L", (W, H), 0); head = Image.new("L", (W, H), 0)
    db, dt, dh = ImageDraw.Draw(box), ImageDraw.Draw(txt), ImageDraw.Draw(head)
    for x, base, t, hd, cap in texts:
        (dh if hd else dt).text((x, base), t, font=font_for(cap), fill=255, anchor="ls")
    for b in boxes: db.rectangle(tuple(b), fill=255)
    glow = Image.eval(Image.merge("L", [ImageChops_max(txt, head)]).filter(ImageFilter.GaussianBlur(2.5)),
                      lambda v: min(255, v * 2))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste((0, 0, 0, 255), mask=box)
    out.paste(GLOW + (255,), mask=glow)
    out.paste((255, 255, 255, 255), mask=txt)
    out.paste(HEAD + (255,), mask=head)
    out.save(os.path.join(D, "roll_en.png"))
    print("roll_en.png", out.size)
    if "preview" in sys.argv: preview(out)

def ImageChops_max(a, b):
    from PIL import ImageChops
    return ImageChops.lighter(a, b)

def preview(en):
    """Side-by-side pieces: original stitched roll with the English laid over it."""
    ja = Image.open(os.path.join(D, "roll_ja.png")).convert("RGBA")
    full = Image.new("RGBA", (1280, ja.size[1]), (0, 0, 0, 255)); full.paste(ja, (CROP_X, 0))
    full.alpha_composite(en.crop((0, 0, W, min(en.size[1], ja.size[1]))), (X0, 0))
    for i, y in enumerate(range(0, full.size[1], 1400)):
        full.crop((0, y, 1280, y + 1400)).convert("RGB").resize((640, 700)).save(os.path.join(D, f"prev{i:02d}.png"))

if __name__ == "__main__":
    main()
