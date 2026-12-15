"""English pictures: draws the replacement pictures into work/replace/<game path> (build.py picks them up).
usage: python -X utf8 tools/pics.py            (needs Pillow, numpy)
Sources come from work/bundles (bundle members) or work/pics (extracted files). Each picture function is
listed in PICS; docs/DECISIONS.md says how pictures are made."""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "work", "replace")
ARIAL = "C:/Windows/Fonts/arial.ttf"

def read_dds(path):
    """(Image RGBA, header bytes) for uncompressed A8R8G8B8 DDS (no mipmaps)."""
    d = open(path, "rb").read(); h = struct.unpack("<31I", d[4:128])
    assert h[19] & 0x40 and h[22:26] == (0xff0000, 0xff00, 0xff, 0xff000000), "only A8R8G8B8 handled"
    w, ht = h[3], h[2]
    a = np.frombuffer(d[128:128 + w * ht * 4], np.uint8).reshape(ht, w, 4)[:, :, [2, 1, 0, 3]]
    return Image.fromarray(a.copy(), "RGBA"), d[:128], d[128 + w * ht * 4:]

def write_dds(img, header, tail, game_path):
    a = np.array(img.convert("RGBA"))[:, :, [2, 1, 0, 3]]
    p = os.path.join(OUT, *game_path.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(header + a.tobytes() + tail); return p

# ---------------------------------------------------------------- sources, DXT output, previews
FONTS = "C:/Windows/Fonts/"
_DAT = {}

def source(gp, bundle=None):
    """Original DDS bytes of a game path: a bundle member (work/bundles/<b>/<gp>) if there is one, else the named
    file in DATA.DAT, else the one in DATA2.DAT (control_guide, csound pictures exist only there)."""
    top = os.path.join(ROOT, "work", "bundles")
    for b in ([bundle] if bundle else []) + sorted(os.listdir(top)):
        p = os.path.join(top, b, *gp.split("/"))
        if os.path.exists(p): return open(p, "rb").read()
    sys.path.insert(0, os.path.join(ROOT, "tools")); import pidx
    for pack in ("DATA.DAT", "DATA2.DAT"):
        if pack not in _DAT:
            f = open(os.path.join(ROOT, "work", "disc", pack), "rb"); _DAT[pack] = (f, {p: (o, r, s) for p, o, r, s in pidx.read_index(f)})
        f, idx = _DAT[pack]
        if gp in idx:
            o, r, s = idx[gp]; f.seek(o)
            return pidx.unpack(f.read(s or r), r)
    raise KeyError(gp)

def load(gp, bundle=None):
    """(RGBA image of the top level, original DDS bytes)."""
    import io
    d = source(gp, bundle)
    if d[84:88] in (b"DXT1", b"DXT5"): return Image.open(io.BytesIO(d)).convert("RGBA"), d
    h, w = struct.unpack("<II", d[12:20])
    a = np.frombuffer(d[128:128 + w * h * 4], np.uint8).reshape(h, w, 4)[:, :, [2, 1, 0, 3]]
    return Image.fromarray(a.copy(), "RGBA"), d

def write_dxt(img, orig, game_path):
    """DXT1/DXT5 picture with the original header (same size, format and mipmap count); mipmaps are made by
    downscaling the new top level."""
    import io
    fmt = orig[84:88].decode(); mips = max(1, struct.unpack("<I", orig[28:32])[0])
    out = [orig[:128]]; im = img.convert("RGBA")
    for _ in range(mips):
        b = io.BytesIO(); im.save(b, "DDS", pixel_format=fmt); out.append(b.getvalue()[128:])
        im = im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS)
    data = b"".join(out); assert len(data) == len(orig), (game_path, len(data), len(orig))
    p = os.path.join(OUT, *game_path.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(data); return p

def save(img, orig, game_path):
    """Write img in the original's format to work/replace/<game_path>."""
    h, w = struct.unpack("<II", orig[12:20]); assert img.size == (w, h)
    if orig[84:88] in (b"DXT1", b"DXT5"): return write_dxt(img, orig, game_path)
    n = img.width * img.height * 4
    # Pixels we drew: colours rounded to steps of 8 (invisible at this size, and it compresses much better, which
    # keeps the packed bundles within their slots); untouched pixels stay exactly as they were.
    o = np.frombuffer(orig[128:128 + n], np.uint8).reshape(h, w, 4)[:, :, [2, 1, 0, 3]]
    a = np.array(img.convert("RGBA")); ch = (a != o).any(-1)
    q = (a // 8 * 8 + 4).astype(np.uint8); q[a == 255] = 255; q[a == 0] = 0; q[(a[:, :, 3] == 0)] = 0
    a[ch] = q[ch]
    return write_dds(Image.fromarray(a, "RGBA"), orig[:128], orig[128 + n:], game_path)

def preview(name, before, after, zoom=1, crops=None):
    """work/pics/_preview/<name>.png: original over new on a dark background (crops: [(x, y, w, h)])."""
    pairs = [(before, after)] if not crops else [(before.crop((x, y, x + w, y + h)), after.crop((x, y, x + w, y + h)))
                                                    for x, y, w, h in crops]
    tiles = []
    for b, a in pairs:
        for im in (b, a):
            bg = Image.new("RGBA", im.size, (36, 38, 48, 255)); bg.alpha_composite(im.convert("RGBA"))
            tiles.append(bg.resize((im.width * zoom, im.height * zoom), Image.NEAREST))
    W = max(t.width for t in tiles); H = sum(t.height + 6 for t in tiles)
    sheet = Image.new("RGBA", (W, H), (90, 90, 90, 255)); y = 0
    for t in tiles: sheet.paste(t, (0, y)); y += t.height + 6
    p = os.path.join(ROOT, "work", "pics", "_preview", name + ".png"); os.makedirs(os.path.dirname(p), exist_ok=True)
    sheet.save(p); return p

# ---------------------------------------------------------------- erasing
def clear(img, box, colour=None):
    """Make a box (x, y, w, h) transparent (keeps the colour of the picture's transparent pixels)."""
    a = np.array(img); x, y, w, h = box
    if colour is None:
        t = a[a[:, :, 3] == 0]; colour = tuple(t[0][:3]) + (0,) if len(t) else (0, 0, 0, 0)
    a[y:y + h, x:x + w] = colour; img.paste(Image.fromarray(a, "RGBA")); return img

def fill_rows(img, box, sx):
    """Fill a box row by row with the pixel of column sx (for horizontal bars/plates without text there)."""
    a = np.array(img); x, y, w, h = box
    a[y:y + h, x:x + w] = a[y:y + h, sx:sx + 1]; img.paste(Image.fromarray(a, "RGBA")); return img

def fill_cols(img, box, sy):
    """Fill a box column by column with the pixel of row sy."""
    a = np.array(img); x, y, w, h = box
    a[y:y + h, x:x + w] = a[sy:sy + 1, x:x + w]; img.paste(Image.fromarray(a, "RGBA")); return img

def copy_box(img, src_xy, box):
    """Copy a clean piece of the picture (same size as box) from src_xy over box."""
    x, y, w, h = box; sx, sy = src_xy
    img.paste(img.crop((sx, sy, sx + w, sy + h)), (x, y)); return img

# ---------------------------------------------------------------- text
def font(name, size, var=None):
    f = ImageFont.truetype(FONTS + name, size)
    if var: f.set_variation_by_name(var)
    return f

def mask(text, fname, size, var=None, ss=4, track=0, shear=0.0):
    """Anti-aliased text mask (L), cropped to the ink, drawn at ss x size and scaled down (track = extra
    letter spacing in final pixels, shear = italic slant)."""
    f = font(fname, size * ss, var); dr = ImageDraw.Draw(Image.new("L", (1, 1)))
    W = int(sum(dr.textlength(c, font=f) for c in text) + abs(track) * ss * len(text) + size * ss * 2)
    im = Image.new("L", (W, size * ss * 3), 0); d = ImageDraw.Draw(im); x = size * ss // 2
    for c in text:
        d.text((x, size * ss), c, font=f, fill=255); x += d.textlength(c, font=f) + track * ss
    if shear:
        im = im.transform(im.size, Image.AFFINE, (1, shear, -shear * im.height / 2, 0, 1, 0), Image.BICUBIC)
    im = im.crop(im.getbbox())
    return im.resize((max(1, round(im.width / ss)), max(1, round(im.height / ss))), Image.LANCZOS)

def fit(text, fname, h, maxw, var=None, ss=4, track=0, shear=0.0, minsq=0.55, ref="H"):
    """Text mask whose capital height is h (measured on ref) and width at most maxw: narrowed horizontally
    first (down to minsq), then made smaller."""
    while True:
        r = mask(ref, fname, 100, var, ss=1); size = max(4, round(100 * h / r.height))
        m = mask(text, fname, size, var, ss, track, shear)
        if m.width <= maxw: return m
        if maxw / m.width >= minsq or h <= 5:
            return m.resize((maxw, m.height), Image.LANCZOS)
        h -= 0.5

def style(m, fill, outline=(), glow=(), pad=8):
    """RGBA layer from a text mask. fill: RGBA colour, or (top, bottom) colours for a vertical gradient, or an
    (H, 4) array of colours per row of the mask. outline: [(radius, colour)] solid rings (outermost first);
    glow: [(blur radius, colour, strength, grow)] soft halos (drawn first)."""
    from PIL import ImageFilter
    W, H = m.width + 2 * pad, m.height + 2 * pad
    M = Image.new("L", (W, H), 0); M.paste(m, (pad, pad))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    def solid(mm, col):
        lay = Image.new("RGBA", (W, H), tuple(col[:3]) + (0,))
        a = (np.array(mm, np.float32) * (col[3] / 255.0)).clip(0, 255).astype(np.uint8)
        lay.putalpha(Image.fromarray(a)); return lay
    for r, col, k, grow in glow:
        g = M.filter(ImageFilter.MaxFilter(2 * grow + 1)) if grow else M
        g = g.filter(ImageFilter.GaussianBlur(r)); g = Image.fromarray((np.array(g, np.float32) * k).clip(0, 255).astype(np.uint8))
        out.alpha_composite(solid(g, col))
    for r, col in outline:
        out.alpha_composite(solid(M.filter(ImageFilter.MaxFilter(2 * r + 1)), col))
    if isinstance(fill, np.ndarray) or (isinstance(fill[0], (tuple, list))):
        if isinstance(fill, np.ndarray): rows = fill.astype(np.float32)
        else:
            t = np.linspace(0, 1, m.height)[:, None]; rows = np.array(fill[0], np.float32) * (1 - t) + np.array(fill[1], np.float32) * t
        if len(rows) != m.height:
            rows = rows[np.clip(np.round(np.linspace(0, len(rows) - 1, m.height)).astype(int), 0, len(rows) - 1)]
        col = np.zeros((H, W, 4), np.float32); col[:] = rows[0]; col[pad:pad + m.height] = rows[:, None, :]; col[pad + m.height:] = rows[-1]
        col[:, :, 3] *= np.array(M, np.float32) / 255
        lay = Image.fromarray(col.clip(0, 255).astype(np.uint8), "RGBA")
    else:
        lay = solid(M, fill)
    out.alpha_composite(lay)
    return out, pad

def paint(img, m, box, rgba, align="c"):
    """Flat text on a plate: each pixel moves from the plate toward rgba (colour and opacity) by the mask
    coverage, so the text has exactly the original text's opacity whatever the plate is."""
    x, y, w, h = box; px = x + (w - m.width) // 2 if align == "c" else x; py = y + (h - m.height) // 2
    a = np.array(img).astype(np.float32)
    c = np.zeros(a.shape[:2], np.float32); c[py:py + m.height, px:px + m.width] = np.array(m, np.float32) / 255
    c = c[:, :, None]; a = a * (1 - c) + np.array(rgba, np.float32) * c
    img.paste(Image.fromarray(a.round().clip(0, 255).astype(np.uint8), "RGBA")); return img

def fill_lerp(img, box):
    """Fill a box on a plate row by row, blending from the column left of it to the column right of it."""
    a = np.array(img).astype(np.float32); x, y, w, h = box
    L, R = a[y:y + h, x - 1], a[y:y + h, x + w]; t = (np.arange(w, dtype=np.float32) + 1) / (w + 1)
    a[y:y + h, x:x + w] = L[:, None] * (1 - t[None, :, None]) + R[:, None] * t[None, :, None]
    img.paste(Image.fromarray(a.round().astype(np.uint8), "RGBA")); return img

def put(img, layer, box, align="c", valign="c", clip=None, dx=0, dy=0):
    """Composite a styled layer (from style) centred (or l/r aligned) on box's ink area, clipped to clip
    (default: the box grown by the layer's padding but kept inside the picture)."""
    lay, pad = layer; x, y, w, h = box
    iw, ih = lay.width - 2 * pad, lay.height - 2 * pad
    px = x + (w - iw) // 2 if align == "c" else (x if align == "l" else x + w - iw)
    py = y + (h - ih) // 2 if valign == "c" else (y if valign == "t" else y + h - ih)
    px += dx - pad; py += dy - pad
    cx, cy, cw, ch = clip or (x - pad, y - pad, w + 2 * pad, h + 2 * pad)
    cx0, cy0 = max(0, cx), max(0, cy); cx1, cy1 = min(img.width, cx + cw), min(img.height, cy + ch)
    tmp = Image.new("RGBA", img.size, (0, 0, 0, 0)); tmp.paste(lay, (px, py))
    region = (cx0, cy0, cx1, cy1)
    base = img.crop(region); base.alpha_composite(tmp.crop(region)); img.paste(base, region[:2]); return img

def scan_heading(img, m, box, align="l", shadow=(4, 4), top=0.78, scan=(3, 1, 0.8), sh_alpha=80):
    """The menus' big silver headings: white text whose opacity rises toward the bottom, every 3rd picture row
    dimmer (scan lines), with a flat white shadow (opacity sh_alpha) offset down-right and a faint blur."""
    from PIL import ImageFilter
    x, y, w, h = box; iw, ih = m.width, m.height
    px = x + (w - iw - shadow[0]) // 2 if align == "c" else x; py = y + (h - ih - shadow[1]) // 2
    H, W = img.height, img.width
    M = np.zeros((H, W), np.float32); M[py:py + ih, px:px + iw] = np.array(m, np.float32) / 255
    S = np.roll(np.roll(M, shadow[1], 0), shadow[0], 1)
    soft = np.array(Image.fromarray((S * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5)), np.float32) / 255
    rows = np.arange(H)[:, None]; sl = np.where(rows % scan[0] == scan[1], scan[2], 1.0)
    prof = np.clip(top + (1 - top) * (rows - py) / max(1, ih), top, 1.0)
    a_text = M * prof * sl; a_sh = np.maximum(S * sh_alpha / 255 * sl, soft * 0.25)
    a = a_text + a_sh * (1 - a_text)
    out = np.array(img).astype(np.float32); old = out[:, :, 3] / 255
    na = a + old * (1 - a); keep = na > 0
    for c in range(3):
        out[:, :, c] = np.where(keep, (255 * a + out[:, :, c] * old * (1 - a)) / np.maximum(na, 1e-6), out[:, :, c])
    out[:, :, 3] = na * 255
    img.paste(Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA")); return img

def text_layer(size, lines, font, fill=(255, 255, 255, 255), centre=True):
    """lines: [(y_top, text)]; returns an RGBA layer with white anti-aliased text."""
    im = Image.new("RGBA", size, (255, 255, 255, 0)); dr = ImageDraw.Draw(im)
    for y, t in lines:
        w = dr.textlength(t, font=font)
        dr.text(((size[0] - w) / 2 if centre else 0, y), t, font=font, fill=fill)
    return im

def copyright():
    """Title screen copyright: Japanese company names in their official English form, and our credit beside
    "(c)2013 NBGI" (the short last line), same 4 lines at the same places."""
    gp = "data/menu/title/copyright.dds"
    img, head, tail = read_dds(os.path.join(ROOT, "work", "bundles", "title", *gp.split("/")))
    f = ImageFont.truetype(ARIAL, 13)
    lines = [(-1, "\u00a91982,1984,1994,1995,1997,1999,2000,2002,2013 BIGWEST"),
             (15, "\u00a92007 BIGWEST/MACROSS F PROJECT\u00b7MBS"),
             (31, "\u00a92009, 2011 BIGWEST/MACROSS F THE MOVIE PROJECT"),
             (47, "\u00a92013 NBGI      Translation by shadwolf-labs")]
    new = text_layer(img.size, lines, f)
    return write_dds(new, head, tail, gp)

# ---------------------------------------------------------------- 1. title screen
def title_logo02():
    """Title subtitle 銀河を繋ぐ歌声 -> "Voices across the Galaxy": red (dark toward the bottom) heavy italic with a
    white rim, like the brush lettering; the whole picture is the subtitle. (title_logo01, the big マクロス30
    logo with MACROSS on it, stays as it is.)"""
    gp = "data/menu/title/title_logo02.dds"; img, orig = load(gp, "title"); new = clear(img.copy(), (0, 0, 384, 64))
    m = fit("Voices across the Galaxy", "seguibli.ttf", 34, 370)
    put(new, style(m, ((205, 22, 26, 255), (128, 22, 26, 255)), outline=[(3, (255, 255, 255, 255))]), (4, 3, 376, 58))
    preview("title_logo02", img, new, 2)
    return save(new, orig, gp)

# ---------------------------------------------------------------- 2. difficulty / control type screen
BAHN = "bahnschrift.ttf"

def ttl_menutext_01():
    """New-game screen headings 難易度選択 / 操作タイプ / 選択 -> DIFFICULTY / CONTROL TYPE / SELECT (操作タイプ and
    選択 are separate pieces, probably shown together as "CONTROL TYPE SELECT"; "DIFFICULTY SELECT" would not
    fit the first box at this height). The small English line (DIFFICULTY  CONTROLLER TYPE) stays."""
    gp = "data/menu/difficulty/ttl_menutext_01.dds"; img, orig = load(gp); new = img.copy()
    clear(new, (0, 0, 256, 56)); clear(new, (0, 56, 256, 60)); clear(new, (0, 146, 256, 110))
    for text, box in [("DIFFICULTY", (8, 8, 201, 43)), ("CONTROL TYPE", (8, 63, 178, 43)), ("SELECT", (7, 153, 81, 44))]:
        m = fit(text, BAHN, 28, box[2] - 4, var="Bold", minsq=0.7)
        scan_heading(new, m, box)
    preview("ttl_menutext_01", img, new, 2)
    return save(new, orig, gp)

# ---------------------------------------------------------------- 3. controls panel, options
GREEN_GLOW = [(1.3, (190, 255, 0, 255), 0.45, 1)]

def label_sheet(img, items, fname, h, var=None, ss=2, minsq=0.62, keep=(), align="l", exact=False):
    """Clear a whole label atlas except the keep boxes, then draw each (box, text, fill, glow[, {h, var,
    minsq}]) label left-aligned (or centred) in its box, fitted to its width."""
    saved = [(k, img.crop((k[0], k[1], k[0] + k[2], k[1] + k[3]))) for k in keep]
    clear(img, (0, 0) + img.size)
    for k, piece in saved: img.paste(piece, k[:2])
    for box, text, fill, glow, *o in items:
        o = o[0] if o else {}
        if exact:   # box = the layout's own rect (.ark TXOS): text, glow included, stays inside it
            m = fit(text, fname, o.get("h", h), box[2] - 6, var=o.get("var", var), ss=ss, minsq=o.get("minsq", minsq))
            put(img, style(m, fill, glow=glow, pad=4), (box[0] + 3, box[1], box[2] - 6, box[3]), align=align, clip=box)
            continue
        m = fit(text, fname, o.get("h", h), box[2] - 1, var=o.get("var", var), ss=ss, minsq=o.get("minsq", minsq))
        put(img, style(m, fill, glow=glow, pad=4), (box[0] + 1, box[1], box[2] - 1, box[3]) if align == "l" else box,
            align=align, clip=(box[0] - 3, box[1] - 3, box[2] + 6, box[3] + 6))
    return img

def opt_text01():
    """Controller-layout labels for Control Type A/B/C (difficulty screen, options, and the in-battle 操作タイプ
    panel): white with a yellow-green glow, two SP gauge lines in flat orange / red. Same picture at two paths.
    Every label is redrawn (all of them were Japanese); the lone "-" at the end of row 2 is kept."""
    W, G = (255, 255, 255, 255), GREEN_GLOW
    NARROW = {"var": "SemiBold Condensed", "minsq": 0.5}
    # boxes = the layout's rects (TXOS of opt_menu00.ark / ttl_topmenu00.ark, same in both); "Charged Shot" has
    # no rect (unused) and keeps the picture's own place
    items = [((1, 1, 62, 18), "Wingman Orders", NARROW), ((63, 1, 44, 18), "Guard"), ((108, 1, 32, 18), "Move", NARROW),
             ((141, 1, 32, 18), "Transform", NARROW), ((174, 1, 78, 18), "Pause Menu"), ((1, 19, 72, 18), "Lock On"),
             ((73, 19, 73, 18), "Main Weapon"), ((146, 19, 34, 18), "Melee"), ((180, 19, 60, 18), "Special Wpn.", NARROW),
             ((1, 37, 58, 18), "Boost"), ((59, 37, 74, 18), "Camera"), ((133, 37, 71, 18), "Weapon Select", NARROW),
             ((1, 55, 58, 18), "Step"), ((59, 55, 70, 18), "L3: Precision", NARROW),
             ((0, 101, 200, 22), "To Custom Sound Edit"), ((1, 123, 170, 18), "Weapon Change Menu"),
             ((1, 141, 180, 18), "Anti-Missile Action"), ((1, 159, 130, 18), "Reload Main Weapon"),
             ((131, 159, 110, 18), "Purge Extra Equip."), ((1, 177, 89, 18), "Charged Shot"),
             ((90, 177, 89, 18), "Charged Melee"), ((1, 195, 117, 18), "Charged Boost"),
             ((118, 195, 136, 18), "Special Attack"), ((1, 213, 117, 18), "Support Skill"),
             ((132, 213, 124, 18), "Charged Special")]
    items = [(b, t, W, G) + tuple(o) for b, t, *o in items] + [
        ((1, 74, 164, 13), "SP Gauge: Uses 1 Block", (255, 200, 64, 255), (), {"h": 8.5}),
        ((1, 88, 164, 13), "SP Gauge: Uses 3 Blocks", (255, 128, 96, 255), (), {"h": 8.5})]
    out = []
    for gp in ("data/menu/difficulty/opt_text01.dds", "data/menu/option/opt_text01.dds"):
        img, orig = load(gp); new = label_sheet(img.copy(), items, BAHN, 9, var="SemiBold SemiCondensed", keep=[(240, 19, 12, 18)], exact=True)
        out.append(save(new, orig, gp))
    preview("opt_text01", img, new, 3)
    return out

def opt_text00():
    """Option tabs / buttons: 戻る Back, エディット画面へ To Edit Screen (white, green glow); ゲーム Game, スクリーン
    Screen, 音量 Volume, カスタムサウンド Custom Sound (yellow, orange glow). The English values stay."""
    gp = "data/menu/option/opt_text00.dds"; img, orig = load(gp); new = img.copy()
    W, Y = ((255, 255, 213, 255), GREEN_GLOW), (((255, 255, 120, 255), (255, 205, 50, 255)), [(1.3, (255, 149, 0, 255), 0.5, 1)])
    items = [((216, 22, 29, 16), (213, 19, 35, 23), "Back", W), ((5, 62, 102, 16), (2, 58, 109, 21), "To Edit Screen", W),
             ((194, 64, 37, 13), (192, 62, 40, 17), "Game", Y), ((5, 84, 61, 13), (3, 82, 64, 17), "Screen", Y),
             ((74, 83, 25, 15), (72, 81, 31, 21), "Volume", Y), ((109, 84, 96, 13), (106, 81, 101, 18), "Custom Sound", Y)]
    for box, er, text, (fill, glow) in items:
        clear(new, er)
    for box, er, text, (fill, glow) in items:
        m = fit(text, BAHN, 9, box[2], var="SemiBold SemiCondensed", ss=2, minsq=0.6)
        put(new, style(m, fill, glow=glow, pad=4), box, align="l", clip=er)
    preview("opt_text00", img, new, 3)
    return save(new, orig, gp)

def opt_logo00():
    """Options heading オプション -> OPTIONS (silver scan-line heading; the small OPTION beside it and the line
    under it stay)."""
    gp = "data/menu/option/opt_logo00.dds"; img, orig = load(gp); new = clear(img.copy(), (0, 6, 186, 50))
    m = fit("OPTIONS", BAHN, 26, 158, var="Bold")
    scan_heading(new, m, (15, 13, 162, 38), top=0.72, scan=(3, 0, 0.8), sh_alpha=66)
    preview("opt_logo00", img, new, 3)
    return save(new, orig, gp)

def opt_brighttext():
    """Brightness help text, 2 lines (white with a faint rim)."""
    gp = "data/menu/option/opt_brighttext.dds"; img, orig = load(gp); new = clear(img.copy(), (0, 0, 512, 48))
    for y, text in [(6, "Recommended brightness: the S.M.S. mark is only just visible."),
                    (26, "Please adjust it to suit how your screen looks.")]:
        m = fit(text, "arialbd.ttf", 10.5, 500, ss=2)
        put(new, style(m, (239, 239, 239, 255), outline=[(1, (239, 239, 239, 62))], pad=3), (6, y, 500, 16))
    preview("opt_brighttext", img, new, 2)
    return save(new, orig, gp)

# ---------------------------------------------------------------- 4. battle announcements
def split_rows(img, box):
    """(top, bottom) picture rows of the big line in a two-line banner box and the first row of the small line
    under it (rows with solid ink, then a gap of glow only, then the small line)."""
    a = np.array(img)[:, box[0]:box[0] + box[2], 3]
    solid = [a[y].max() >= 200 for y in range(img.height)]
    y = box[1] - 4
    while not solid[y]: y += 1
    top = y
    while solid[y]: y += 1
    bot = y - 1
    while not solid[y]: y += 1
    return top, bot, y

ORANGE = ((255, 225, 76, 255), [(2.6, (255, 64, 0, 255), 1.0, 1)])
LIME = ((253, 255, 63, 255), [(2.6, (100, 255, 0, 255), 0.9, 1)])

def ope_w207():
    """In-battle mission banners: each is a big Japanese line with the game's own small English line under it;
    the Japanese is replaced by that English line drawn big in the same colours (yellow + orange glow or
    yellow-green + green glow). The counter pieces 残り / 秒 / 分 / 個 (assembled with digits by the game) are
    left as they are for now."""
    gp = "data/script/fesrat/ope_w207.dds"; img, orig = load(gp, "round_const"); new = img.copy()
    O, L = ORANGE, LIME
    items = [((16, 100, 137, 33), "ENEMY APPEARED", O), ((191, 100, 127, 33), "ACE PILOT APPEARED", O),
             ((355, 100, 145, 33), "TARGET APPEARED", O), ((21, 148, 140, 33), "DEFENSE TARGET DESTROYED", O),
             ((186, 147, 139, 34), "ALLIED ARMY WITHDREW", O), ((358, 150, 138, 28), "DEFENSE TARGET APPEARED", L),
             ((14, 198, 144, 28), "ALLIED ARMY APPEARED", L), ((189, 199, 134, 27), "ACE PILOT DESTROYED", L),
             ((364, 198, 125, 28), "TARGET DESTROYED", L), ((20, 246, 131, 28), "DEFENSE TARGET ESCAPED", L),
             ((193, 246, 125, 28), "RESCUE COMPLETED", L), ((359, 246, 137, 28), "ALLIED ARMY ESCAPED", L),
             ((25, 294, 121, 28), "ACE PILOT WITHDREW", L), ((9, 339, 153, 34), "ALLIED ARMY DESTROYED", O),
             ((184, 388, 140, 33), "TARGET HEAVY DAMAGE", O), ((361, 388, 132, 33), "TARGET HALF DAMAGE", O),
             ((24, 435, 125, 34), "WINGMAN DESTROYED", O)]
    plan = []
    for box, text, st in items:
        top, bot, eng = split_rows(img, box)
        c0 = 0 if box[0] < 170 else (172 if box[0] < 340 else 342)
        x0, x1 = max(c0, box[0] - 12), min(c0 + 170, box[0] + box[2] + 12)
        clear(new, (x0, top - 9, x1 - x0, eng - 2 - (top - 9)))
        plan.append((box, text, st, top, bot, (x0, top - 9, x1 - x0, eng - 1 - (top - 9))))
    for box, text, (fill, glow), top, bot, clip in plan:
        m = fit(text, BAHN, 16, box[2] + 4, var="Bold Condensed", minsq=0.72)
        put(new, style(m, fill, glow=glow, pad=10), (box[0] - 2, top, box[2] + 4, bot - top + 1), clip=clip)
    ope_w207_counters(img, new)  # 残り..秒/分/個 counter cells (block 9)
    preview("ope_w207", img, new, 2, crops=[(0, 90, 512, 190), (0, 280, 512, 200)])
    return save(new, orig, gp)

def ope29():
    """Mission event lines (26 rows: big white Japanese with a soft white glow, then the game's own small
    English). The Japanese is replaced with a correct short English line (the game's own lines here are long
    and often wrong, e.g. "ENEMY IS EXTERMINATED"); the small English beside it stays."""
    gp = "data/script/fesrat/ope29.dds"; img, orig = load(gp, "round_const"); new = img.copy()
    texts = ["TARGET SIGHTED", "TARGET CONFIRMED", "ALLIES ARRIVED", "ALLIES CONFIRMED", "ENEMY SIGHTED",
             "ENEMY CONFIRMED", "ENEMY ACE SIGHTED", "ENEMY ACE CONFIRMED", "TIME OVER", "TARGET DESTROYED",
             "ENEMY WIPED OUT", "ENEMY RETREATED", "TEST COMPLETE", "DEFENSE TARGET SIGHTED",
             "DEFENSE TARGET CONFIRMED", "DEFENSE SUCCESS", "DEFENSE FAILED", "SUPPLIES CONFIRMED",
             "TARGET POINT CONFIRMED", "TARGET POINT REACHED", "COLLECTION COMPLETE", "LEFT COMBAT AREA",
             "TARGET WITHDREW", "MISSION COMPLETE", "ALLIES WITHDREW", "ENEMY ACE WITHDREW"]
    a = np.array(img)[:, :, 3]; plan = []
    for r, text in enumerate(texts):
        y = 7 + 30 * r; col = (a[y + 2:y + 28] > 100).any(0)
        x = 3; gap = 0; last = 3
        while gap < 8:
            x += 1
            if col[x]: gap = 0; last = x
            else: gap += 1
        es = last + 1 + int(np.nonzero(col[last + 1:])[0][0])  # start of the English line
        band = (0, y - 1, es - 4, 30) if r < 25 else (0, y - 1, es - 4, 36)
        clear(new, band); plan.append((text, (4, y + 2, max(last - 4, es - 14 - 4), 25), band))
    for text, box, band in plan:
        m = fit(text, BAHN, 19, box[2], var="Bold Condensed", minsq=0.75)
        put(new, style(m, (255, 255, 255, 255), glow=[(2.2, (255, 255, 255, 255), 0.55, 1)], pad=8), box,
            align="l", clip=band)
    preview("ope29", img, new, 1)
    return save(new, orig, gp)

# ---------------------------------------------------------------- 5. battle HUD
HUD = ("cockpit", "menu_launcher", "talk")  # bundles holding data/cockpit/hud (identical copies, same game path)

def front_attention():
    """Big orange warning 前方注意 -> CAUTION AHEAD (the small FRONT ATTENTION line and the bars stay)."""
    gp = "data/cockpit/hud/front_attention.dds"; img, orig = load(gp, "cockpit"); new = clear(img.copy(), (0, 19, 288, 72))
    m = fit("CAUTION AHEAD", BAHN, 46, 258, var="Bold Condensed", minsq=0.7)
    put(new, style(m, (255, 196, 76, 255), glow=[(7, (255, 64, 0, 255), 1.0, 2), (2, (255, 64, 0, 255), 0.35, 1)], pad=20),
        (15, 25, 258, 61), clip=(0, 19, 288, 72))
    preview("front_attention", img, new, 2)
    return save(new, orig, gp)

WHITE_GLOW = [(2.0, (255, 255, 255, 255), 0.4, 1)]

def hud_cockpit_01():
    """Main battle HUD atlas. Special-weapon buttons 特殊1-3 -> SP.1-3 (dark text on the striped green button);
    wingman order panel 通常 / 集合 / スキル -> NORMAL / FORM UP / SKILL in the style of the English "SPA" below
    them (the small English words under each stay); 僚機 (before "1 2") -> WING."""
    gp = "data/cockpit/hud/hud_cockpit_01.dds"; img, orig = load(gp, "cockpit"); new = img.copy()
    a = np.array(new)
    # green buttons: repaint the text area with each row's plain button colour, then dark text
    for k, (y0, y1) in enumerate([(357, 371), (376, 390), (395, 409)]):
        for y in range(y0, y1):
            row = a[y, 850:900]; g = row[(row[:, 0] == 190) & (row[:, 1] == 255)]
            a[y, 858:894] = (190, 255, 0, int(g[:, 3].max()))
    new.paste(Image.fromarray(a, "RGBA"))
    for k, y in enumerate([359, 378, 397]):
        m = fit("SP.%d" % (k + 1), BAHN, 10, 33, var="Bold", ss=2)
        put(new, style(m, (38, 51, 0, 239), pad=2), (859, y, 33, 11), clip=(858, y - 1, 36, 13))
    # wingman order panel: rows between the bars, copied from a column with no text (x=1180)
    for rows, text in [((486, 507), "NORMAL"), ((526, 549), "FORM UP"), ((566, 587), "SKILL")]:
        fill_rows(new, (1172, rows[0], 96, rows[1] - rows[0] + 1), 1180)
        m = fit(text, "ariblk.ttf", 15, 84, minsq=0.6)
        top = rows[0] + 3 if text != "SKILL" else rows[0] + 4
        put(new, style(m, (255, 255, 255, 255), glow=WHITE_GLOW, pad=6), (1176, top, 84, 15), clip=(1172, rows[0], 96, rows[1] - rows[0] + 1))
    clear(new, (1158, 640, 40, 25))
    m = fit("WING", BAHN, 12, 29, var="Bold", ss=2, minsq=0.7)
    put(new, style(m, (255, 255, 255, 255), glow=WHITE_GLOW, pad=5), (1164, 646, 29, 13), align="l", clip=(1158, 640, 40, 25))
    preview("hud_cockpit_01", img, new, 4, crops=[(850, 350, 50, 64), (1155, 478, 125, 190)])
    return save(new, orig, gp)

def hud_rescue():
    """Green notice レストレーションキットで救助可能 -> "Rescue possible with a Restoration Kit" (plate refilled by
    blending its two sides; pale green text)."""
    gp = "data/cockpit/hud/hud_rescue.dds"; img, orig = load(gp, "cockpit"); new = img.copy()
    fill_lerp(new, (22, 9, 244, 27))
    m = fit("Rescue possible with a Restoration Kit", BAHN, 11, 236, var="SemiBold", ss=2, minsq=0.7)
    paint(new, m, (26, 11, 236, 24), (240, 255, 217, 255))
    preview("hud_rescue", img, new, 3)
    return save(new, orig, gp)

def hud_select_off():
    """Button hint "SELECT 解除" -> "SELECT CANCEL" (grey text on the dark strip; DXT5 with mipmaps). The
    right-hand line is shortened by 15 px to make room."""
    gp = "data/cockpit/hud/hud_select_off.dds"; img, orig = load(gp, "cockpit"); new = img.copy()
    fill_rows(new, (172, 0, 42, 16), 196)  # 解除 and the start of the right-hand line (the word is longer)
    m = fit("CANCEL", BAHN, 9, 32, var="SemiBold Condensed", ss=2, minsq=0.8)
    paint(new, m, (175, 3, 32, 10), (173, 170, 173, 192), align="l")
    preview("hud_select_off", img, new, 4)
    return save(new, orig, gp)

def goal01():
    """Race finish ゴール!! -> GOAL!! (white, yellow glow); hud and race copies are identical."""
    out = []
    for gp, b in [("data/cockpit/hud/goal01.dds", "cockpit"), ("data/menu/race/goal01.dds", None)]:
        img, orig = load(gp, b); new = clear(img.copy(), (0, 0, 256, 96))
        m = fit("GOAL!!", "ariblk.ttf", 50, 220)
        put(new, style(m, (255, 255, 255, 255), glow=[(5, (255, 190, 0, 255), 1.25, 2), (1.5, (255, 200, 40, 255), 0.5, 1)], pad=16),
            (8, 15, 223, 64), clip=(0, 0, 256, 96))
        out.append(save(new, orig, gp))
    preview("goal01", img, new, 2)
    return out

YELLOW_TXT = ((255, 255, 91, 255), [(1.3, (255, 149, 0, 255), 0.55, 1)])

def tag(img, box, text, h=8.5, rgba=(255, 255, 255, 255), inset=5):
    """Coloured pill tag (box = the whole pill): refill the Japanese text's area from the columns either side
    of it, then white text."""
    x, y, w, hh = box
    a = np.array(img)[y:y + hh, x:x + w].astype(int)
    txt = (a[:, :, :3].min(2) > 170) & (a[:, :, 3] > 150)  # the white Japanese
    ys, xs = np.nonzero(txt)
    fill_lerp(img, (x + xs.min() - 2, y + ys.min() - 2, xs.max() - xs.min() + 5, ys.max() - ys.min() + 5))
    m = fit(text, BAHN, h, w - 2 * inset + 2, var="Bold SemiCondensed", ss=2, minsq=0.7)
    return paint(img, m, (x, y, w, hh), rgba)

def glow_words(img, items, h=9, var="SemiBold", minsq=0.62, pad=3):
    """Clear each erase box, then draw each label (box, erase box, text, (fill, glow)) left-aligned in box."""
    for box, er, text, st in items: clear(img, er)
    for box, er, text, (fill, glow) in items:
        m = fit(text, BAHN, h, box[2], var=var, ss=2, minsq=minsq)
        put(img, style(m, fill, glow=glow, pad=4), box, align="l", clip=er)
    return img

def course_menu00():
    """Race course menu: クリア済み tag -> CLEARED, コース選択 -> COURSE SELECT (after the small COURSE), and in
    the bigger race copy レース報酬 -> RACE REWARD. HUD copy is DXT5 128x64, race copy 128x128 uncompressed."""
    out = []
    for gp, b in [("data/cockpit/hud/course_menu00.dds", "cockpit"), ("data/menu/race/course_menu00.dds", None)]:
        img, orig = load(gp, b); new = img.copy()
        tag(new, (2, 26, 72, 16), "CLEARED", h=9)
        items = [((56, 47, 58, 13), (53, 44, 75, 19), "COURSE SELECT", YELLOW_TXT)]   # inside the .ark rects
        if img.height == 128: items.append(((5, 66, 61, 13), (3, 62, 80, 21), "RACE REWARD", YELLOW_TXT))
        glow_words(new, items)
        out.append(save(new, orig, gp)); preview("course_menu00" + ("_race" if img.height == 128 else ""), img, new, 4)
    return out

def hud_menu_text00():
    """Start menu / quest board window titles (yellow; Report Quest teal, Cancel Quest red), uppercase like the
    rest of the HUD; the English 01 02 03 stay."""
    Y = YELLOW_TXT
    T = ((91, 255, 228, 255), [(1.3, (0, 255, 120, 255), 0.55, 1)])
    R = ((255, 124, 124, 255), [(1.3, (255, 0, 0, 255), 0.55, 1)])
    C = {"var": "SemiBold Condensed", "minsq": 0.6}
    items = [((3, 3, 83, 13), "MAIN QUEST"), ((95, 3, 71, 13), "SUB QUEST"), ((175, 3, 71, 13), "POSTED QUESTS"),
             ((2, 23, 72, 13), "ACCEPTED QUESTS", C), ((83, 23, 48, 13), "SHOP"), ((139, 23, 48, 13), "ITEMS"),
             ((3, 43, 60, 13), "STATUS"), ((71, 43, 36, 13), "MAP"), ((115, 43, 48, 13), "SYSTEM"),
             ((200, 43, 47, 13), "HUNTER"), ((3, 63, 59, 13), "PILOT"), ((75, 63, 47, 13), "SUPPORT"),
             ((135, 63, 25, 13), "MY UNIT", C), ((170, 63, 26, 13), "WINGMAN", C), ((207, 63, 35, 13), "GUILD"),
             ((3, 83, 47, 13), "QUEST"), ((63, 83, 73, 13), "ITEM INFO"), ((3, 103, 120, 13), "VANQUISH RACE")]
    items = [(b, t, Y[0], Y[1]) + tuple(o) for b, t, *o in items] + [((147, 83, 73, 13), "REPORT QUEST", T[0], T[1]),
                                                      ((135, 103, 72, 13), "CANCEL QUEST", R[0], R[1])]
    gp = "data/cockpit/hud/hud_menu_text00.dds"; img, orig = load(gp, "cockpit")
    new = label_sheet(img.copy(), items, BAHN, 8.5, var="SemiBold", keep=[(196, 20, 58, 19), (171, 40, 27, 19)])
    preview("hud_menu_text00", img, new, 3)
    return save(new, orig, gp)

def hud_menu00():
    """Quest-type tags in the quest list: 討伐 HUNT, 納品 DELIVER, 賞金首 BOUNTY, 護衛 ESCORT, その他 OTHER, クリア済み
    CLEARED (the race copy has only the first two)."""
    out = []
    for gp, b in [("data/cockpit/hud/hud_menu00.dds", "cockpit"), ("data/menu/race/hud_menu00.dds", None)]:
        img, orig = load(gp, b); new = img.copy()
        tags = [((455, 146, 52, 17), "HUNT"), ((455, 166, 52, 17), "DELIVER")]
        if b: tags += [((458, 186, 50, 17), "BOUNTY"), ((458, 206, 50, 17), "ESCORT"), ((458, 226, 50, 17), "OTHER"),
                       ((165, 236, 74, 18), "CLEARED")]
        for box, text in tags: tag(new, box, text, h=9)
        out.append(save(new, orig, gp))
        preview("hud_menu00" + ("" if b else "_race"), img, new, 4, crops=[(440, 140, 72, 110), (150, 225, 110, 35)] if b else [(440, 140, 72, 50)])
    return out

def map_labels(img, items):
    """Map legend words: pixel-style italic capitals in the word's colour with a black rim, after the bullet
    square; the tiny line under each word stays."""
    a = np.array(img)
    plan = []
    for (x, y, w, h), text in items:
        r = a[y:y + 10, x + 5:x + w].reshape(-1, 4); r = r[r[:, 3] >= 250]
        sm = r[:, :3].sum(1); bright = r[sm >= 0.92 * sm.max()]
        col = tuple(int(v) for v in np.median(bright[:, :3], 0)) + (255,)
        clear(img, (x + 5, y, w - 3, 10)); plan.append(((x + 6, y, w - 5, 10), text, col))
    for box, text, col in plan:
        m = fit(text, BAHN, 7, box[2], var="SemiBold SemiCondensed", ss=2, minsq=0.62, shear=0.18)
        m = m.point(lambda v: min(255, int(v * 1.7)))  # crisper strokes so the black rim doesn't darken them
        put(img, style(m, col, outline=[(1, (0, 0, 0, 255))], pad=2), box, align="l", clip=(box[0] - 1, box[1], box[2] + 2, 10))
    return img

def hud_mapname00():
    """Map legend: the ship and the towns (names as on the game's own English place plates)."""
    gp = "data/cockpit/hud/hud_mapname00.dds"; img, orig = load(gp, "cockpit")
    items = [((4, 0, 57, 13), "GEFION"), ((9, 33, 76, 13), "BRITAI CITY"), ((137, 33, 86, 13), "LEOPOLD CITY"),
             ((9, 50, 43, 12), "YUE"), ((73, 49, 47, 13), "DAOREN"), ((158, 49, 57, 13), "BOWEN"),
             ((9, 65, 78, 13), "MORICONEHILL"), ((114, 65, 47, 13), "RAMAD"), ((186, 65, 43, 13), "RAGHBAR"),
             ((9, 81, 47, 13), "JURGEN"), ((90, 81, 77, 13), "CLEEF TOWN"), ((186, 81, 43, 13), "URTHR"),
             ((9, 97, 76, 13), "VERTHANDI"), ((96, 97, 47, 13), "SKULD")]
    new = map_labels(img.copy(), items)
    preview("hud_mapname00", img, new, 3)
    return save(new, orig, gp)

def hud_mapname01():
    """Map legend: caves, ruins, bases (names as on the game's own English place plates)."""
    gp = "data/cockpit/hud/hud_mapname01.dds"; img, orig = load(gp, "cockpit")
    items = [((10, 0, 66, 13), "MIMIR CAVE"), ((123, 0, 76, 13), "RATATOSKR CAVE"), ((10, 17, 76, 13), "VOLUNDR CAVE"),
             ((123, 17, 86, 13), "HEITHRUN CAVE"), ((10, 33, 76, 13), "GROTTI CAVE"), ((123, 33, 86, 13), "NIDHOGG CAVE"),
             ((10, 48, 66, 13), "ALV CAVE"), ((123, 48, 76, 13), "DVERGR CAVE"), ((10, 65, 86, 13), "FEVNIR CAVE"),
             ((123, 65, 77, 13), "VAFUDR RUINS"), ((10, 81, 77, 13), "BALEYGR RUINS"), ((123, 81, 77, 13), "GANGLERI RUINS"),
             ((10, 97, 87, 13), "ALFOTHR RUINS"), ((123, 97, 77, 13), "SANNGETALL RUINS"), ((10, 113, 87, 13), "BOLVERKR RUINS"),
             ((123, 113, 97, 13), "HELBLINDI RUINS"), ((10, 129, 67, 13), "HROPTR RUINS"), ((123, 129, 87, 13), "GAGNRATHR RUINS"),
             ((10, 145, 77, 13), "IALC RUINS"), ((123, 145, 67, 13), "FAROS BASE"), ((10, 161, 96, 13), "THRUDHEIM FORTRESS"),
             ((166, 160, 57, 13), "MISOS BASE"), ((10, 177, 86, 13), "GLADSHEIM FORTRESS"), ((166, 176, 67, 13), "FOVOS BASE"),
             ((10, 193, 67, 13), "ORKOS BASE"), ((123, 193, 58, 13), "NOMOS BASE"), ((10, 209, 67, 13), "KANONOS BASE"),
             ((123, 209, 68, 13), "ASPIDA BASE")]
    new = map_labels(img.copy(), items)
    preview("hud_mapname01", img, new, 3)
    return save(new, orig, gp)

def hud_maptext_00():
    """Map legend 目標地点 -> TARGET POINT (yellow-orange with a black rim, after the diamond)."""
    gp = "data/cockpit/hud/hud_maptext_00.dds"; img, orig = load(gp, "cockpit"); new = clear(img.copy(), (11, 22, 54, 15))
    m = fit("TARGET POINT", BAHN, 8, 49, var="Bold SemiCondensed", ss=2, minsq=0.65)
    put(new, style(m, (255, 200, 0, 255), outline=[(1, (0, 0, 0, 255))], pad=2), (12, 24, 49, 11), align="l", clip=(11, 22, 54, 15))
    preview("hud_maptext_00", img, new, 5)
    return save(new, orig, gp)

def time_menu():
    """Objective icons: 回収 -> COLLECT (green), 破壊 -> DESTROY (red); TIME / TARGET are English already."""
    gp = "data/cockpit/hud/time_menu.dds"; img, orig = load(gp, "cockpit"); new = img.copy()
    items = [((38, 44, 26, 12), (35, 43, 36, 15), "COLLECT", ((200, 255, 38, 255), [(1.5, (180, 255, 0, 255), 0.6, 1)])),
             ((12, 72, 26, 12), (7, 71, 37, 15), "DESTROY", ((255, 134, 134, 255), [(1.5, (255, 96, 96, 255), 0.6, 1)]))]
    glow_words(new, items, h=9, var="Bold Condensed", minsq=0.55)
    preview("time_menu", img, new, 4)
    return save(new, orig, gp)

# ---------------------------------------------------------------- 6. pause menu, dialogs
def dialog_text():
    """Pause / mission menu words (pale cyan, cyan glow), in capitals like the menu's English (AUTO SAVE, EXIT,
    SAVE, BGM, ON, OFF), each centred where the Japanese was centred. The game's own BGM / AUTO SAVE / EXIT /
    SAVE / ON / OFF stay. Each word is kept within 12 px either side of the Japanese word's width."""
    gp = "data/menu/dialog/dialog_text.dds"; img, orig = load(gp, "cockpit"); new = img.copy()
    fill, glow = (235, 255, 245, 255), [(1.6, (0, 255, 216, 255), 0.6, 1)]
    items = [(83, 12, 115, "MISSION SELECT"), (339, 12, 116, "NEXT MISSION"), (83, 40, 126, "RETRY MISSION"),
             (83, 68, 101, "RESUME MISSION"), (83, 96, 60, "CHANGE VIEW"), (83, 124, 87, "2D DISPLAY"),
             (83, 152, 101, "ABORT MISSION"), (83, 233, 125, "MISSION BGM")]  # centre x, top, Japanese width
    for cx, y, jw, text in items:
        clear(new, (cx - 83 if cx < 170 else 268, y - 4, 168 if cx < 170 else 144, 22))
    for cx, y, jw, text in items:
        maxw = min(jw + 24, 136)  # the word's picture rectangle is unknown: stay near the Japanese width
        m = fit(text, "arial.ttf", 12, maxw, ss=2, minsq=0.7)
        er = (cx - 83 if cx < 170 else 268, y - 4, 168 if cx < 170 else 144, 22)
        put(new, style(m, fill, glow=glow, pad=4), (cx - maxw // 2, y, maxw, 14), clip=er)
    preview("dialog_text", img, new, 2)
    return save(new, orig, gp)

def stay_tx_dialogue():
    """Dialog atlas: クエスト報酬 -> QUEST REWARD (yellow, orange glow); YES NO OK are English. Same picture at
    four paths, and a slightly different one (other left panel) in quest_clear: one output per path."""
    out = []
    for gp, b in [("data/cockpit/hud/stay_tx_dialogue.dds", "cockpit"), ("data/menu/dialog/stay_tx_dialogue.dds", "cockpit"),
                  ("data/menu/race/stay_tx_dialogue.dds", None), ("data/menu/quest_clear/stay_tx_dialogue.dds", None),
                  ("data/script/fesrat_m/stay_tx_dialogue.dds", None)]:
        img, orig = load(gp, b); new = img.copy()
        glow_words(new, [((117, 103, 74, 14), (113, 100, 82, 20), "QUEST REWARD", YELLOW_TXT)], h=9.5,
                   var="SemiBold SemiCondensed")
        out.append(save(new, orig, gp))
    preview("stay_tx_dialogue", img, new, 3, crops=[(100, 70, 220, 55)])
    return out

# ---------------------------------------------------------------- 7. DATA2.DAT pictures
def fill_mode(img, box, xr, feather=0):
    """Fill a box row by row with that row's most common pixel between columns xr[0] and xr[1], black ones if
    any (a plain background with horizontal scan lines and text / icons here and there). feather: that many
    columns at the box's left edge fade from the old pixels to the fill (keeps an icon's glow beside it)."""
    a = np.array(img); x, y, w, h = box; old = a.astype(np.float32)
    for r in range(y, y + h):
        row = a[r, xr[0]:xr[1]]; dark = row[row[:, :3].max(1) == 0]
        px, n = np.unique(dark if len(dark) else row, axis=0, return_counts=True)
        a[r, x:x + w] = px[n.argmax()]
    for i in range(feather):
        t = (i + 1) / (feather + 1); c = x + i
        a[y:y + h, c] = (old[y:y + h, c] * (1 - t) + a[y:y + h, c].astype(np.float32) * t).round().astype(np.uint8)
    img.paste(Image.fromarray(a, "RGBA")); return img

def desc_dy(text, m, h):
    """put() centres the ink: move a word with descenders (g, p, y ...) down so its capitals sit where a word
    without them would."""
    return max(0, round((m.height - h) / 2)) if any(c in "gjpqy" for c in text) else 0

def hud_cguide():
    """In-battle controls panel (Control Type A/B/C, data/menu/control_guide, DATA2.DAT only): heading 操作タイプ ->
    CONTROL TYPE (gold, orange glow; the white TYPE A/B/C stays), and the seven labels in the wording of
    opt_text01 (white, yellow-green glow). Button icons, frame and the panel's scan-line background stay; the
    text areas are refilled row by row from an empty column of the panel (x=100)."""
    GOLD = ((255, 255, 132, 255), [(1.8, (230, 120, 0, 255), 0.9, 1)])
    WG = ((255, 255, 255, 255), [(2.2, (150, 215, 0, 255), 1.15, 1)])
    out = []
    for c in "abc":
        gp = "data/menu/control_guide/hud_cguide_%s.dds" % c; img, orig = load(gp); new = img.copy()
        fill_rows(new, (13, 6, 104, 16), 100)  # heading (the gold line under it, row 23, stays)
        a = np.array(img)[:, :, 3]
        for y, x0, x1 in [(y, 36, 118) for y in (30, 54, 77, 102)] + [(y, 140, 225) for y in (30, 54, 77)]:
            jx = x0 + 19  # the Japanese word starts here; erase from just after the button icon
            ie = x0 + int(np.nonzero((a[y:y + 17, x0:jx - 1] > 200).any(0))[0].max()) + 1
            fill_mode(new, (ie, y, x1 - ie, 17), (13, 240), feather=min(5, jx - 1 - ie))  # each row's plain panel pixel (scan lines)
        m = fit("CONTROL TYPE", BAHN, 9, 100, var="Bold SemiCondensed", ss=2, minsq=0.7)
        put(new, style(m, GOLD[0], glow=GOLD[1], pad=4), (14, 10, 100, 10), align="l", clip=(13, 6, 104, 16))
        for (x, y, w), text in [((56, 33, 60), "Move"), ((56, 57, 60), "Transform"), ((56, 81, 60), "Camera"),
                                ((56, 105, 60), "Lock On"), ((160, 33, 63), "Main Weapon"),
                                ((160, 57, 63), "Special Wpn."), ((160, 81, 63), "Boost")]:
            m = fit(text, BAHN, 9.5, w, var="SemiBold SemiCondensed", ss=2, minsq=0.6)
            put(new, style(m, WG[0], glow=WG[1], pad=4), (x, y, w, 11), align="l", clip=(x - 4, y - 3, w + 6, 17),
                dy=desc_dy(text, m, 9.5))
        out.append(save(new, orig, gp)); preview("hud_cguide_" + c, img, new, 3)
    return out

def hanger_guide():
    """Button-guide strip atlas (data/menu/csound/hanger_guide, DATA2.DAT only): 11 rows of 576x28, button icons
    + pale green words (row 6: a bigger pink "OK"). Custom Sound uses rows 8-10 (csound.ark); rows 0-7 (mission
    select / hangar guide) are not referenced by any layout found, drawn anyway. Each row is rebuilt: the icons
    are kept (moved right where an English word before them is longer), the words redrawn in the wording of the
    game's own text guides (systemtext R_Guide*: OK, Back, Machine Viewer, Listen, Reset, Reset All, Set List)."""
    gp = "data/menu/csound/hanger_guide.dds"; img, orig = load(gp); new = clear(img.copy(), (0, 0) + img.size)
    I = lambda x, w: ("i", x, w)
    MV, BMS = "Machine Viewer", "Back to Mission Select"
    rows = [[I(31, 38), "Select", I(110, 38), "Autosave ON/OFF"],
            [I(31, 38), "Select", I(109, 16), "OK", I(169, 42), "Save/Custom Sound"],
            [I(31, 38), "Select", I(109, 38), "Front/Back", I(218, 16), "OK", I(275, 42), "Save"],
            [I(31, 38), "Select", I(109, 38), "Select Mission Item", I(260, 16), "OK", I(320, 42), "Save"],
            [I(31, 16), MV, I(127, 16), BMS, I(275, 42), "Controls"],
            [I(26, 21), "OK", I(99, 16), MV, I(187, 16), BMS, I(334, 42), "Controls"],
            [I(31, 38), "Select", I(110, 16), MV, I(203, 16), BMS, I(349, 42), "Controls"],
            [I(31, 38), "Select", I(111, 38), "Custom Sound ON/OFF"],
            [I(31, 38), "Select", I(109, 16), "OK", I(163, 16), "Back", I(215, 16), "Listen", I(269, 16), "Reset"],
            [I(31, 46), "Choose Set List", I(180, 42), "Confirm Set List", I(322, 45), "Reset All"],
            [I(31, 38), "Select", I(109, 16), "OK", I(163, 16), "Back"]]
    GREEN, PINK = (107, 252, 140, 255), (255, 190, 189, 255)
    for r, items in enumerate(rows):
        y0 = 28 * r; x = items[0][1]; prev_end = None
        for k, it in enumerate(items):
            if isinstance(it, tuple):
                _, ox, w = it
                if prev_end is not None: x = prev_end + 13  # icons follow the words at an even gap
                new.paste(img.crop((ox - 2, y0, ox + w + 2, y0 + 28)), (x - 2, y0))
                x += w; prev_end = None; icon_end = x
            else:
                big = r == 5 and k == 1
                h, col = (13, PINK) if big else (10, GREEN)
                m = fit(it, BAHN, h, 300, var="Bold" if big else "SemiBold", ss=4)
                x = icon_end + (7 if big else 6)
                put(new, style(m, col, glow=[(1.5, col, 0.08, 1)], pad=3), (x, y0 + 8 - (1 if big else 0), m.width, h + 1),
                    align="l", dy=desc_dy(it, m, h), clip=(x - 3, y0, m.width + 6, 28))
                x += m.width; prev_end = x
        assert x < 576, (r, x)
    preview("hanger_guide", img, new, 2, crops=[(0, 0, 576, 140), (0, 140, 576, 168)])
    return save(new, orig, gp)

def race_cleartime():
    """Race result words (the game shows rects 0,0,90,20 / 0,20,100,20 / 0,40,100,20): クリアタイム CLEAR TIME
    (yellow, orange glow), レコード達成！ NEW RECORD! (white, cyan glow), ベストタイム！ BEST TIME! (white, red
    glow)."""
    gp = "data/cockpit/hud/race_cleartime.dds"; img, orig = load(gp, "cockpit"); new = clear(img.copy(), (0, 0, 128, 60))
    W = (255, 255, 255, 255)
    for (y, w), text, fill, glow in [((0, 90), "CLEAR TIME", YELLOW_TXT[0], [(1.3, (255, 149, 0, 255), 0.55, 1)]),
                                     ((20, 100), "NEW RECORD!", W, [(1.3, (0, 255, 255, 255), 0.5, 1)]),
                                     ((40, 100), "BEST TIME!", W, [(1.3, (255, 0, 0, 255), 0.5, 1)])]:
        m = fit(text, BAHN, 11.5, w - 8, var="Bold", ss=4, minsq=0.7)
        put(new, style(m, fill, glow=glow, pad=4), (4, y + 4, w - 8, 12), align="l", clip=(0, y, w, 20))
    preview("race_cleartime", img, new, 5)
    return save(new, orig, gp)

def patch(img, src_xy, box, feather=6):
    """Copy a same-size piece of the picture from src_xy over box with soft edges (feather px), to cover text on
    a photo-like background (clouds) with nearby texture."""
    x, y, w, h = box; sx, sy = src_xy
    piece = img.crop((sx, sy, sx + w, sy + h))
    r = np.minimum(np.arange(w)[None, :] + 1, np.arange(w)[::-1][None, :] + 1).astype(np.float32)
    c = np.minimum(np.arange(h)[:, None] + 1, np.arange(h)[::-1][:, None] + 1).astype(np.float32)
    al = (np.clip(np.minimum(r, c) / (feather + 1), 0, 1) * 255).astype(np.uint8)
    img.paste(piece, (x, y), Image.fromarray(al)); return img

def gallery_series():
    """data/series/gallery_series00-07 (bundle gallery): developer placeholder pictures (Ranka art with a big
    hand-painted number 00-07 and a crossed-out file name; not referenced by the program or any layout found,
    so probably never shown). Only the caption is redrawn: white text with a dark blue halo, same two lines,
    on cloud texture copied from just above it."""
    out = []
    for i in range(8):
        gp = "data/series/gallery_series%02d.dds" % i; img, orig = load(gp, "gallery"); new = img.copy()
        patch(new, (585, 204), (434, 270, 136, 62)); patch(new, (560, 198), (560, 270, 136, 62))  # (Ranka's boot is above the left half)
        halo = [(3.2, (16, 60, 150, 255), 1.6, 2), (1.2, (16, 60, 150, 255), 0.6, 1)]
        for y, text in [(280, "First, lock on to an enemy with R1!"), (308, "Then fire missiles with \u25cb!")]:
            m = fit(text, "segoeuib.ttf", 10.5, 250, ss=4, minsq=0.8)
            put(new, style(m, (255, 255, 255, 255), glow=halo, pad=10), (446, y, 250, 13), align="l",
                dy=desc_dy(text, m, 10.5), clip=(430, y - 12, 290, 38))
        out.append(save(new, orig, gp))
    preview("gallery_series", img, new, 2, crops=[(420, 255, 300, 90)])
    return out

# Staff roll (data/menu/credit, bundle title; DATA2.DAT holds identical copies). One entry per text line of the
# original sheet, top to bottom: "text" = centred line, (role, name) = role right-aligned before the gap and name
# left-aligned after it (role "" = another name under the same role), None = keep the original line. Names are
# given name first; readings marked (?) in work/pics/inventory.md are the usual ones but not confirmed.
SM, RL = "Sheryl Nome starring May'n", "Ranka Lee = Megumi Nakajima"
CREDITS = {
    0: ["[Cast]", "Macross Frontier the Movie: The False Songstress", "Macross Frontier the Movie: The Wings of Goodbye",
        ("Alto Saotome", "Yuichi Nakamura"), ("Sheryl Nome", "Aya Endo"), ("Ranka Lee", "Megumi Nakajima"),
        ("Ozma Lee", "Katsuyuki Konishi"), ("Michael Blanc", "Hiroshi Kamiya"), ("Luca Angeloni", "Jun Fukuyama"),
        ("Klan Klang", "Megumi Toyoguchi"), ("Jeffrey Wilder", "Toru Okawa"), ("Catherine Glass", "Sanae Kobayashi"),
        ("Canaria Berstein", "Houko Kuwashima"), ("Bobby Margot", "Kenta Miyake"), ("Nanase Matsuura", "Houko Kuwashima"),
        ("Brera Sterne", "Soichiro Hoshi"), "[Sound Production]", "Techno Sound Co., Ltd.",
        ("Sound Director", "Teruaki Sugawara"), ("Recording", "Makoto Uchida"),
        ("Recording Assistant", "Hiromi Yamaguchi (Triscle Studio)"), ("Production Desk", "Kyoko Shimamura"),
        ("Production", "Akiko Hiradate")],
    1: [("Recording Studio", "Triscle Studio"), "[Game Staff]", "ARTDINK Corporation",
        ("Project Leader", "Masanori Yagi"), ("Director", "Tatsuya Iijima"), ("Main Programmer", "Takeshi Shimizu"),
        ("Programmers", "Hiroki Kurihara"), ("", "Shinichi Senoo"), ("", "Akihiko Fukushima"),
        ("Programming Support", "Shinji Takegami"), ("", "Shunichi Ikegami"), ("Art Director", "Katsutoshi Yasui"),
        ("Assistant Art Director / Effects", "Takenori Iwasaki"), ("3D Models", "Keita Kanno"), ("", "Makoto Tsuchiya"),
        ("", "Masayasu Yokose (ORBITALLINK Inc.)"), ("", "Satoko Itakura (ORBITALLINK Inc.)")],
    2: [("Maps", "Goichi Miyamoto"), ("", "Mayuko Matsubara"), ("", "Akihiro Hata"),
        ("Character Illustrations", "Koji Nakayama"), ("Graphics Support", "Masashi Saito"), ("", "Masashi Nakajima"),
        ("", "Sho Matsumoto"), ("Planner", "Yasuo Omura"), ("Scripting", "Sayaka Senoo"),
        ("Event Demos", "Hidekazu Kitazume"), ("Sound", "Ryuji Nishida"), ("", "Tomoya Sato"), ("", "Shuhei Seki"),
        ("Test Play Leader", "Tomoharu Ikeda"), ("Test Play", "Susumu Harada"), ("", "Takahiro Tsuchiya"),
        ("", "Yosuke Kitazono"), ("", "Yohei Sakata")],
    3: ["[Development Production]", "Studio ARTDINK Inc.", "Ryoichi Yajima", "[Insert Songs]",
        "\u201cUniversal Bunny\u201d", SM, "Lyrics: Shihori, Gabriela Robin, PA-NON", "Music: Yoko Kanno",
        "\u201cObelisk\u201d", SM, "Lyrics: Gabriela Robin", "Music: Yoko Kanno",
        "\u201cHoukago Overflow\u201d", RL, "Lyrics: Gabriela Robin", "Music: Yoko Kanno",
        "\u201cSayonara no Tsubasa ~ the end of triangle\u201d", SM, RL, "Lyrics: Gabriela Robin, Shoji Kawamori",
        "Music: Yoko Kanno", "[Original Work]", "Shoji Kawamori / Studio Nue", "[Supervisor]", "Shoji Kawamori",
        "[Cooperation]", "BIGWEST Co., Ltd.", "Kamon Onishi", "BIGWEST FRONTIER Co., Ltd.", "Tatsuya Miyake",
        "Shinichi Hirai", "Sayuri Koda", "Toshiko Shibuya", "Satelight Inc.", "Michiaki Sato",
        "Tomisaburo Hashimoto", "Hiroshi Yagishita"],
    4: ["Yukio Ikeda", "Yoshiki Ito", "Takashi Aoya", "Kenji Sasakawa", "Flying Dog, Inc.", "Shiro Sasaki",
        "BANDAI Co., Ltd.", "Jun Satoyoshi", "Shusaku Iba", "[Quality Assurance]", "Ryo Sakamoto", "Masaki Kamata",
        "B.B. Studio Co., Ltd.", "[Promotion]", "Kazunori Goka", "Daiki Yasuko", "Rie Mukoyama", "Tomoko Miyagawa",
        "[Sales]", "Kazuhiro Takabayashi", "Hiroshi Saeki", "Naoki Kumada"],
    5: ["Masatada Yagi", "Hideyuki Yamazaki", "Keisuke Sakata", "[Special Thanks]", "Makoto Asanuma",
        "Tomoaki Imanishi", "Hirofumi Inagaki", "Hajime Ishii", "Yoshitaka Goto", "Hidefumi Omino", "Momoko Suzuki",
        None, "[Coordinator]", "Hisanori Kunisaki", "[Assistant Producer]", "Hitomi Watahiki", "[Producer]",
        "Kei Hirono", "[Executive Producer]", "Shin Unozawa"]}

def text_bands(alpha, gap=0):
    """(top, bottom) rows of each text line of a picture (rows with ink, separated by empty rows)."""
    rows = (alpha > 100).any(1); out = []; y = 0
    while y < len(rows):
        if rows[y]:
            y0 = y
            while y < len(rows) and rows[y]: y += 1
            out.append((y0, y - 1))
        y += 1
    return out

def draw_lines(size, items, fname, cap, ss=4):
    """Alpha mask (L) of text lines placed by baseline: items [(x, baseline, text, anchor l/m/r, max width)];
    a line wider than its max width is set smaller."""
    W, H = size; big = Image.new("L", (W * ss, H * ss), 0); d = ImageDraw.Draw(big)
    ref = ImageFont.truetype(FONTS + fname, 1000); top, bot = ref.getbbox("H", anchor="ls")[1::2]
    base = cap * ss * 1000 / (bot - top)
    for x, y, text, anc, maxw in items:
        f = ImageFont.truetype(FONTS + fname, round(base))
        w = d.textlength(text, font=f)
        if w > maxw * ss: f = ImageFont.truetype(FONTS + fname, int(base * maxw * ss / w))
        d.text((x * ss, y * ss), text, font=f, fill=255, anchor=anc + "s")
    return big.resize(size, Image.LANCZOS)

def title_credit():
    """Staff roll sheets title_credit00-05 (white text on transparent, DXT5): every line redrawn in English in the
    same place (Verdana Bold, the nearest to the roll's own Latin letters); the roll's one English line ("All of
    Macross series creative staff") stays. title_credit06 (black): "Produced by" stays, 株式会社バンダイナムコゲームス
    -> NAMCO BANDAI Games Inc."""
    out = []; CX, RX, NX = 508, 481, 508  # centre of centred lines, right edge of roles, left edge of names
    for i in range(6):
        gp = "data/menu/credit/title_credit%02d.dds" % i; img, orig = load(gp, "title")
        a = np.array(img); bands = text_bands(a[:, :, 3]); lines = CREDITS[i]
        assert len(bands) == len(lines), (gp, len(bands), len(lines))
        cap = 17; items = []; keep = []
        for (y0, y1), ln in zip(bands, lines):
            base = round((y0 + y1) / 2 + cap / 2)
            if ln is None: keep.append((y0, y1))
            elif isinstance(ln, str): items.append((CX, base, ln, "m", 1000))
            else:
                if ln[0]: items.append((RX, base, ln[0], "r", RX - 8))
                items.append((NX, base, ln[1], "l", 1016 - NX))
        al = np.array(draw_lines(img.size, items, "verdanab.ttf", cap))
        for y0, y1 in keep: al[y0 - 2:y1 + 3] = a[y0 - 2:y1 + 3, :, 3]
        new = np.zeros_like(a); new[:, :, :3] = 255; new[:, :, 3] = al
        new = Image.fromarray(new, "RGBA"); out.append(save(new, orig, gp))
        preview("title_credit%02d" % i, img, new, 1, crops=[(0, 0, 1024, 640), (0, 640, 1024, img.height - 640)])
    gp = "data/menu/credit/title_credit06.dds"; img, orig = load(gp, "title")
    a = np.array(img); a[:, 226:, 3] = 0
    al = np.array(draw_lines(img.size, [(232, 26, "NAMCO BANDAI Games Inc.", "l", 627 - 232)], "ariblk.ttf", 22))
    a[:, 226:, 3] = np.maximum(a[:, 226:, 3], al[:, 226:]); a[:, :, :3] = 0
    new = Image.fromarray(a, "RGBA"); out.append(save(new, orig, gp))
    wb = lambda im: Image.alpha_composite(Image.new("RGBA", im.size, (255, 255, 255, 255)), im)
    preview("title_credit06", wb(img), wb(new), 2)
    return out

# ---------------------------------------------------------------- 8. hangar, gallery, viewer, logo, race leftovers
HNG_Y = YELLOW_TXT                                                    # yellow, orange glow (menu entries)
HNG_W = ((255, 255, 213, 255), GREEN_GLOW)                            # pale yellow, yellow-green glow
HNG_R = ((255, 214, 214, 255), [(1.3, (255, 0, 0, 255), 0.55, 1)])    # pale red, red glow

def menu_labels(img, items, h=9, var="SemiBold", minsq=0.6, ss=2):
    """Erase each erase box, then draw each label: (box, erase box, text, (fill, glow)[, {h, var, minsq, align,
    outline}]) fitted to the box's width, aligned l (default), c or r; the box's top is the capitals' top."""
    for box, er, *_ in items: clear(img, er)
    for box, er, text, (fill, glow), *o in items:
        o = o[0] if o else {}
        hh = o.get("h", h)
        m = fit(text, BAHN, hh, box[2], var=o.get("var", var), ss=ss, minsq=o.get("minsq", minsq))
        put(img, style(m, fill, outline=o.get("outline", ()), glow=glow, pad=4), box, align=o.get("align", "l"),
            valign="t", clip=er)
    return img

def hangar_menu01():
    """Main hangar label atlas (layout rects from hangar_menu00.ark / mechroom_menu00.ark / item_box00.ark): yellow
    menu words, pale growth-plan words, 素材あり/なし, 戻る on the BACK button. Wording as the hangar guide text
    (Buy Tune Points, Auto Skills, Coloring, Item Box ...); 素材 = the development parts ("Parts", as the program
    text says). The "+" before 追加装備情報, RANK, LV, TYPE A/B and the digits stay."""
    gp = "data/menu/hangar/hangar_menu01.dds"; img, orig = load(gp, "hangar"); new = img.copy()
    Y, W, R = HNG_Y, HNG_W, HNG_R
    big = {"h": 10}
    items = [((175, 8, 110, 9), (173, 3, 115, 20), "Extra Equip. Info", Y),
             ((165, 28, 119, 9), (160, 23, 128, 20), "Buy Tune Points", Y),
             ((165, 48, 119, 9), (160, 43, 128, 20), "Select Auto Skills", Y),
             ((330, 28, 39, 9), (328, 24, 42, 17), "Equipped", (((255, 240, 40, 255), (255, 210, 0, 255)), [(1.3, (255, 149, 0, 255), 0.55, 1)])),
             ((378, 31, 56, 10), (375, 27, 60, 20), "Balanced", W, big),
             ((378, 51, 56, 10), (375, 47, 60, 20), "Attack", W, big),
             ((378, 71, 56, 10), (375, 67, 60, 20), "Speed", W, big),
             ((378, 91, 56, 10), (375, 87, 60, 20), "Defense", W, big),
             ((469, 31, 41, 8), (467, 26, 45, 17), "Parts OK", W, {"h": 8}),
             ((469, 48, 41, 8), (467, 43, 45, 17), "No Parts", R, {"h": 8}),
             ((393, 116, 114, 9), (388, 110, 122, 20), "Coloring", Y),
             ((393, 136, 114, 9), (388, 130, 122, 20), "Choose Type", Y),
             ((393, 156, 114, 9), (388, 150, 122, 20), "Buy Points", Y),
             ((393, 176, 114, 9), (389, 170, 120, 20), "Item Box", Y),
             ((393, 196, 114, 9), (389, 190, 120, 20), "Items Carried", Y),
             ((393, 216, 114, 9), (389, 210, 120, 20), "Item Info", Y),
             ((373, 238, 46, 10), (369, 233, 52, 20), "Color", W, big),
             ((7, 137, 118, 9), (1, 131, 127, 20), "Machine Info", Y),
             ((7, 157, 118, 9), (1, 151, 127, 20), "Extra Equip. Info", Y),
             ((7, 177, 118, 9), (1, 171, 127, 20), "Pilot Info", Y),
             ((7, 197, 118, 9), (1, 191, 127, 20), "Support Info", Y),
             ((7, 217, 118, 9), (1, 211, 127, 20), "Parts Needed", Y),
             ((7, 237, 118, 9), (1, 231, 127, 20), "Skills", Y)]
    menu_labels(new, items)
    # 戻る on the BACK button: refill the plate from its two sides, then green text with a dark rim
    fill_lerp(new, (301, 83, 38, 24))
    m = fit("Back", BAHN, 12, 36, var="Bold", ss=4)
    put(new, style(m, (190, 255, 0, 255), outline=[(1, (19, 23, 3, 200))], pad=3), (301, 86, 36, 17), align="r",
        clip=(300, 82, 40, 26))
    preview("hangar_menu01", img, new, 2)
    return save(new, orig, gp)

WHITE_GREEN = ((255, 255, 220, 255), [(2.0, (190, 255, 0, 255), 0.55, 1)])

def hangar_menu02():
    """Development screen atlas: 選択 / 必要 (column heads before the English PT) -> SEL. / NEED; big 開発 ->
    DEVELOP (the small DEVELOPMENT under it stays); 設計図あり -> Blueprint (pink), 開発済み -> Developed (pale
    yellow). RANK1-3, BONUS, NEW, UPDATE are English already."""
    gp = "data/menu/hangar/hangar_menu02.dds"; img, orig = load(gp, "hangar"); new = img.copy()
    menu_labels(new, [((3, 109, 21, 9), (0, 105, 27, 18), "SEL.", HNG_Y, {"var": "SemiBold SemiCondensed"}),
                 ((29, 109, 21, 9), (27, 105, 26, 18), "NEED", HNG_Y, {"var": "SemiBold SemiCondensed"}),
                 ((187, 197, 66, 9), (185, 193, 70, 17), "Blueprint", ((255, 238, 238, 255), [(1.4, (255, 64, 136, 255), 0.7, 1)])),
                 ((187, 214, 66, 9), (185, 210, 70, 17), "Developed", ((255, 255, 190, 255), [(1.4, (255, 199, 3, 255), 0.6, 1)]))])
    clear(new, (104, 57, 66, 31))  # 開発 (the DEVELOPMENT line under it, rows 88+, stays)
    m = fit("DEVELOP", BAHN, 15, 62, var="Bold SemiCondensed", minsq=0.75)
    put(new, style(m, WHITE_GREEN[0], glow=WHITE_GREEN[1], pad=6), (105, 64, 63, 20), clip=(104, 57, 66, 31))
    preview("hangar_menu02", img, new, 3)
    return save(new, orig, gp)

def hangar_takeoff():
    """Hangar launch bar 出撃 -> LAUNCH (pale yellow, yellow-green glow; the bar under it refilled from its two
    sides; the small lines stay)."""
    gp = "data/menu/hangar/hangar_takeoff.dds"; img, orig = load(gp, "hangar"); new = img.copy()
    fill_lerp(new, (226, 10, 70, 31))
    m = fit("LAUNCH", BAHN, 22, 120, var="Bold")
    put(new, style(m, WHITE_GREEN[0], glow=WHITE_GREEN[1], pad=8), (196, 15, 120, 24), clip=(180, 10, 150, 31))
    preview("hangar_takeoff", img, new, 2)
    return save(new, orig, gp)

def hng_develop_bar():
    """Development bar 開発準備OK -> READY TO DEVELOP, ○ボタン -> ○ Button (the ○ is kept)."""
    gp = "data/menu/hangar/hng_develop_bar.dds"; img, orig = load(gp, "hangar"); new = img.copy()
    fill_lerp(new, (206, 13, 164, 30)); fill_rows(new, (495, 16, 54, 24), 475); fill_lerp(new, (549, 16, 4, 24))
    m = fit("READY TO DEVELOP", BAHN, 18, 236, var="Bold")
    put(new, style(m, WHITE_GREEN[0], glow=WHITE_GREEN[1], pad=8), (170, 19, 236, 19), clip=(150, 13, 300, 30))
    m = fit("Button", BAHN, 11, 53, var="Bold", ss=4)
    put(new, style(m, (255, 255, 220, 255), outline=[(1, (86, 107, 0, 160))], pad=3), (499, 23, 53, 11), align="l",
        valign="t", clip=(494, 16, 62, 24))
    preview("hng_develop_bar", img, new, 2)
    return save(new, orig, gp)

def hng_itembox_logo():
    """Item Box heading アイテムボックス -> ITEM BOX (silver scan-line heading; the small ITEM BOX and the line
    under it stay)."""
    gp = "data/menu/hangar/hng_itembox_logo.dds"; img, orig = load(gp, "hangar"); new = clear(img.copy(), (0, 0, 320, 43))
    m = fit("ITEM BOX", BAHN, 27, 250, var="Bold")
    scan_heading(new, m, (8, 6, 250, 36), top=0.72, scan=(3, 0, 0.8), sh_alpha=66)
    preview("hng_itembox_logo", img, new, 2)
    return save(new, orig, gp)

def dark_words(img, items, h=8.5, var="Bold SemiCondensed", minsq=0.6, shadow=(1, 2)):
    """Near-black words (black at 75% with a fainter shadow down-right, as the game draws them; tinted or
    shown on a light panel by the game): items [(box (capitals' top), erase box, text[, align])]."""
    for box, er, *_ in items: clear(img, er)
    for box, er, text, *al in items:
        m = fit(text, BAHN, h, box[2], var=var, ss=4, minsq=minsq)
        a = al[0] if al else "l"
        put(img, style(m, (0, 0, 0, 85), pad=3), box, align=a, valign="t", clip=er, dx=shadow[0], dy=shadow[1])
        put(img, style(m, (0, 0, 0, 191), pad=3), box, align=a, valign="t", clip=er)
    return img

def hangar_text00():
    """Development / item screen dark words (layout rects 56/42 px wide): フレーム Frame, 機体 Machine, 装甲 Armor,
    格闘 Melee, エンジン Engine, 主武装 Main Wpn, 選択パーツ数 Parts Chosen, 特殊 Special, プレイヤー Player,
    僚機1/2 Wing 1/2. ALL, SPA, 1 2 3, L1 R1 and the arrows stay. DXT5."""
    gp = "data/menu/hangar/hangar_text00.dds"; img, orig = load(gp, "hangar"); new = img.copy()
    items = [((1, 3, 54), (0, 0, 56, 16), "Frame"), ((80, 3, 41), (79, 0, 44, 16), "Machine"),
             ((1, 19, 54), (0, 16, 56, 16), "Armor"), ((80, 19, 41), (79, 16, 44, 16), "Melee"),
             ((1, 35, 54), (0, 32, 56, 16), "Engine"), ((86, 35, 41), (85, 32, 43, 16), "Main Wpn"),
             ((1, 51, 78), (0, 48, 82, 16), "Parts Chosen"), ((86, 51, 41), (85, 48, 43, 16), "Special"),
             ((1, 83, 64), (0, 80, 70, 16), "Player"), ((1, 99, 39), (0, 96, 48, 16), "Wing 1"),
             ((51, 99, 39), (50, 96, 45, 16), "Wing 2")]
    dark_words(new, [((x, y, w, 9), er, t) for (x, y, w), er, t in items], h=9)
    wb = lambda im: Image.alpha_composite(Image.new("RGBA", im.size, (200, 200, 200, 255)), im)
    preview("hangar_text00", wb(img), wb(new), 4)
    return save(new, orig, gp)

def hangar_text01():
    """Item Box tabs (dark): 消費 Use, パーツ Parts, 装備・納品 Equip/Deliver, 貴重品 Key Items (the program's own
    word); yellow ←→項目切り替え -> ←→ Switch Category (the arrows stay)."""
    gp = "data/menu/hangar/hangar_text01.dds"; img, orig = load(gp, "hangar"); new = img.copy()
    items = [((1, 3, 29, 9), (0, 0, 31, 16), "Use", "c"), ((36, 3, 38, 9), (34, 0, 42, 16), "Parts", "c"),
             ((1, 19, 62, 9), (0, 16, 66, 16), "Equip/Deliver", "c"), ((1, 35, 62, 9), (0, 32, 66, 16), "Key Items", "c")]
    dark_words(new, items, h=9)
    clear(new, (27, 48, 101, 16))
    m = fit("Switch Category", BAHN, 9, 76, var="SemiBold SemiCondensed", ss=4, minsq=0.6)
    put(new, style(m, ((255, 245, 63, 255), (255, 190, 63, 255)), glow=[(1.2, (255, 197, 0, 255), 0.3, 1)], pad=4),
        (29, 51, 76, 9), align="l", valign="t", clip=(27, 48, 101, 16))
    wb = lambda im: Image.alpha_composite(Image.new("RGBA", im.size, (200, 200, 200, 255)), im)
    preview("hangar_text01", wb(img), wb(new), 5)
    return save(new, orig, gp)

def hng_custom_icon00():
    """Machine-setup slot buttons (8 yellow-green striped buttons, 58x30 layout cells): 機体 MACHINE, 主武装 MAIN
    WPN, 格闘 MELEE, 副武装 SUB WPN (x5); dark text as the original, button stripes refilled from a column with
    no text."""
    gp = "data/menu/hangar/hng_custom_icon00.dds"; img, orig = load(gp, "hangar"); new = img.copy()
    texts = ["MACHINE", "MAIN WPN", "MELEE", "SUB WPN", "SUB WPN", "SUB WPN", "SUB WPN", "SUB WPN"]
    for k, text in enumerate(texts):
        x, y = 2 + 58 * (k % 4), 2 + 30 * (k // 4)
        fill_rows(new, (x + 6, y + 3, 42, 21), x + 4)
        m = fit(text, BAHN, 10, 44, var="Bold SemiCondensed", ss=4, minsq=0.6)
        put(new, style(m, (213, 253, 25, 120), pad=2), (x + 5, y + 8, 44, 10), dx=1, dy=1, clip=(x + 5, y + 3, 44, 21))
        put(new, style(m, (44, 58, 1, 250), pad=2), (x + 5, y + 8, 44, 10), clip=(x + 5, y + 3, 44, 21))
    preview("hng_custom_icon00", img, new, 3)
    return save(new, orig, gp)

def hng_field_name():
    """Field names (layout rects 128x20, right-aligned at x=80 like the Japanese): ユーリア群島 / シエラ砂漠 /
    マディス氷河 -> Julia Islands / Sierra Desert / Madis Glacier (the game's own English spellings, as in the
    field menu text). White at 75% with a grey rim and a dark shadow, as the original."""
    gp = "data/menu/hangar/hng_field_name.dds"; img, orig = load(gp, "hangar"); new = clear(img.copy(), (0, 0, 128, 62))
    for y, text in [(5, "Julia Islands"), (25, "Sierra Desert"), (46, "Madis Glacier")]:
        m = fit(text, BAHN, 9.5, 76, var="Bold", ss=4, minsq=0.7)
        box = (4, y, 77, 10)
        put(new, style(m, (0, 0, 0, 140), outline=[(1, (0, 0, 0, 90))], pad=3), box, align="r", valign="t", dx=1, dy=2,
            clip=(0, y - 4, 128, 20))
        put(new, style(m, (255, 255, 255, 191), outline=[(1, (83, 83, 83, 156))], pad=3), box, align="r", valign="t",
            clip=(0, y - 4, 128, 20))
    preview("hng_field_name", img, new, 4)
    return save(new, orig, gp)

def rich_mask(parts, cap, ss=4):
    """Alpha mask (L) of one line made of (text, font file[, variation]) parts on a common baseline (capital
    height cap, measured on the first part's font); returns (mask cropped left/right, row of the capitals' top)."""
    def f(p, size):
        fo = ImageFont.truetype(FONTS + p[1], size)
        if len(p) > 2: fo.set_variation_by_name(p[2])
        return fo
    r = f(parts[0], 1000); t, b = r.getbbox("H", anchor="ls")[1::2]; size = round(cap * ss * 1000 / (b - t))
    W, H = int(sum(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(p[0], font=f(p, size)) for p in parts) + 4 * cap * ss), 4 * cap * ss
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im); x = cap * ss; base = round(2.5 * cap * ss)
    for p in parts:
        fo = f(p, size); d.text((x, base), p[0], font=fo, fill=255, anchor="ls"); x += d.textlength(p[0], font=fo)
    bb = im.getbbox(); top = (base - cap * ss)
    im = im.crop((bb[0], top - cap * ss, bb[2], top + 2 * cap * ss))  # cap top at row cap*ss
    return im.resize((max(1, round(im.width / ss)), 3 * cap), Image.LANCZOS), cap

def guide_box(img, lines, colour=(240, 200, 64, 255), cap=8, maxw=150, box=(5, 5, 156, 33)):
    """Button-guide box (flat dark plate): refill the plate, then each line [(rich parts)] centred, capitals' top
    at the given row."""
    a = np.array(img); x, y, w, h = box; a[y:y + h, x:x + w] = (46, 46, 46, 212); img.paste(Image.fromarray(a, "RGBA"))
    for top, parts in lines:
        m, off = rich_mask(parts, cap)
        if m.width > maxw: m = m.resize((maxw, m.height), Image.LANCZOS)
        m = m.point(lambda v: min(255, int(v * 1.25)))
        lay = Image.new("RGBA", m.size, colour[:3] + (0,)); lay.putalpha(m.point(lambda v: v * colour[3] // 255))
        px = x + 2 + (w - 4 - m.width) // 2
        tmp = Image.new("RGBA", img.size, (0, 0, 0, 0)); tmp.paste(lay, (px, top - off))
        reg = (x, y, x + w, y + h); base = img.crop(reg); base.alpha_composite(tmp.crop(reg)); img.paste(base, reg[:2])
    return img

SYM = "seguisym.ttf"

def hng_selectguide():
    """Hangar button guide: ←→：選択 ○：セッティング / L1・R1：プレイヤー・僚機選択 -> "←→: Select  ○: Settings" /
    "L1/R1: Player/Wingman" (yellow on the dark plate; wording as the hangar guide text)."""
    gp = "data/menu/hangar/hng_selectguide.dds"; img, orig = load(gp, "hangar"); new = img.copy()
    B = (BAHN, "SemiBold")
    guide_box(new, [(8, [("←→", SYM), (": Select   ",) + B, ("○", SYM), (": Settings",) + B]),
                    (26, [("L1/R1: Player/Wingman Select",) + B])])
    preview("hng_selectguide", img, new, 4)
    return save(new, orig, gp)

def hng_selectguide_weapon():
    """Weapon button guide: □：主武装の切り替え / ガンポッド←→スナイパーライフル -> "□: Switch Main Weapon" /
    "Gun Pod ←→ Sniper Rifle"."""
    gp = "data/menu/hangar/hng_selectguide_weapon.dds"; img, orig = load(gp, "hangar"); new = img.copy()
    B = (BAHN, "SemiBold")
    guide_box(new, [(8, [("□", SYM), (": Switch Main Weapon",) + B]),
                    (26, [("Gun Pod ",) + B, ("←→", SYM), (" Sniper Rifle",) + B])])
    preview("hng_selectguide_weapon", img, new, 4)
    return save(new, orig, gp)

def gallery_menu01():
    """Gallery records atlas (gallery_record00.ark): quest-type tags 討伐 HUNT, 納品 DELIVER, 賞金首 BOUNTY, 護衛
    ESCORT, その他 OTHER and クリア済み CLEARED as in hud_menu00; サブクエスト SUB QUEST, 戦績 RECORD, バンキッシュ・
    レース VANQUISH RACE (yellow, orange glow, capitals as the HUD menus), ベストタイム BEST TIME (flat gold)."""
    gp = "data/menu/gallery/gallery_menu01.dds"; img, orig = load(gp, "gallery"); new = img.copy()
    for k, text in enumerate(["HUNT", "DELIVER", "BOUNTY", "ESCORT", "OTHER"]):
        tag(new, (86, 29 + 20 * k, 50, 17), text, h=9)
    tag(new, (140, 75, 74, 18), "CLEARED", h=9)
    menu_labels(new, [((142, 37, 74, 9), (139, 32, 79, 18), "SUB QUEST", HNG_Y),
                 ((224, 37, 30, 9), (222, 32, 33, 18), "RECORD", HNG_Y, {"var": "SemiBold Condensed"}),
                 ((142, 57, 124, 9), (139, 52, 128, 18), "VANQUISH RACE", HNG_Y)])
    clear(new, (216, 83, 62, 12))
    m = fit("BEST TIME", BAHN, 8, 58, var="Bold SemiCondensed", ss=4, minsq=0.7)
    put(new, style(m, (237, 198, 64, 255), pad=2), (218, 85, 58, 8), align="l", valign="t", clip=(216, 83, 62, 12))
    preview("gallery_menu01", img, new, 3)
    return save(new, orig, gp)

def viewer_guide():
    """Machine Viewer button guide (one 1280x128 strip with a mirrored, fading reflection under it): 回転 Rotate,
    縮小 Zoom Out, 拡大 Zoom In, 変形 Transform, カメラとモデル回転のリセット Reset Camera and Rotation, もどる Back,
    メニューON/OFF Menu ON/OFF (grey with a dark halo, as the original); icons stay. The reflection of each new word
    is rebuilt with the original's mirror row (139 - y) and its per-row fade."""
    gp = "data/menu/viewer/viewer_guide.dds"; img, orig = load(gp, "hangar"); new = img.copy()
    A = np.array(img).astype(np.float32); K = 139
    fade = np.zeros(128, np.float32)
    for y in range(70, 128):
        t, r = A[K - y, :, 3], A[y, :, 3]; m = t >= 250
        if m.sum() > 5: fade[y] = np.median(r[m]) / 255
    ok = fade > 0; ys = np.arange(128); fade[70:] = np.interp(ys[70:], ys[ok], fade[ok], right=0)
    words = [((289, 338), 43, "Rotate", "l"), ((394, 446), 43, "Zoom Out", "l"), ((504, 552), 43, "Zoom In", "l"),
             ((606, 651), 43, "Transform", "l"), ((695, 935), 43, "Reset Camera and Rotation", "l"),
             ((964, 1100), 35, "Back", "l"), ((964, 1100), 56, "Menu ON/OFF", "l")]
    for (x0, x1), top, text, al in words:
        rows = (28, 52) if top == 35 else ((52, 72) if top == 56 else (28, 72))
        clear(new, (x0 - 6, rows[0], x1 - x0 + 10, rows[1] - rows[0]))
        clear(new, (x0 - 6, K - rows[1], x1 - x0 + 10, rows[1] - rows[0]))  # its reflection
    for (x0, x1), top, text, al in words:
        m = fit(text, BAHN, 9, x1 - x0, var="SemiBold", ss=4, minsq=0.8)
        put(new, style(m, (161, 170, 157, 255), glow=[(2.0, (82, 82, 82, 255), 0.75, 1)], pad=5), (x0, top + 1, x1 - x0, 10),
            align=al, valign="t", clip=(x0 - 6, top - 6, x1 - x0 + 10, 22))
    a = np.array(new).astype(np.float32)
    for (x0, x1), top, text, al in words:
        for y in range(K - (top + 16), K - (top - 6) + 1):
            src = a[K - y, x0 - 6:x1 + 4]
            a[y, x0 - 6:x1 + 4, :3] = src[:, :3]; a[y, x0 - 6:x1 + 4, 3] = src[:, 3] * fade[y]
    new = Image.fromarray(a.round().clip(0, 255).astype(np.uint8), "RGBA")
    preview("viewer_guide", img, new, 2, crops=[(190, 25, 450, 85), (640, 25, 460, 85)])
    return save(new, orig, gp)

def weapon_names():
    """Song / special weapon name icons (DXT5 128x64, HUD weapon list): 突撃ラブハート -> TOTSUGEKI LOVE HEART,
    ランカへの想い -> LOVE FOR RANKA (the program text's names), white bold with a white glow like the game's own
    "TRY AGAIN" icon (icon_194_sg1); SONG / OTHER and the small lines stay."""
    out = []
    for name, text in [("icon_194_sg0", "TOTSUGEKI LOVE HEART"), ("icon_270_oth", "LOVE FOR RANKA")]:
        gp = "data/cockpit/hud/weapon_icon/%s.dds" % name; img, orig = load(gp, "cockpit"); new = clear(img.copy(), (0, 28, 128, 22))
        m = fit(text, "arialbd.ttf", 10, 110, ss=4, minsq=0.62)
        put(new, style(m, (255, 255, 255, 255), glow=[(2.5, (255, 255, 255, 255), 0.55, 1)], pad=8), (9, 33, 110, 10),
            valign="t", clip=(0, 28, 128, 22))
        out.append(save(new, orig, gp)); preview(name, img, new, 4)
    return out

def hng_mcard_fpd():
    """Machine card of the 空戦ポッド extra equipment (a card with the name instead of a picture), big (hng_icon,
    160x64) and small (hng_s_icon, 96x32) -> AIR COMBAT POD (the program text's name): cream-to-white gradient with a
    dark rim on the striped teal plate (plate refilled row by row from the two sides of the text)."""
    out = []
    for gp, er, box, h, w in [("data/menu/hangar/hng_icon/hng_mcard_mb_fpd.dds", (14, 17, 120, 31), (16, 25, 126, 15), 13, 126),
                              ("data/menu/hangar/hng_s_icon/hng_s_mcard_mb_fpd.dds", (6, 8, 60, 17), (6, 12, 64, 8), 7, 64)]:
        img, orig = load(gp, "hangar"); new = fill_lerp(img.copy(), er)
        m = fit("AIR COMBAT POD", BAHN, h, w, var="Bold", ss=4, minsq=0.7)
        put(new, style(m, ((255, 255, 255, 255), (254, 219, 187, 255)), outline=[(1, (12, 10, 8, 235))],
                       glow=[(1.5, (0, 0, 0, 255), 0.5, 1)], pad=4), box, valign="t", clip=(2, 2, img.width - 8, img.height - 4))
        out.append(save(new, orig, gp)); preview(gp.split("/")[-1][:-4], img, new, 4 if img.width < 100 else 3)
    return out

def minititle_dlc():
    """Quest reward tag "DLC 機体" -> DLC MACHINE (layout rect 64x20; yellow, orange glow; the whole tag redrawn
    narrower)."""
    gp = "data/menu/quest_clear/minititle_dlc.dds"; img, orig = load(gp); new = clear(img.copy(), (0, 0, 64, 20))
    m = fit("DLC MACHINE", BAHN, 9.5, 57, var="Bold Condensed", ss=4, minsq=0.6)
    put(new, style(m, YELLOW_TXT[0], glow=YELLOW_TXT[1], pad=4), (4, 4, 57, 10), align="l", valign="t", clip=(0, 0, 64, 20))
    preview("minititle_dlc", img, new, 6)
    return save(new, orig, gp)

def start01():
    """Race start スタート -> START (white, yellow glow, as goal01; race.ark shows rect 240x96); hud and race copies
    are identical."""
    out = []
    for gp, b in [("data/cockpit/hud/start01.dds", "cockpit"), ("data/menu/race/start01.dds", None)]:
        img, orig = load(gp, b); new = clear(img.copy(), (0, 0, 256, 96))
        m = fit("START", "ariblk.ttf", 50, 214)
        put(new, style(m, (255, 255, 255, 255), glow=[(5, (255, 190, 0, 255), 1.25, 2), (1.5, (255, 200, 40, 255), 0.5, 1)], pad=16),
            (10, 17, 224, 63), clip=(0, 0, 240, 96))
        out.append(save(new, orig, gp))
    preview("start01", img, new, 2)
    return out

def CESA_W1280():
    """Boot-up piracy notice (white card on dark grey, DXT1): ご注意 -> NOTICE (red-orange), and the body in
    plain, formal English, same grey, left-aligned like the Japanese; the card is refilled with its own flat
    colour first."""
    gp = "data/logo/CESA_W1280.dds"; img, orig = load(gp, "logo"); new = img.copy()
    a = np.array(new); a[95:620, 250:1030] = (239, 239, 239, 255); new = Image.fromarray(a, "RGBA")
    m = fit("NOTICE", "segoeuib.ttf", 30, 400)
    put(new, style(m, (206, 65, 33, 255), pad=2), (440, 117, 400, 30), valign="t")
    body = ["Distributing or circulating game software over the internet without the permission of the rights "
            "holder, and downloading it while knowing it to be an illegal internet distribution, are strictly "
            "prohibited by law.", "We ask for everyone\u2019s understanding and cooperation."]
    f = ImageFont.truetype(FONTS + "segoeuib.ttf", 32); d = ImageDraw.Draw(new); y = 192
    for para in body:
        line = ""
        for w in para.split() + [None]:
            if w is None or (line and d.textlength(line + " " + w, font=f) > 715):
                d.text((287, y), line, font=f, fill=(105, 105, 105, 255)); y += 51; line = w or ""
            else: line = (line + " " + w).strip()
        y += 16
    assert y < 640, y
    preview("CESA_W1280", img, new, 1)
    return save(new, orig, gp)

# ================================================================ 9. place-name plates, battle banner kanji, counters
# (separate block: place_name plates, ope60_title, ope_w207 counter pieces; see NOTES.md "ope60_title / ark layouts")
def mask_bl(text, fname, size, var=None, ss=4, shear=0.0):
    """Text mask (L, cropped to the ink) and the baseline's row in it, so words of one style share a baseline.
    shear slants about the baseline (italic)."""
    f = font(fname, size * ss, var); dr = ImageDraw.Draw(Image.new("L", (1, 1)))
    W = int(dr.textlength(text, font=f)) + size * ss * 3; by = size * ss * 2
    im = Image.new("L", (W, size * ss * 3), 0); ImageDraw.Draw(im).text((size * ss, by), text, font=f, fill=255, anchor="ls")
    if shear: im = im.transform(im.size, Image.AFFINE, (1, shear, -shear * by, 0, 1, 0), Image.BICUBIC)
    bb = im.getbbox(); im = im.crop(bb)
    return im.resize((max(1, round(im.width / ss)), max(1, round(im.height / ss))), Image.LANCZOS), (by - bb[1]) / ss

def fit_bl(text, fname, cap, maxw, var=None, shear=0.0, minsq=0.8):
    """mask_bl with capital height cap (px), narrowed (down to minsq) or made smaller to fit maxw."""
    r, _ = mask_bl("H", fname, 200, var, ss=1); size = 200 * cap / r.height
    while True:
        m, bl = mask_bl(text, fname, max(4, round(size)), var, shear=shear)
        if m.width <= maxw: return m, bl
        if maxw / m.width >= minsq: return m.resize((maxw, m.height), Image.LANCZOS), bl
        size *= 0.97

def _over(dst, rgb, a):
    """Straight-alpha 'over' of a colour (rgb: (3,) or (H, W, 3)) with coverage a (H, W, 0-1) onto dst (H, W, 4 float)."""
    a = a[:, :, None]; da = dst[:, :, 3:4] / 255
    na = a + da * (1 - a); rgb = np.broadcast_to(np.asarray(rgb, np.float32), dst[:, :, :3].shape)
    dst[:, :, :3] = np.where(na > 0, (rgb * a + dst[:, :, :3] * da * (1 - a)) / np.maximum(na, 1e-6), dst[:, :, :3])
    dst[:, :, 3:4] = na * 255; return dst

def _blur(a, r):
    from PIL import ImageFilter
    return np.array(Image.fromarray((a * 255).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255

def _grow(a, r):
    from PIL import ImageFilter
    return np.array(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * r + 1)), np.float32) / 255

def glow_text(size, m, xy, fill, alpha=255, ring=None, glow=(), scan=None, shadow=None, grad=None):
    """RGBA picture (size) with mask m at xy: glow [(blur, rgb, strength, grow)], ring (radius, rgb, opacity) = thin
    outline outside the letters, fill rgb (or (top, bottom) with grad = (top row, bottom row)) at opacity alpha,
    scan = (period, phase, factor) dims every period-th row, shadow = (dx, dy, rgb, opacity). Returns (image, fill
    coverage array)."""
    W, H = size; M = np.zeros((H, W), np.float32); x, y = xy
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + m.width), min(H, y + m.height)
    M[y0:y1, x0:x1] = np.array(m, np.float32)[y0 - y:y1 - y, x0 - x:x1 - x] / 255
    rows = np.ones((H, 1), np.float32)
    if scan: rows[np.arange(H) % scan[0] == scan[1]] = scan[2]
    out = np.zeros((H, W, 4), np.float32)
    for r, rgb, k, g in glow:
        _over(out, rgb, (_blur(_grow(M, g) if g else M, r) * k).clip(0, 1))
    if shadow:
        dx, dy, rgb, op = shadow; S = np.roll(np.roll(M, dy, 0), dx, 1); _over(out, rgb, S * op / 255 * rows)
    if ring:
        rr, rgb, op = ring; _over(out, rgb, (_grow(M, rr) - M).clip(0, 1) * op / 255)
    if grad:
        t = ((np.arange(H, dtype=np.float32) - grad[0]) / max(1, grad[1] - grad[0])).clip(0, 1)[:, None, None]
        col = np.array(fill[0], np.float32) * (1 - t) + np.array(fill[1], np.float32) * t
        col = np.broadcast_to(col, (H, W, 3))
    else: col = fill
    _over(out, col, M * alpha / 255 * rows)
    return Image.fromarray(out.round().clip(0, 255).astype(np.uint8), "RGBA"), M

PN = "data/menu/place_name/placename_%s.dds"
# English = the game's own small English plate of each place (DECISIONS 11; all 44 plates present, none misspelt
# against docs/GLOSSARY.md, which follows them)
PLACE_EN = {
    "b01": "Faros Base", "b02": "Thrudheim Fortress", "b03": "Gladsheim Fortress", "b04": "Misos Base",
    "b05": "Fovos Base", "b06": "Orkos Base", "b07": "Nomos Base", "b08": "Kanonos Base", "b09": "Aspida Base",
    "c01": "Mimir Cave", "c02": "Ratatoskr Cave", "c03": "Volundr Cave", "c04": "Heithrun Cave", "c05": "Grotti Cave",
    "c06": "Nidhogg Cave", "c07": "Alv Cave", "c08": "Dvergr Cave", "c09": "Fevnir Cave",
    "f00": "Julia Islands", "f01": "Julia Islands", "f02": "Sierra Desert", "f03": "Madis Glacier",
    "r01": "Vafudr Ruins", "r02": "Baleygr Ruins", "r03": "Gangleri Ruins", "r04": "Alfothr Ruins",
    "r05": "Sanngetall Ruins", "r06": "Bolverkr Ruins", "r07": "Helblindi Ruins", "r08": "Hroptr Ruins",
    "r09": "Gagnrathr Ruins", "r10": "Ialc Ruins",
    "t01": "Britai City", "t02": "Leopold City", "t03": "Yue", "t04": "Daoren", "t05": "Bowen", "t06": "Moriconehill",
    "t07": "Ramad", "t08": "Raghbar", "t09": "Jurgen", "t10": "Cleef Town", "t11": "Urthr", "t12": "Verthandi",
    "t13": "Skuld"}
# Look of the big line per kind of place, measured on the Japanese plates: b bases (grey italic gothic, thin dark rim,
# 70% opaque, right-aligned), c caves (white serif-like brush, black rim, centred), f fields / t towns (light grey
# gothic, warm soft glow, right-aligned), r ruins (white, slightly italic, scan lines, right-aligned).
# cap = capital height, base = baseline row, right / centre = where the Japanese ink ended / was centred.
PLATE_STYLE = {
    "b": dict(font=(BAHN, "Bold"), shear=0.2, cap=37, base=57, right=536, alpha=179, fill=((255, 255, 255), (199, 199, 199)),
              grad=(20, 57), ring=(1, (0, 0, 0), 60), glow=[(2.0, (255, 255, 255), 0.35, 1)]),
    "c": dict(font=("constanb.ttf", None), shear=0.0, cap=39, base=58, centre=272, alpha=204, fill=(255, 255, 255),
              ring=(1, (0, 0, 0), 255), glow=[(3.0, (255, 255, 255), 0.45, 2)]),
    "f": dict(font=(BAHN, "SemiBold"), shear=0.0, cap=40, base=65, right=548, alpha=213, fill=(246, 243, 240),
              glow=[(4.0, (225, 214, 205), 0.55, 2)]),
    "r": dict(font=(BAHN, "SemiBold"), shear=0.12, cap=41, base=68, right=617, alpha=255, fill=((205, 205, 205), (240, 240, 239)),
              grad=(29, 40), scan=(2, 0, 0.9), glow=[(4.0, (255, 255, 255), 0.45, 2)]),
}
PLATE_STYLE["t"] = PLATE_STYLE["f"]

def place_plate(key, size):
    """The big English line of one place plate: (RGBA picture, fill coverage)."""
    P = dict(PLATE_STYLE[key[0]]); W, H = size
    if key == "f00": P["base"] -= 8  # f00_title01 is 80 high (the others 96)
    fname, var = P["font"]
    maxw = (P["right"] - 8) if "right" in P else W - 16
    m, bl = fit_bl(PLACE_EN[key], fname, P["cap"], maxw, var, P["shear"])
    x = P["right"] - m.width if "right" in P else P["centre"] - m.width // 2
    y = round(P["base"] - bl)
    grad = None
    if P.get("grad"): grad = (P["grad"][0], P["grad"][1]) if key[0] != "r" else (y, round(P["base"]))
    return glow_text(size, m, (x, y), P["fill"], P["alpha"], P.get("ring"), P["glow"], P.get("scan"), grad=grad)

def place_effects(key, new):
    """Effect copies of a plate, rebuilt from the new plate the way the game's were made from the Japanese:
    b title03 = white blur of the letters (title01_light); c title02 = mirrored reflection with alternating white /
    black rows fading downward, c title03 = blurred mirrored reflection."""
    from PIL import ImageFilter
    a = np.array(new, np.float32)[:, :, 3] / 255; H, W = a.shape; out = {}
    if key[0] == "b":
        core = (a > 150 / 255).astype(np.float32)
        al = _blur(core, 3) * 0.74
        im = np.zeros((H, W, 4), np.uint8); im[:, :, :3] = 255; im[:, :, 3] = (al * 255).round().clip(0, 255)
        out["title03"] = Image.fromarray(im, "RGBA")
    if key[0] == "c":
        M = Image.fromarray(((a > 0.5) * 255).astype(np.uint8))
        F = np.array(M.transform((W, H), Image.AFFINE, (1, 0, 0, 0, -0.97, 80.15), Image.BILINEAR), np.float32) / 255
        rows = np.clip(146.5 - 1.5 * np.arange(H), 0, 255)[:, None]
        im = np.zeros((H, W, 4), np.uint8); im[:, :, 3] = (F * rows).round().clip(0, 255)
        im[1::2, :, :3] = 255; im[0::2, :, :3] = (3, 0, 0)
        out["title02"] = Image.fromarray(im, "RGBA")
        F3 = np.array(M.transform((W, H), Image.AFFINE, (1, 0, 0, 0, -1, 81), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
        g = np.interp(np.arange(H), [14, 66], [0.6, 0.35])[:, None]
        im = np.zeros((H, W, 4), np.uint8); im[:, :, :3] = 255; im[:, :, 3] = (F3 * g * 255).round().clip(0, 255)
        out["title03"] = Image.fromarray(im, "RGBA")
    return out

def _sheet(name, rows, bg=(36, 38, 48, 255)):
    """Contact sheet work/pics/_preview/<name>.png: each row = (label, [pictures]) side by side, on a dark ground."""
    pad = 6; f = ImageFont.truetype(ARIAL, 12)
    W = max(sum(im.width + pad for im in ims) for _, ims in rows) + 50
    Ht = sum(max(im.height for im in ims) + pad for _, ims in rows)
    sheet = Image.new("RGBA", (W, Ht), (90, 90, 90, 255)); y = 0; d = ImageDraw.Draw(sheet)
    for label, ims in rows:
        x = 50; d.text((2, y + 2), label, font=f, fill=(255, 255, 0, 255))
        for im in ims:
            t = Image.new("RGBA", im.size, bg); t.alpha_composite(im.convert("RGBA")); sheet.paste(t, (x, y)); x += im.width + pad
        y += max(im.height for im in ims) + pad
    p = os.path.join(ROOT, "work", "pics", "_preview", name + ".png"); os.makedirs(os.path.dirname(p), exist_ok=True)
    sheet.save(p); return p

def place_names():
    """Place-name plates (data/menu/place_name): the big Japanese name -> the place's English name big, spelled as the
    game's own small English plate (PLACE_EN), in the plate's style (PLATE_STYLE); the effect copies (b title03,
    c title02/03) are rebuilt from the new plate. The small English plates and lines are not touched. Not redrawn:
    b03_title01_01 (a lone 塞, and c00_title06, a stretched effect frame: no layout uses them). s00 (the ship
    Gefion) is drawn by place_s00."""
    out = []; sheets = {}
    for key in PLACE_EN:
        gp = PN % (key + "_title01"); img, orig = load(gp)
        new, _ = place_plate(key, img.size); out.append(save(new, orig, gp))
        row = [img, new]
        for t, eff in place_effects(key, new).items():
            g2 = PN % (key + "_" + t); im2, o2 = load(g2); out.append(save(eff, o2, g2)); row += [im2, eff]
        sheets.setdefault("ft" if key[0] in "ft" else key[0], []).append((key, row))
    for k, rows in sheets.items(): _sheet("place_name_" + k, rows)
    out.append(place_s00())
    return out

def place_s00():
    """Ship plate atlas placename_s00 (Gefion's hangar / bridge): ゲフィオン -> GEFION (as the ship's own English logo
    beside it), ハンガー -> HANGAR, ブリッジ -> BRIDGE (glossary; no English line for these two): white heavy italic,
    scan lines, offset shadow, as the kana. The English logo, emblem and bars stay."""
    gp = PN % "s00"; img, orig = load(gp); new = img.copy()
    st = dict(scan=(2, 1, 0.72), glow=[(8.0, (255, 255, 255), 0.18, 3)])
    for box, text, cap, sh in [((0, 0, 337, 95), "GEFION", 50, (7, 7)), ((0, 95, 111, 53), "HANGAR", 15, (3, 3)),
                               ((111, 95, 111, 53), "BRIDGE", 15, (3, 3))]:
        x, y, w, h = box; clear(new, box)
        m, bl = fit_bl(text, BAHN, cap, w - 22 - sh[0], "Bold", shear=0.22, minsq=0.75)
        px = x + (w - m.width - sh[0]) // 2; py = y + round((h - sh[1]) / 2 + cap / 2 - bl)
        lay, _ = glow_text(img.size, m, (px, py), (252, 252, 252), 235, shadow=(sh[0], sh[1], (252, 252, 252), 110), **st)
        base = new.crop((x, y, x + w, y + h)); base.alpha_composite(lay.crop((x, y, x + w, y + h))); new.paste(base, (x, y))
    preview("placename_s00", img, new, 2, crops=[(0, 0, 340, 150)])
    return save(new, orig, gp)

# ---- ope60_title: the big start / end banners. The game builds them from 115x95 cells of this sheet (ope60-64, 69
# .ark: moji_1-4 at screen x 427/530/633/737, 103 apart, so neighbouring cells overlap by 12 px; ope62 uses only
# two, at 459 and 705). Each kanji pair is one English word drawn across its two cells.
OPE60_CELLS = [(x, 4 + 96 * r) for r in range(4) for x in (6, 129, 254, 378)]  # TXOS rects of ope60-69.ark
# (first cell, second cell, word, side): side "L" = first word of a banner (right-aligned toward the gap), "R" = second
OPE60_WORDS = [(0, 1, "BATTLE", "L"), (2, 3, "START", "R"), (4, 5, "OVER", "R"), (6, 7, "MISSION", "L"),
               (8, 9, "OBJECTIVE", "L"), (10, 11, "COMPLETE", "R"), (14, 15, "CONTINUES", "R")]
OPE60_SINGLE = [(12, "MISSION", "L"), (13, "FAILED", "R")]  # 失 / 敗 of ope62, shown 246 px apart

def ope60_title():
    """Battle start / end banners (ope60 戦闘開始 BATTLE START, ope61 戦闘終了 BATTLE OVER, ope62 失敗 MISSION FAILED,
    ope63 任務開始 MISSION START, ope64 目的達成 OBJECTIVE COMPLETE, ope69 戦闘継続 BATTLE CONTINUES): every word is
    drawn once across its two cells (the left cell keeps the first 103 columns, as the game overlaps the next cell
    on the rest), white with a soft white glow like the kanji; 失 / 敗 each get a whole word."""
    gp = "data/script/fesrat/ope60_title.dds"; img, orig = load(gp, "round_const")
    new = Image.new("RGBA", img.size, (255, 255, 255, 0)); CW, CH, STEP = 115, 95, 103
    fname, var = BAHN, "Bold Condensed"; GAP, MARG = 16, 9
    glow = [(3.2, (255, 255, 255), 0.95, 2)]
    mid = 2 * STEP + (CW - STEP) // 2  # middle of the overlap with the next word's cell, in a word's 218-px strip
    lend, rstart = mid - GAP // 2, mid - 2 * STEP + GAP // 2  # word 1 ends / word 2 starts here
    maxw = min(lend - MARG, STEP + CW - MARG - rstart)
    # one capital height for all pair words: the tallest at which every word fits (narrowed at most to 0.88)
    cap = 62
    while cap > 20 and any(fit_bl(w, fname, cap, 10 ** 4, var)[0].width * 0.88 > maxw for _, _, w, _ in OPE60_WORDS): cap -= 1
    for c1, c2, word, side in OPE60_WORDS:
        m, bl = fit_bl(word, fname, cap, maxw, var, minsq=0.88)
        x = lend - m.width if side == "L" else rstart
        y = round(CH / 2 + cap / 2 - bl) + 2
        st = STEP + (side == "R")  # the 4th cell sits 104 px after the 3rd (737 - 633)
        lay, _ = glow_text((st + CW, CH), m, (x, y), (255, 255, 255), 255, glow=glow)
        new.paste(lay.crop((0, 0, st, CH)), OPE60_CELLS[c1]); new.paste(lay.crop((st, 0, st + CW, CH)), OPE60_CELLS[c2])
    cap1 = cap  # 失 / 敗: one word per cell, same height for both
    while cap1 > 20 and any(fit_bl(w, fname, cap1, 10 ** 4, var)[0].width * 0.85 > CW - 2 * MARG for _, w, _ in OPE60_SINGLE): cap1 -= 1
    for c, word, side in OPE60_SINGLE:
        m, bl = fit_bl(word, fname, cap1, CW - 2 * MARG, var, minsq=0.85)
        x = CW - MARG - m.width if side == "L" else MARG
        y = round(CH / 2 + cap1 / 2 - bl) + 2
        lay, _ = glow_text((CW, CH), m, (x, y), (255, 255, 255), 255, glow=glow)
        new.paste(lay, OPE60_CELLS[c])
    preview("ope60_title", img, new, 1)
    # how the banners look assembled (cells at the .ark positions, on a dark ground)
    banners = [("ope60", [(0, 427), (1, 530), (2, 633), (3, 737)]), ("ope61", [(0, 427), (1, 530), (4, 633), (5, 737)]),
               ("ope62", [(12, 459), (13, 705)]), ("ope63", [(6, 427), (7, 530), (2, 633), (3, 737)]),
               ("ope64", [(8, 427), (9, 530), (10, 633), (11, 737)]), ("ope69", [(0, 427), (1, 530), (14, 633), (15, 737)])]
    rows = []
    for name, cells in banners:
        for sheet in (img, new):
            s = Image.new("RGBA", (500, CH), (0, 0, 0, 0))
            for c, sx in cells:
                cx, cy = OPE60_CELLS[c]; s.alpha_composite(sheet.crop((cx, cy, cx + CW, cy + CH)), (sx - 390, 0))
            rows.append((name, [s]))
    _sheet("ope60_title_banners", rows, bg=(20, 30, 60, 255))
    return save(new, orig, gp)

# ---- ope_w207 counter pieces: each 170x48 cell is one whole counter (ope_w207/w208, ope_i302/i303/i309 .ark show
# the cell at screen x 555 and put the big digits 88-124 px into it, the small ones under them)
W207_COUNTERS = [((342, 283), "MIN"), ((171, 283), "SEC"), ((171, 331), None), ((342, 331), "MIN"), ((0, 379), "SEC")]

def ope_w207_counters(img, new):
    """残り .. 分 / 秒 / 個 -> "REMAINING .. MIN / SEC" (個: "REMAINING .." alone) in the cell's own colours; the small
    LAST / MIN / SEC line stays. Called from ope_w207."""
    a = np.array(img)
    for (x, y), unit in W207_COUNTERS:
        g = a[y + 5:y + 34, x + 20:x + 70]; g = g[(g[:, :, 3] > 40) & (g[:, :, 3] < 160)]
        fill, glow = ORANGE if g[:, 1].mean() < 170 else LIME
        clip = (x, y, 170, 34); clear(new, clip)
        for text, (bx, al) in [("REMAINING", (86, "r")), (unit, (126, "l"))]:
            if not text: continue
            m = fit(text, BAHN, 16, 80, var="Bold Condensed", minsq=0.72)
            box = (x + bx - m.width, y + 10, m.width, 20) if al == "r" else (x + bx, y + 10, m.width, 20)
            put(new, style(m, fill, glow=glow, pad=10), box, clip=clip)
    return new

PICS = [copyright, title_logo02, ttl_menutext_01, opt_text01, opt_text00, opt_logo00, opt_brighttext, ope_w207, ope29,
        front_attention, hud_cockpit_01, hud_rescue, hud_select_off, goal01, course_menu00, hud_menu_text00, hud_menu00,
        hud_mapname00, hud_mapname01, hud_maptext_00, time_menu, dialog_text, stay_tx_dialogue,
        hud_cguide, hanger_guide, race_cleartime, gallery_series, title_credit]

# pictures of block 8 (hangar, gallery, viewer, logo, race / quest_clear leftovers)
PICS += [hangar_menu01, hangar_menu02, hangar_takeoff, hng_develop_bar, hng_itembox_logo, hangar_text00, hangar_text01,
         hng_custom_icon00, hng_field_name, hng_selectguide, hng_selectguide_weapon, gallery_menu01, viewer_guide,
         weapon_names, hng_mcard_fpd, minititle_dlc, start01, CESA_W1280]

PICS += [ope60_title, place_names]  # block 9

# ---- block 10: data/script/fesrat_m (quest / chapter cards shown by CreateArkLayout, see NOTES "fesrat_m")
FM = "data/script/fesrat_m/%s.dds"
# English = the quest's name in our quest list (script/en/jobs/mainquest.json), so card and menus match. The picture
# numbers are the game's own (not the quest numbers); 03_02 "Let's Fire!!!" and 06_02 "Planet Cradle" are English already.
QUEST_TITLE = {
    "01_01": "1-1", "01_02": "1-2", "01_03": "1-3", "01_04": "1-4", "01_05": "1-5", "01_06": "1-6", "01_07": "1-7",
    "01_08": "1-8", "02_01": "2-1", "02_02": "2-2", "02_03": "2-3", "02_04": "2-4", "02_05": "2-5", "03_01": "3-1",
    "03_03": "3-3", "03_04": "3-4", "03_05": "3-5", "04_01": "4-1", "04_02": "4-2", "04_03": "4-3", "04_04": "4-4",
    "05_01": "5-1", "05_02": "5-2", "05_03": "5-3", "05_04": "5-4", "06_01": "6-1", "06_03": "6-3", "06_04": "6-4",
    "06_05": "6-5", "07_01": "7-1", "07_02": "7-2", "07_03": "7-3", "07_04": "7-4", "08_01": "8-1", "08_02": "8-2",
    "09_01": "8-3", "09_02": "8-4", "10_01": "9-1", "10_02": "9-2"}
CHAPTER_EN = ["Planet Ouroboros", "Summoned by the Ruins", "Fold Out", "Land of Sand", "A Desperate Rescue",
              "First Live", "The Madness of Havamal", "Sharon's Revenge", "Voices across the Galaxy"]
CHAPTER_NO = ["One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"]
GOLD = (255, 191, 3)

def _quest_names():
    import json
    d = json.load(open(os.path.join(ROOT, "script", "en", "jobs", "mainquest.json"), encoding="utf-8"))
    out = {}
    for k, v in d.items():
        if ":" not in k and k.startswith("R_MainQuest") and " " in v: n, t = v.split(" ", 1); out[n] = t.strip()
    return out

def gold_card(size, text, cap, base, centre, maxw, glow_k=1.0):
    """White text with the cards' gold halo (measured on the game's own "Planet Cradle": white core turning slightly
    cream in the middle, halo (255,191,3) about 160 opaque at the letter edge, fading out over ~9 px)."""
    m, bl = fit_bl(text, BAHN, cap, round(maxw / 1.12), "SemiBold", minsq=0.72)
    m = m.resize((round(m.width * 1.12), m.height), Image.LANCZOS)  # the game's lettering is wider than Bahnschrift
    x = centre - m.width // 2; y = round(base - bl)
    r = cap / 48
    return glow_text(size, m, (x, y), ((255, 255, 255), (255, 255, 240)), 255, None,
                     [(3.0 * r, GOLD, 0.95 * glow_k, max(1, round(r)))], grad=(y, y + m.height // 2))[0]

def quest_titles():
    names = _quest_names(); out = []; rows = []
    for k, q in QUEST_TITLE.items():
        gp = FM % ("quest_title_" + k); img, orig = load(gp)
        new = gold_card(img.size, names[q], 48, 72, 320, 600)
        out.append(save(new, orig, gp)); rows.append((k, [img, new]))
    ref, _ = load(FM % "quest_title_06_02"); rows.insert(0, ("ref", [ref]))
    _sheet("quest_titles", rows); return out

def chapter_titles():
    out = []; rows = []
    for i, t in enumerate(CHAPTER_EN, 1):
        gp = FM % f"chapter_title_{i:03d}"; img, orig = load(gp)
        new = gold_card(img.size, t, 78, 108, 640, 1220); out.append(save(new, orig, gp))
        gp2 = FM % f"chapter_t_{i:03d}"; im2, o2 = load(gp2)
        new2 = gold_card(im2.size, "Chapter " + CHAPTER_NO[i - 1], 18, 44, 64, 120, 0.8); out.append(save(new2, o2, gp2))
        rows.append((str(i), [img, new, im2, new2]))
    _sheet("chapter_titles", rows); return out

def fesrat_plates():
    """fesrat_m's own copies of the place plates: identical originals take our menu replacement; a differing big line
    (r06_title01) is drawn again on its own original."""
    import shutil
    out = []; src = os.path.join(OUT, "data", "menu", "place_name")
    for f in sorted(os.listdir(src)):
        gp = FM % f[:-4]
        try: o2 = source(gp)
        except KeyError: continue
        if o2 == source("data/menu/place_name/" + f):
            dst = os.path.join(OUT, *gp.split("/")); os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(src, f), dst); out.append(dst)
        elif f.endswith("_title01.dds") and f[10:13] in PLACE_EN:
            img, orig = load(gp); new, _ = place_plate(f[10:13], img.size); out.append(save(new, orig, gp))
        else: print("  fesrat_m copy differs, left:", f)
    return out

PICS += [quest_titles, chapter_titles]  # block 10 (fesrat_plates runs after place_names)
PICS += [fesrat_plates]

def loadpict_names():
    """Block 11: English character names on the loading pictures (tools/lpnames.py says how)."""
    import lpnames; return lpnames.run(sys.modules[__name__])
PICS += [loadpict_names]


# ---------------------------------------------------------------- 12. found by the layout / wide-picture checks
def tex_ef_loc06():
    """Out-of-area wall (a 3D effect texture; the game tints it red): [戦闘区域外] -> [OUT OF COMBAT AREA]. The
    brackets, "- NO THROUGH ROAD -" and the small lines under it stay. White with a soft white halo like the
    original."""
    gp = "data/effect/tex_ef_loc06.dds"; img, orig = load(gp); new = clear(img.copy(), (34, 0, 446, 79))   # the kanji reach row 76, their halo row 81
    m = fit("OUT OF COMBAT AREA", BAHN, 46, 430, var="Bold Condensed", minsq=0.6)
    put(new, style(m, (255, 255, 255, 255), glow=[(6, (255, 255, 255, 255), 0.55, 2)], pad=10), (41, 12, 430, 56),
        clip=(34, 0, 446, 79))
    preview("tex_ef_loc06", img, new, 2)
    return save(new, orig, gp)

def wanted_name000():
    """Bounty window name (cockpit HUD layout, rect 0,0,192,16): バーソロミュー・ロバーツ -> Bartholomew Roberts."""
    gp = "data/cockpit/hud/wanted_name000.dds"; img, orig = load(gp, "cockpit"); new = clear(img.copy(), (0, 0, 192, 16))
    m = fit("Bartholomew Roberts", BAHN, 10, 186, var="SemiBold", minsq=0.7)
    put(new, style(m, (255, 255, 255, 255), pad=2), (3, 0, 186, 16), align="l", clip=(0, 0, 192, 16))
    preview("wanted_name000", img, new, 4)
    return save(new, orig, gp)

PICS += [tex_ef_loc06, wanted_name000]

# 13. Britai City (user's name choice 2026-12-13, DECISIONS 23): the game's own small English line under the town's
# plate printed "Vrlitwhai City"; redrawn as "Britai City" in the same place, letter height and width (Arial
# stretched to the original's wide letters), title03 = the same blurred (as the game's own copy).
def place_t01_small():
    from PIL import ImageFilter
    out = []; S = 4; cap, right, top = 16, 283, 8
    def line(text, k=None):
        F = ImageFont.truetype(ARIAL, int(cap * S / 0.716))  # Arial cap height = 0.716 em
        b = F.getbbox(text); w, h = b[2] - b[0], b[3] - b[1]
        im = Image.new("L", (w + 8, h + 8)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), text, 255, font=F)
        return im, w
    _, wv = line("Vrlitwhai City"); k = 207 * S / wv
    m, w = line("Britai City"); m = m.resize((int(m.size[0] * k), m.size[1]), Image.LANCZOS)
    m = m.resize((max(1, m.size[0] // S), max(1, m.size[1] // S)), Image.LANCZOS)
    F = ImageFont.truetype(ARIAL, int(cap * S / 0.716)); toff = (F.getbbox("B")[1] - F.getbbox("Britai City")[1]) // S
    gp2 = PN % "t01_title02"; img2, orig2 = load(gp2); new2 = Image.new("RGBA", img2.size, (255, 255, 255, 0))
    a = Image.new("L", img2.size); a.paste(m, (right + 4 - m.size[0], top - 1 - toff)); new2.putalpha(a)
    out.append(save(new2, orig2, gp2))
    gp3 = PN % "t01_title03"; img3, orig3 = load(gp3)
    a3 = np.array(new2.filter(ImageFilter.GaussianBlur(1.75)))[:, :, 3].astype(float)
    a3 = a3 * (np.array(img3)[:, :, 3].max() / max(1, a3.max()))
    new3 = Image.new("RGBA", img3.size, (255, 255, 255, 0)); new3.putalpha(Image.fromarray(a3.clip(0, 255).astype(np.uint8)))
    out.append(save(new3, orig3, gp3))
    preview("place_t01_small", img2, new2, 3); return out
PICS += [place_t01_small]


def main():
    only = sys.argv[1:]
    for fn in PICS:
        if only and fn.__name__ not in only: continue
        r = fn()
        for p in (r if isinstance(r, list) else [r]): print(fn.__name__, "->", os.path.relpath(p, ROOT))

if __name__ == "__main__":
    main()

