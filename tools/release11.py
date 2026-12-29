"""v1.1 player kit: work/update/kit11/player/files/english.dat + program.dat (build.ps1, the .bat and READ ME are kept by hand).
usage: python -X utf8 tools/release11.py V1.0.xdelta     (the released v1.0 patch, 43,084,880 bytes)
english.dat = VCDIFF from the original decrypted image to v1.1 without the program and 1.01's files: the v1.0 patch with its
front part (sectors 0-9727) made again. There the original program stays as it is, so none of the game's program is in it.
program.dat = "M30E", header length, count, our SELF header, then (offset, length, bytes) against the player's own decrypted
1.02 program. Inputs from work/update/kit11/stage (o0, t0, program.dat)."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import smallpatch as sp
K = os.path.join(os.path.dirname(HERE), "work", "update", "kit11"); S = os.path.join(K, "stage"); F = os.path.join(K, "player", "files")
o = np.fromfile(os.path.join(S, "o0.bin"), np.uint8); t = np.fromfile(os.path.join(S, "t0.bin"), np.uint8); p = open(sys.argv[1], "rb").read(); N = len(t)
q, pos, keep = 5, 0, []
while q < len(p):
    st = q; h = p[q]; q += 1; assert not h & 2
    if h & 1: _, q = sp.rint(p, q); _, q = sp.rint(p, q)
    n, q = sp.rint(p, q); e = q + n; tl, _ = sp.rint(p, q)
    if pos < N: assert pos + tl <= N
    else: keep.append(p[st:e])
    pos += tl; q = e
out = [p[:5]]; W = 8 << 20
for a in range(0, N, W):
    b = min(N, a + W); d = np.flatnonzero(o[a:b] != t[a:b]); ops = []; x = 0
    for r in np.split(d, np.flatnonzero(np.diff(d) > 8) + 1) if len(d) else []:
        s, e = int(r[0]), int(r[-1]) + 1
        if s > x: ops.append((x, s - x, a + x))
        ops.append((s, e - s, None)); x = e
    if x < b - a: ops.append((x, b - a - x, a + x))
    out.append(sp.window(t[a:b].tobytes(), ops, a))
open(os.path.join(F, "english.dat"), "wb").write(b"".join(out + keep))
open(os.path.join(F, "program.dat"), "wb").write(open(os.path.join(S, "program.dat"), "rb").read()); print("total", pos, [(f, os.path.getsize(os.path.join(F, f))) for f in os.listdir(F)])
