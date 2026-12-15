"""Find the burned-in captions of the Seminar lectures: the lower part of the picture (where info boxes and name
plates appear) is split into stretches where it stays the same; one crop per stretch goes on a numbered sheet,
work/movies/semi_frames/caps_<movie>.png (label = first second), to be read by eye. Title cards (white
screens) are listed too.  usage: python -X utf8 tools/semi_caps.py [movie ...]"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "work", "movies", "semi_frames")
BAND = (0, 250, 640, 360)

def blockdiff(a, b, k=40):
    """largest mean difference over k x k patches (a small caption on a still picture counts)"""
    d = np.abs(a - b); h, w = d.shape
    return d[:h // k * k, :w // k * k].reshape(h // k, k, w // k, k).mean((1, 3)).max()

def main():
    names = sys.argv[1:] or sorted(os.path.basename(p) for p in glob.glob(os.path.join(D, "SEMI*")) if os.path.isdir(p))
    os.makedirs(os.path.join(D, "caps"), exist_ok=True)
    for n in names:
        fs = sorted(glob.glob(os.path.join(D, n, "s*.jpg")))
        A = [np.asarray(Image.open(f).crop(BAND).convert("L"), dtype=np.float32) for f in fs]
        segs, kept = [], None
        for i in range(len(A) - 1):   # a caption holds still >= 2 s; keep a picture unlike the last one kept
            if np.mean(np.abs(A[i] - A[i + 1])) > 6: continue
            if kept is None or blockdiff(A[i], kept, 20) > 14: segs.append((i, fs[i])); kept = A[i]
        cols, cw, ch, per = 2, 640, 110, 16
        for page in range((len(segs) + per - 1) // per):
            part = segs[page * per:(page + 1) * per]
            sheet = Image.new("RGB", (cols * cw, ((len(part) + cols - 1) // cols) * ch), (40, 40, 40))
            d = ImageDraw.Draw(sheet)
            for k, (i, f) in enumerate(part):
                x, y = (k % cols) * cw, (k // cols) * ch
                sheet.paste(Image.open(f).crop(BAND), (x, y))
                d.rectangle((x, y, x + 46, y + 14), fill=(0, 0, 0)); d.text((x + 2, y + 1), f"{i}s", fill=(255, 255, 0))
            sheet.save(os.path.join(D, "caps", f"{n}_p{page + 1}.png"))
        print(n, len(fs), "s,", len(segs), "stretches")

if __name__ == "__main__":
    main()
