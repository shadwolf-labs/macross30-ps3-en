"""ARTDINK .ark layouts (NOTES.md): texture names (TEXS) and the rects cut from them (TXOS).
  python -X utf8 -I tools/ark.py FILE.ark  -> one line per rect: index, texture, x, y, w, h"""
import struct, sys

def rects(b):
    """[(index, texture name, x, y, w, h)]"""
    p = 0x20; tex = []; out = []
    while p < len(b) - 16 and b[p:p + 4] == b"ARK ":
        tag = b[p:p + 8]; size, = struct.unpack("<I", b[p + 8:p + 12]); body = b[p + 16:p + 16 + size]
        if tag == b"ARK TEXS":
            k, rs, o = struct.unpack("<III", body[:12])
            tex = [body[o + rs * i:o + rs * (i + 1)].split(b"\0")[0].decode("ascii", "replace") for i in range(k)]
        elif tag == b"ARK TXOS":
            k, rs, o = struct.unpack("<III", body[:12])
            for i in range(k):
                _, _, ti, x, y, w, h = struct.unpack("<7I", body[o + i * rs:o + i * rs + 28])
                out.append((i, tex[ti] if ti < len(tex) else "?", x, y, w, h))
        p = (p + 16 + size + 15) & ~15
    return out

if __name__ == "__main__":
    for r in rects(open(sys.argv[1], "rb").read()): print(*r)
