"""Unit placement files data/locate/**.csv (Shift-JIS, in DATA.DAT): translate the display-name column (表示名,
3rd column: the name shown on a targeted unit) from script/en/locate/display_names.json. Every other byte stays
as it is (column headers too: the program looks them up by name, DECISIONS 18).
  python -X utf8 tools/locate.py   -> work/replace/data/locate/... (only files that change)"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__)); import pidx
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def translate(b, names):
    """CSV bytes -> (new bytes, cells changed). Only whole cells of column 3 outside quoted fields."""
    out = []; n = 0; inq = False; head = True
    for line in b.split(b"\n"):
        if not inq and not head:
            p = line.split(b",", 3)
            if len(p) == 4:
                cell = p[2].decode("cp932", "replace")
                if cell in names:
                    p[2] = names[cell].encode("cp932"); line = b",".join(p); n += 1
        head = False
        if line.count(b'"') % 2: inq = not inq
        out.append(line)
    return b"\n".join(out), n

def main():
    names = {k: v for k, v in json.load(open(os.path.join(ROOT, "script", "en", "locate", "display_names.json"),
                                             encoding="utf-8")).items() if not k.startswith("_")}
    f = open(os.path.join(ROOT, "work", "disc", "DATA.DAT"), "rb"); files = cells = 0
    for path, off, real, stored in pidx.read_index(f):
        if not (path.startswith("data/locate/") and path.endswith(".csv")): continue
        f.seek(off); b = pidx.unpack(f.read(stored or real), real)
        assert b.split(b"\n", 1)[0].split(b",")[2].decode("cp932") == "表示名", path
        new, n = translate(b, names)
        if not n: continue
        dst = os.path.join(ROOT, "work", "replace", path); os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "wb").write(new); files += 1; cells += n
    print(f"{files} placement files, {cells} display names translated")

if __name__ == "__main__":
    main()
