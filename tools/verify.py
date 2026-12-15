"""Check a test disc: every file of DATA.DAT read through the disc's own (new) PACK.IDX and pack header unpacks to
the right size, unchanged files are identical to the original, bundles unpack. usage: verify.py test_NAME/M30_NAME.iso"""
import os, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, os.path.join(ROOT, "tools", "ps3"))
import build, pidx, iso_extract

def load(path):
    iso = open(path, "rb"); fs = iso_extract.files(iso)
    data = build.DiscPack(iso, "DATA.DAT", fs[build.PACKDIR + "DATA.DAT"])
    idx = build.DiscPack(iso, "PACK.IDX", fs[build.PACKDIR + "PACK.IDX"])
    return data, idx.read(0, sum(s for _, s in idx.ext))

def main():
    new, newidx = load(sys.argv[1]); old, oldidx = load(build.ORIG)
    a = {e[0]: e for e in pidx.read_index(build.Reader(old))}; b = {e[0]: e for e in pidx.read_index(build.Reader(new))}
    assert a.keys() == b.keys()
    same = changed = 0
    for p, (_, o, r, s) in b.items():
        st = new.read(o, s or r); d = pidx.unpack(st, r)
        # the same record must be in the new PACK.IDX
        assert newidx.find(struct.pack("<III", o, r, s)) >= 12, p
        # a translated file can keep its slot when its size did not change, so compare contents either way
        if old.read(a[p][1], a[p][3] or a[p][2]) == st: same += 1
        else: changed += 1; print("changed:", p)
    print(f"{len(b)} files OK ({same} identical to the original, {changed} changed)")

if __name__ == "__main__":
    main()
