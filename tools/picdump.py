"""Extract pictures (DDS) from DATA.DAT and the extracted bundles to PNG for review.
usage: python -X utf8 tools/picdump.py PREFIX [PREFIX...]   -> work/pics/<game path>.png (+ .txt with format)"""
import io, os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); import pidx

def save(path, d):
    out = os.path.join(ROOT, "work", "pics", *path.split("/"))[:-4] + ".png"
    if os.path.exists(out): return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    try: Image.open(io.BytesIO(d)).save(out)
    except Exception as e: print("skip", path, e)

def main():
    pre = tuple(sys.argv[1:]); seen = set()
    for top in [os.path.join(ROOT, "work", "bundles")]:
        for d, _, fs in os.walk(top):
            for f in fs:
                p = os.path.relpath(os.path.join(d, f), top).replace(os.sep, "/").split("/", 1)[1]
                if p.endswith(".dds") and p.startswith(pre) and p not in seen:
                    seen.add(p); save(p, open(os.path.join(d, f), "rb").read())
    f = open(os.path.join(ROOT, "work", "disc", "DATA.DAT"), "rb")
    for p, o, r, s in pidx.read_index(f):
        if p.endswith(".dds") and p.startswith(pre) and p not in seen:
            seen.add(p); f.seek(o); save(p, pidx.unpack(f.read(s or r), r))
    print(len(seen), "pictures")

if __name__ == "__main__":
    main()
