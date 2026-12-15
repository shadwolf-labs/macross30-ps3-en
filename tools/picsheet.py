"""Contact sheets of extracted pictures (work/pics) for review: python -X utf8 tools/picsheet.py FOLDER [cell]
-> work/pics/_sheets/<folder>_N.png (max 48 pictures per sheet, file names under each)."""
import glob, os, sys
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def main():
    folder = sys.argv[1]; cell = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    fs = sorted(glob.glob(os.path.join(ROOT, "work", "pics", folder, "*.png")))
    out = os.path.join(ROOT, "work", "pics", "_sheets"); os.makedirs(out, exist_ok=True)
    cols = 1600 // cell
    for n in range(0, len(fs), 48):
        part = fs[n:n + 48]; rows = (len(part) + cols - 1) // cols
        S = Image.new("RGB", (cols * cell, rows * (cell + 14)), (70, 70, 90)); d = ImageDraw.Draw(S)
        for i, f in enumerate(part):
            im = Image.open(f).convert("RGBA"); im.thumbnail((cell - 4, cell - 4))
            bg = Image.new("RGBA", im.size, (35, 35, 50, 255)); bg.alpha_composite(im)
            x, y = (i % cols) * cell, (i // cols) * (cell + 14); S.paste(bg.convert("RGB"), (x + 2, y + 2))
            d.text((x + 2, y + cell), os.path.basename(f)[:-4][:cell // 6], fill=(255, 255, 0))
        p = os.path.join(out, folder.replace("/", "_") + f"_{n // 48}.png"); S.save(p); print(p)
main()
