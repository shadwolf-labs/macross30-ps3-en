"""v1.1 without our script: one standard xdelta patch for Delta Patcher / xdelta3 (DECISIONS 31).
usage: python -X utf8 tools/release11_manual.py      -> work/update/kit11/manual/Macross.30.English.v1.1.manual.xdelta
Source = the player's files joined in this order (copy /b or cat): original decrypted image, EBOOT.elf, data_patch.dat,
pack_patch.idx, sound_patch.dat. The windows of files/english.dat are kept; those under the four new files are made again and
copy from the joined files. Holds no game program or update data, like english.dat."""
import os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "ps3")]; import smallpatch as sp, update_disc as ud
K = os.path.join(ud.U, "kit11"); F = os.path.join(K, "player", "files"); ISO = 16317612032; W = 8 << 20
OUT = os.path.join(K, "manual", "Macross.30.English.v1.1.manual.xdelta")

def plan():
    elf = ud.rd(os.path.join(ud.U, "eboot102", "EBOOT.elf")); eb = ud.program(); H = 0x980; pk = [ud.rd(os.path.join(ud.PK, n)) for n in ("data_patch.dat", "pack_patch.idx", "sound_patch.dat")]
    at = [ISO]; [at.append(at[-1] + len(b)) for b in [elf] + pk]
    out = []   # (image position, new bytes, [(pos, len, source or None)])
    x, y = np.frombuffer(eb[H:], np.uint8), np.frombuffer(elf, np.uint8); d = np.flatnonzero(x != y); ops = [(0, H, None)]; p = 0
    for r in np.split(d, np.flatnonzero(np.diff(d) > 8) + 1):
        s, e = int(r[0]), int(r[-1]) + 1
        if s > p: ops.append((H + p, s - p, at[0] + p))
        ops.append((H + s, e - s, None)); p = e
    ops.append((H + p, len(elf) - p, at[0] + p)); files = [(7924928, eb, ops)] + [(l, b, [(0, len(b), at[i + 1])]) for i, (l, b) in enumerate(zip((7930848, 7965216, 7965232), pk))]
    for l, b, o in files:
        z = -len(b) % 2048; out.append((l * 2048, b + bytes(z), o + ([(len(b), z, None)] if z else [])))
    return out, at

def cut(data, ops, base):
    """windows of at most 8 MB"""
    r = []; a = 0; cur = []; ops = list(ops)
    while ops:
        p, n, s = ops.pop(0); k = min(n, a + W - p); cur.append((p - a, k, s))
        if k < n: ops.insert(0, (p + k, n - k, None if s is None else s + k))
        if p + k == a + W or not ops: r.append(sp.window(data[a:p + k], cur, 0)); cur = []; a = p + k
    return r

def main():
    new, at = plan(); p = open(os.path.join(F, "english.dat"), "rb").read(); lo, hi = new[0][0], new[-1][0] + len(new[-1][1]); out = [p[:5]]; q = 5; pos = 0; mini = []; done = False
    while q < len(p):
        st = q; h = p[q]; q += 1
        if h & 1: _, q = sp.rint(p, q); _, q = sp.rint(p, q)
        n, q = sp.rint(p, q); e = q + n; tl, _ = sp.rint(p, q); q = e
        if pos + tl <= lo or pos >= hi: w = p[st:e]; out.append(w); mini.append((pos, w)) if pos < 9728 * 2048 else None
        elif not done:                       # all windows under the new files at once: [first start, last end)
            done = True; first = pos
        if pos < hi <= pos + tl: last = pos + tl; at_out = len(out)
        pos += tl
    f = open(os.path.join(ud.ROOT, "Macross 30 - Ginga o Tsunagu Utagoe (Japan).iso"), "rb"); ws = []; c = first
    def orig(a, b):
        while a < b: k = min(b - a, W); f.seek(a); ws.append((a, sp.window(f.read(k), [(0, k, a)], 0))); a += k
    for a, b, o in new:
        orig(c, a); z = a
        for w in cut(b, o, a): ws.append((z, w)); z += min(W, len(b) - (z - a))
        c = a + len(b)
    orig(c, last); out[at_out:at_out] = [w for _, w in ws]; open(OUT, "wb").write(b"".join(out))
    open("/tmp/mini.xd", "wb").write(p[:5] + b"".join(w for _, w in ws)); print("image", pos, "remade", first, last, len(ws), "windows; joined size", at[-1], "patch", os.path.getsize(OUT))
    tot = sum(ts for _, ts, *_ in sp.windows(OUT)); inl = sum(len(x[4]) for x in sp.windows(OUT)); print("covers", tot, "new bytes", inl); assert tot == ISO
    print("RANGE", first, last)

if __name__ == "__main__": main()
