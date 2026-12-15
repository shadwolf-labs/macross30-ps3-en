"""Loading pictures (data/loadpict/loadpictNNN.dds + _s thumbnails): the character name written over the picture in
Japanese (シェリル・ノーム ...) is taken out and the English name drawn the same way. Called from pics.py (block 11).

How the game drew them: the name is a light grey layer ADDED over the whole picture (art included), +102 or +128
brightness, clipping at white. Each character exists twice with identical art and name: over scenery (009-035) and
over the plain grey menu background (053-083). That pair gives the exact name layer:
  - grey version: name layer = picture - grey background (the background is a 108/114 watermark pattern, taken as
    the per-pixel median over the 11 grey pictures where they show plain grey);
  - background pixels are those that differ between the pair (the art is the same in both).
Removal: grey version, background: subtract the layer. Scenery version, background: fill in from the surroundings
(the scenery behind is soft; the layer clips there, so it cannot be subtracted). Over the art (both versions): a
pixel whose colour is a nearby art colour + the layer amount (channels at white allowed) gets that art colour; a thin
ring around such pixels is filled in. Then the English name is added the same way (+k, white), left-aligned where the
Japanese started, capital height 34 px, Bahnschrift Bold widened. The _s thumbnails (426x240) get the new name band
scaled down from the new full picture."""
import numpy as np
from PIL import Image, ImageFilter

# (scenery, grey, name span x0..x1 at full size, English name)
PAIRS = [(9, 53, 735, 1205, "SHERYL NOME"), (10, 54, 735, 1090, "RANKA LEE"), (11, 55, 858, 1182, "BASARA NEKKI"),
         (12, 56, 92, 642, "MYLENE JENIUS"), (21, 65, 94, 458, "MAO NOME"), (22, 66, 94, 452, "SARA NOME"),
         (23, 67, 680, 1152, "LYNN MINMAY"), (24, 68, 166, 424, "MISA HAYASE"), (33, 81, 94, 578, "MINA FORTE"),
         (34, 82, 92, 742, "MYUNG FANG LONE"), (35, 83, 520, 1062, "SHARON APPLE")]
Y0, Y1 = 566, 620          # name rows (the underline at 619-621 and the series line below are kept)
GP = "data/loadpict/loadpict%03d%s.dds"

def _dil(m, s): return np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(s))) > 0

def _inpaint(X, M, it=600):
    X = X.copy()
    for _ in range(it):
        nb = (np.roll(X, 1, 0) + np.roll(X, -1, 0) + np.roll(X, 1, 1) + np.roll(X, -1, 1)) / 4
        X[M] = nb[M]
    return X

def _grey_bg(G):
    neutral = (G.max(-1) - G.min(-1) < 4) & (G.mean(-1) > 95) & (G.mean(-1) < 125)
    with np.errstate(all="ignore"):
        import warnings; warnings.simplefilter("ignore")
        bg = np.nanmedian(np.where(neutral, G.mean(-1), np.nan), 0)
    M = ~np.isfinite(bg); X = np.where(M, 111, bg)
    X = _inpaint(X, M, 800); X[M] = np.where(X[M] < 111, 108, 114)
    return X

def _clean(X, O, D, k, x0, x1, scenery):
    reg = np.zeros(D.shape, bool); reg[Y0:Y1, x0:x1] = True
    sub = (slice(Y0 - 14, Y1 + 14), slice(x0 - 14, x1 + 14))
    # over the art: colour = a nearby art colour + k (clipped channels: that colour + k reaches white)
    win = (slice(Y0 - 12, Y1 + 12), slice(x0 - 12, x1 + 12))
    Xs = X[win]; core = np.zeros(Xs.shape[:2], bool); rep = Xs.copy()
    cl = Xs >= 250; valid = (~cl).any(-1) & ((Xs - k).max(-1) >= -4)
    for dy in range(-10, 11, 2):
        for dx in range(-10, 11, 2):
            if dx == 0 and dy == 0: continue
            q = np.roll(np.roll(Xs, dy, 0), dx, 1)
            ok = np.where(cl, q + k >= 245, abs(q - (Xs - k)) < 10).all(-1) & valid & ~core
            rep[ok] = q[ok]; core |= ok
    C = np.zeros(D.shape, bool); C[win] = core; C &= reg & ~D
    REP = X.copy(); REP[win] = rep
    Y = X.copy(); Y[C] = REP[C]
    if scenery:
        U = _dil(reg & D & (O > 2), 3) & reg & D
    else:
        Y = np.where((reg & D)[..., None], np.clip(Y - O[..., None], 0, 255), Y)
        U = reg & D & (X.max(-1) >= 250) & _dil(O > k * 0.4, 5)
    U |= reg & ~D & _dil(C, 5) & ~C
    Y[sub] = _inpaint(Y[sub], U[sub])
    return Y

def run(pics):
    L = lambda n: np.array(pics.load(GP % (n, ""))[0]).astype(float)
    imgs = {n: L(n) for a, b, *_ in PAIRS for n in (a, b)}
    bg = _grey_bg(np.stack([imgs[b][:, :, :3] for a, b, *_ in PAIRS]))
    out = []
    for a, b, x0, x1, name in PAIRS:
        A, B = imgs[a][:, :, :3], imgs[b][:, :, :3]; D = abs(A - B).max(-1) > 6
        O = np.clip(np.where(B.max(-1) - B.min(-1) < 6, B.mean(-1) - bg, 0), 0, None)
        k = 128 if np.median(O[Y0:Y1][(O[Y0:Y1] > 60) & D[Y0:Y1]]) > 115 else 102
        # English name: capital height 34, baseline 616, widened up to 1.25x within the span
        m = pics.fit(name, "bahnschrift.ttf", 34, x1 - x0, "Bold", minsq=0.7)
        if m.width * 1.25 <= x1 - x0: m = m.resize((round(m.width * 1.25), m.height), Image.LANCZOS)
        else: m = m.resize((x1 - x0, m.height), Image.LANCZOS) if m.width < x1 - x0 else m
        M = np.zeros(D.shape); mm = np.array(m) / 255.0; yb = 616 - mm.shape[0]
        M[yb:yb + mm.shape[0], x0:x0 + mm.shape[1]] = mm
        for n, X, scen in ((a, A, True), (b, B, False)):
            Y = np.clip(_clean(X, O, D, k, x0, x1, scen) + k * M[..., None], 0, 255)
            img, orig = pics.load(GP % (n, ""))
            arr = np.array(img); arr[:, :, :3] = np.round(Y).astype(np.uint8)
            new = Image.fromarray(arr, "RGBA"); out.append(pics.save(new, orig, GP % (n, "")))
            # thumbnail: the name band of the scaled-down new picture
            simg, sorig = pics.load(GP % (n, "_s"))
            small = np.array(new.resize(simg.size, Image.LANCZOS)); sa = np.array(simg)
            sy0, sy1 = int(Y0 * simg.height / 720) - 1, int(np.ceil(Y1 * simg.height / 720)) + 1
            sx0, sx1 = int((x0 - 4) * simg.width / 1280), int(np.ceil((x1 + 4) * simg.width / 1280))
            sa[sy0:sy1, sx0:sx1, :3] = small[sy0:sy1, sx0:sx1, :3]
            out.append(pics.save(Image.fromarray(sa, "RGBA"), sorig, GP % (n, "_s")))
    return out
