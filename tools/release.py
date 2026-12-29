"""Release: make the xdelta (VCDIFF) patch from the decrypted image (the Redump image decrypted with its disc key,
docs/PLAN.md) to the translated disc, check it by applying it to the original window by
window, and write work/release/ (patch + README.txt with checksums). Copied from the Megazone 23 PS3 project.
Everything is read in 1 MiB windows (never the whole disc in RAM).

  python -X utf8 tools/release.py VERSION --disc test_NAME/M30_NAME.iso
"""
import hashlib, os, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import vcdiff

NAME = "Macross 30"
ORIGINAL = os.path.join(ROOT, "Macross 30 - Ginga o Tsunagu Utagoe (Japan).iso")      # decrypted (NOTES "The image")
SRC_SIZE = 16317612032
SRC_MD5 = "89e8e3665b598b92faeb47da65ab8a63"
SRC_SHA1 = "85c3b4df3a9121ebf2cf2d1461273bdd2758e535"
HDR = b"\xd6\xc3\xc4\x00\x00"


class Sums:
    def __init__(self):
        self.n, self.crc, self.md5, self.sha1 = 0, 0, hashlib.md5(), hashlib.sha1()

    def add(self, b):
        self.n += len(b); self.crc = zlib.crc32(b, self.crc); self.md5.update(b); self.sha1.update(b)

    def __str__(self):
        return "%d bytes, CRC32 %08X, MD5 %s, SHA-1 %s" % (self.n, self.crc, self.md5.hexdigest(),
                                                            self.sha1.hexdigest())


def apply_window(win, seg):
    """one VCDIFF window (as written by vcdiff.window) applied to its source segment."""
    assert win[0] == 0x05
    p = 1; ssz, p = vcdiff.rint(win, p); spos, p = vcdiff.rint(win, p)
    enc, p = vcdiff.rint(win, p); tsz, p = vcdiff.rint(win, p); p += 1
    dl, p = vcdiff.rint(win, p); il, p = vcdiff.rint(win, p); al, p = vcdiff.rint(win, p)
    ck = int.from_bytes(win[p:p + 4], "big"); p += 4
    data = win[p:p + dl]; p += dl; ins = win[p:p + il]; p += il; ad = win[p:p + al]
    t = bytearray(); dp = ip = ap = 0
    while ip < len(ins):
        c = ins[ip]; ip += 1; sz, ip = vcdiff.rint(ins, ip)
        if c == 1: t += data[dp:dp + sz]; dp += sz
        else: a, ap = vcdiff.rint(ad, ap); t += seg[a:a + sz]
    assert len(t) == tsz and zlib.adler32(bytes(t)) == ck
    return bytes(t)


def main(argv):
    version = argv[0]; disc = os.path.join(ROOT, argv[argv.index("--disc") + 1])
    out = os.path.join(ROOT, "work", "release"); os.makedirs(out, exist_ok=True)
    assert os.path.getsize(ORIGINAL) == SRC_SIZE == os.path.getsize(disc)
    pname = "%s.English.%s.xdelta" % (NAME.replace(" ", "."), version); ppath = os.path.join(out, pname)
    ss, ts = Sums(), Sums(); changed = 0
    with open(ORIGINAL, "rb") as fs, open(disc, "rb") as ft, open(ppath, "wb") as fp:
        fp.write(HDR)
        for o in range(0, SRC_SIZE, vcdiff.WIN):
            s, t = fs.read(vcdiff.WIN), ft.read(vcdiff.WIN)
            ss.add(s); ts.add(t); changed += s != t
            fp.write(vcdiff.window(s, t, o))
    assert ss.md5.hexdigest() == SRC_MD5 and ss.sha1.hexdigest() == SRC_SHA1, "not the decrypted image"
    print("original (decrypted):", ss)
    print("translated disc:", ts)
    print("patch %s: %.1f MB, %d of %d MiB windows changed" % (pname, os.path.getsize(ppath) / 1e6, changed,
                                                               SRC_SIZE // vcdiff.WIN), flush=True)
    # check: apply the patch to the original window by window and compare with the disc
    k = Sums()
    with open(ppath, "rb") as fp, open(ORIGINAL, "rb") as fs, open(disc, "rb") as ft:
        patch = fp.read(); assert patch[:5] == HDR; p = 5
        while p < len(patch):
            q = p + 1
            ssz, q = vcdiff.rint(patch, q); spos, q = vcdiff.rint(patch, q); enc, q = vcdiff.rint(patch, q)
            end = q + enc; fs.seek(spos); seg = fs.read(ssz)
            t = apply_window(patch[p:end], seg)
            assert t == ft.read(len(t)), "patch does not reproduce the disc at %d" % spos
            k.add(t); p = end
    assert k.md5.hexdigest() == ts.md5.hexdigest()
    print("patch applied to the decrypted image gives the translated disc:", k)
    open(os.path.join(out, "README.txt"), "w", encoding="utf-8", newline="\r\n").write(
        "Macross 30: Voices across the Galaxy (PS3) - English translation %s by shadwolf-labs\n"
        "(original title: Macross 30: Ginga o Tsunagu Utagoe, Bandai Namco Games / ARTDINK 2013, BLJS-10184)\n\n"
        "1. Start from the Redump dump (redump.org disc 98430; BLJS-10184, 16,317,612,032 bytes,\n"
        "   CRC32 EEC076F4, MD5 ddbc772d6a245aa2be6463000fd9f1e0, SHA-1 399dd7cdfa1d17c984716fb993f8c26874d8b151).\n"
        "   Decrypt it with its disc key 0F2763C6799F47F6ED67CCF57637447B, e.g. with PS3Dec.\n"
        "   The decrypted image must be:\n   %s\n"
        "2. Apply \"%s\" with Delta Patcher or another xdelta patcher to the decrypted image.\n\n"
        "Before you play:\n"
        "- Delete any Macross 30 game data already on the console (XMB: Game > Game Data Utility; not your saves).\n"
        "  The game copies its data to the hard drive on first boot and keeps using that copy, so an old Japanese\n"
        "  copy would still be used after patching.\n"
        "- Do not install the official 1.01 / 1.02 updates with this version: they override parts of the\n"
        "  translation. If one is already installed, delete it in the same place.\n\n"
        "Patched (decrypted) image:\n  %s\n" % (version, ss, pname, k))
    print("->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
