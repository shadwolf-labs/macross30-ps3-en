"""Test disc v1.1: the English v1.0 image with the official update 1.02 built in (DECISIONS 29). Image size unchanged.
usage: python -X utf8 tools/update_disc.py layout IMAGE.iso   (IMAGE = a full copy of the v1.0 image; edited in place)
       python -X utf8 tools/update_disc.py check IMAGE.iso       (reprogram IMAGE.iso = write only the program again)
- program: work/update/out/EBOOT_English_1.02_unsigned.elf as a fake-signed DISC program (header of the disc's own);
- the three pack files of update 1.01 in DATA/PACK (the 1.02 program looks on the disc first);
- they take the end of PS3UPDAT.PUP (66 MB of it is empty padding; the last ~20 MB of that 2012 firmware file is
  overwritten and its listed size shortened; consoles that can run this never use it);
- all three directories (ISO9660, Joliet, UDF 2.50 metadata) and PARAM.SFO APP_VER 01.02."""
import hashlib, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(HERE, "ps3")]
import fself, sfo
U = os.path.join(ROOT, "work", "update"); PK = os.path.join(U, "v1.01", "USRDIR", "data", "pack")
PUP, PUP_END, PART, META, FREE = 7836480, 7967552, 352, 384, (246, 247, 248)
rd = lambda p: open(p, "rb").read()

PERMIT, PERMIT_STUB = 0xa7bac, 0x8e5a8c      # the one call of cellGameContentPermit after cellGamePatchCheck
def disc_elf():
    """The 1.02 program asks the console for the folder of its installed update and looks there for loose files. Run
    from the disc there is no update: the folder stays blank, "/data/effect/ef216_00.mdl" gives an error the game does
    not expect (not mounted) and it waits forever at NOW LOADING (test v1.1a). The call is replaced by a routine that
    answers with the disc's own folder, so a missing file gives the ordinary "not found"."""
    import ppcasm
    d = bytearray(rd(os.path.join(U, "out", "EBOOT_English_1.02_unsigned.elf"))); ph = struct.unpack(">Q", d[0x20:0x28])[0]
    fs = struct.unpack(">Q", d[ph + 32:ph + 40])[0]; va = (0x10000 + fs + 15) & ~15; o = PERMIT - 0x10000
    assert bytes(d[o:o + 4]) == ppcasm.asm([f"bl {hex(PERMIT_STUB)}"], PERMIT)
    lines = lambda s: [f"lis r9,{hex(s >> 16)}", f"ori r9,r9,{hex(s & 0xffff)}", "loop:", "lbz r0,0(r9)", "stb r0,0(r4)", "addi r9,r9,1",
                       "addi r4,r4,1", "cmpwi cr7,r0,0", "bne cr7,loop", "li r3,0", "blr"]
    n = sum(not x.endswith(":") for x in lines(0)); code = ppcasm.asm(lines(va + 4 * n), va) + b"/dev_bdvd/PS3_GAME/USRDIR\0"
    q = va - 0x10000; assert q + len(code) <= 0xa70000 and not any(d[q:q + len(code)]); d[q:q + len(code)] = code
    d[o:o + 4] = ppcasm.asm([f"bl {hex(va)}"], PERMIT); end = q + len(code); struct.pack_into(">QQ", d, ph + 32, end, end)
    sh = struct.unpack(">Q", d[0x28:0x30])[0] + 27 * 64; so = struct.unpack(">Q", d[sh + 24:sh + 32])[0]; struct.pack_into(">Q", d, sh + 32, end - so)
    return bytes(d)

def program():
    """The English 1.02 ELF as a disc-type fake-signed SELF, like v1.0's."""
    old = rd(os.path.join(ROOT, "work", "eboot", "EBOOT.BIN")); elf = disc_elf()
    off = rd(os.path.join(U, "eboot102", "EBOOT.BIN")); H = 0x980
    h = bytearray(old[:H]); struct.pack_into(">Q", h, 0x18, len(elf))
    h[0x90:0xd0] = elf[:0x40]; h[0xd0:0x290] = elf[0x40:0x200]
    assert struct.unpack(">Q", elf[0x20:0x28])[0] == 0x40 and struct.unpack(">H", elf[0x38:0x3a])[0] == 8
    struct.pack_into(">Q", h, 0x48 - 8, struct.unpack(">Q", elf[0x28:0x30])[0] + H)
    for i in range(8):                       # section info: same as the 1.02 file's, for the shorter header
        a = list(struct.unpack(">QQIIII", off[0x290 + 32 * i:0x2b0 + 32 * i])); a[0] += H - 0xa80
        struct.pack_into(">QQIIII", h, 0x290 + 32 * i, *a)
    sv = struct.unpack(">QQ", off[0x3b0:0x3c0]); struct.pack_into(">QQ", h, 0x3b0, sv[0] - (0xa80 - H) if sv[0] > H else sv[0], sv[1])
    return fself.make(bytes(h) + bytes(16), elf)

def crc(b):
    c = 0
    for x in b:
        c ^= x << 8
        for _ in range(8): c = ((c << 1) ^ 0x1021 if c & 0x8000 else c << 1) & 0xffff
    return c
def tag(b, loc=None):
    b = bytearray(b); n = struct.unpack("<H", b[10:12])[0]
    if loc is not None: struct.pack_into("<I", b, 12, loc)
    struct.pack_into("<H", b, 8, crc(b[16:16 + n])); b[4] = 0; b[4] = sum(b[:16]) & 255; return b

class Img:
    def __init__(self, p, m): self.f = open(p, m)
    def r(self, l, n=2048): self.f.seek(l * 2048); return bytearray(self.f.read(n))
    def w(self, l, b): self.f.seek(l * 2048); self.f.write(b)

def iso_dirs(im, vd):
    """{upper path: (dir lba, offset, record)} of one ISO9660/Joliet tree."""
    j = im.r(vd)[0] == 2; root = im.r(vd)[156:190]; out = {}
    def walk(l, s, path):
        d = im.r(l, s); o = 0
        while o < s:
            n = d[o]
            if not n: o = (o // 2048 + 1) * 2048; continue
            r = d[o:o + n]; nm = bytes(r[33:33 + r[32]])
            if nm not in (b"\0", b"\1"):
                t = (nm.decode("utf-16-be") if j else nm.decode("latin1")).split(";")[0].upper(); a, z = struct.unpack("<I", r[2:6])[0], struct.unpack("<I", r[10:14])[0]
                out.setdefault(path + t, []).append((l, o, r))
                if r[25] & 2: walk(a, z, path + t + "/")
            o += n
    walk(struct.unpack("<I", root[2:6])[0], struct.unpack("<I", root[10:14])[0], ""); return out, j
def setrec(r, lba, size):
    struct.pack_into("<I", r, 2, lba); struct.pack_into(">I", r, 6, lba); struct.pack_into("<I", r, 10, size); struct.pack_into(">I", r, 14, size); return r

def udf_fids(im):
    d = im.r(META + 92); fe = im.r(META + 91); n = struct.unpack("<Q", fe[56:64])[0]; o = 0; out = []
    while o < n: L = (38 + struct.unpack("<H", d[o + 36:o + 38])[0] + d[o + 19] + 3) & ~3; out.append(d[o:o + L]); o += L
    return out
def fname(x): return bytes(x[39:38 + x[19]]).decode("latin1")
def fe_set(im, blk, lba, size, like=None, uid=None):
    b = im.r(META + (like if like is not None else blk)); le = struct.unpack("<I", b[168:172])[0]
    assert struct.unpack("<I", b[172:176])[0] == 16
    struct.pack_into("<QQ", b, 56, size, (size + 2047) // 2048); struct.pack_into("<IIH", b, 176 + le, size, lba - PART, 0)
    if uid: struct.pack_into("<Q", b, 160, uid)
    im.w(META + blk, tag(b, blk))

def layout(path):
    im = Img(path, "r+b"); eb = program()
    new = [("DATA_PATCH.DAT", rd(os.path.join(PK, "data_patch.dat"))), ("PACK_PATCH.IDX", rd(os.path.join(PK, "pack_patch.idx"))),
           ("SOUND_PATCH.DAT", rd(os.path.join(PK, "sound_patch.dat")))]
    sect = lambda b: (len(b) + 2047) // 2048
    al = lambda b: (sect(b) + 15) & ~15
    pos = (PUP_END - al(eb) - sum(al(b) for _, b in new)) & ~31; pup = (pos - PUP) * 2048; at = {}
    for n, b in [("EBOOT.BIN", eb)] + new: im.w(pos, b + bytes(sect(b) * 2048 - len(b))); at[n] = (pos, len(b)); pos += al(b)
    assert pos <= PUP_END
    for vd in (16, 17):                      # ISO9660, Joliet
        t, j = iso_dirs(im, vd)
        for p, (lba, size) in (("PS3_GAME/USRDIR/EBOOT.BIN", at["EBOOT.BIN"]), ("PS3_UPDATE/PS3UPDAT.PUP", (PUP, pup))):
            (dl, o, r), = t[p]; d = im.r(dl + o // 2048); d[o % 2048:o % 2048 + len(r)] = setrec(r, lba, size); im.w(dl + o // 2048, d)
        rec = [(k.split("/")[-1], x[2]) for k, v in t.items() if k.startswith("PS3_GAME/USRDIR/DATA/PACK/") for x in v]
        assert not any("PATCH" in k for k, _ in rec), "already done"
        dl = t["PS3_GAME/USRDIR/DATA/PACK/DATA.DAT"][0][0]; old = im.r(dl); tpl = next(r for k, r in rec if k == "PACK.IDX")
        for n, _ in new:
            s = (n.lower() if j else n) + ";1"; nb = s.encode("utf-16-be" if j else "ascii"); L = 33 + len(nb) + (len(nb) + 1) % 2
            L += len(tpl) - 33 - tpl[32] - (tpl[32] + 1) % 2; r = bytearray(L); r[:33] = tpl[:33]; r[0] = L; r[32] = len(nb); r[33:33 + len(nb)] = nb
            rec.append((n, setrec(r, *at[n])))
        rec.sort(key=lambda kr: tuple(x.ljust(16) for x in kr[0].split(".")))   # stable: parts of one file stay in order
        d = old[:80] + b"".join(r for _, r in rec); assert len(d) <= 2048; im.w(dl, d + bytes(2048 - len(d)))
    fe_set(im, 21, *at["EBOOT.BIN"]); fe_set(im, 245, PUP, pup)        # UDF
    lv = im.r(96); assert lv[0] == 9; uid = max(struct.unpack("<Q", lv[40:48])[0], 0x200)
    fids = udf_fids(im); tpl = next(x for x in fids if x[19] and fname(x) == "pack.idx")
    for (n, _), blk in zip(new, FREE):
        assert not any(im.r(META + blk)); fe_set(im, blk, *at[n], like=100, uid=uid)
        nb = b"\x08" + n.lower().encode(); x = bytearray((38 + len(nb) + 3) & ~3); x[:38] = tpl[:38]; x[19] = len(nb); x[38:38 + len(nb)] = nb
        struct.pack_into("<I", x, 24, blk); struct.pack_into("<I", x, 32, uid); struct.pack_into("<H", x, 10, len(x) - 16); fids.append(tag(x)); uid += 1
    struct.pack_into("<Q", lv, 40, uid); im.w(96, tag(lv))
    fids = fids[:1] + sorted(fids[1:], key=lambda x: tuple(p.ljust(16) for p in fname(x).split("."))); d = b"".join(fids); assert len(d) <= 2048
    im.w(META + 92, d + bytes(2048 - len(d))); fe = im.r(META + 91); le = struct.unpack("<I", fe[168:172])[0]
    struct.pack_into("<Q", fe, 56, len(d)); struct.pack_into("<I", fe, 176 + le, len(d)); im.w(META + 91, tag(fe))
    t, _ = iso_dirs(im, 16); (_, _, r), = t["PS3_GAME/PARAM.SFO"]; l, z = struct.unpack("<I", r[2:6])[0], struct.unpack("<I", r[10:14])[0]
    s = bytes(im.r(l, z)); im.w(l, sfo.set_text(s, "APP_VER", "01.02")); im.f.close()
    print("placed", at, "PUP now", pup)

def check(path):
    im = Img(path, "rb"); want = {"PS3_GAME/USRDIR/EBOOT.BIN": program()}
    for n in ("data_patch.dat", "pack_patch.idx", "sound_patch.dat"): want["PS3_GAME/USRDIR/DATA/PACK/" + n.upper()] = rd(os.path.join(PK, n))
    maps = []
    for vd in (16, 17):
        t, _ = iso_dirs(im, vd); maps.append({k: [(struct.unpack("<I", r[2:6])[0], struct.unpack("<I", r[10:14])[0]) for _, _, r in v] for k, v in t.items() if not v[0][2][25] & 2})
    m = {}
    def tagok(b): n = struct.unpack("<H", b[10:12])[0]; assert struct.unpack("<H", b[8:10])[0] == crc(b[16:16 + n]) and b[4] == (sum(b[:16]) - b[4]) & 255
    def walk(blk, p):
        fe = im.r(META + blk); tagok(fe); assert struct.unpack("<I", fe[12:16])[0] == blk; le, la = struct.unpack("<II", fe[168:176]); n = struct.unpack("<Q", fe[56:64])[0]
        fl = fe[34] & 7; ad = [struct.unpack("<IIH", fe[176 + le + i:186 + le + i]) for i in range(0, la, 16)] if fl == 1 else [struct.unpack("<II", fe[176 + le + i:184 + le + i]) for i in range(0, la, 8)]
        if fe[27] != 4: m[p[:-1]] = [((a[1] + PART) if a[0] else 0, a[0]) for a in ad]; assert sum(a[0] for a in ad) == n; return
        d = b"".join(bytes(im.r(META + a[1], a[0])) for a in ad); o = 0
        while o < n:
            L = d[o + 19]; iu = struct.unpack("<H", d[o + 36:o + 38])[0]; z = (38 + iu + L + 3) & ~3; tagok(d[o:o + z])
            if L: walk(struct.unpack("<I", d[o + 24:o + 28])[0], p + d[o + 39 + iu:o + 38 + iu + L].decode("latin1").upper() + "/")
            o += z
    walk(struct.unpack("<I", im.r(META)[404:408])[0], ""); maps.append(m)
    assert maps[0] == maps[1], "ISO / Joliet differ"
    a = {k: v for k, v in maps[0].items() if sum(s for _, s in v)}; b = {k: v for k, v in m.items() if sum(s for _, s in v)}
    assert a == b, ("UDF differs", [(k, a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)][:6])
    for k, w in want.items(): assert b"".join(bytes(im.r(l, z)) for l, z in a[k]) == w, k
    e = sorted((l, l + (z + 2047) // 2048, k) for k, v in a.items() for l, z in v); assert all(x[1] <= y[0] for x, y in zip(e, e[1:])), "overlap"
    print(len(a), "files; the three directories agree, nothing overlaps, the new files read back correctly")

def reprogram(path):
    """Write the program again into an image already laid out (same size)."""
    im = Img(path, "r+b"); (_, _, r), = iso_dirs(im, 16)[0]["PS3_GAME/USRDIR/EBOOT.BIN"]; b = program()
    assert struct.unpack("<I", r[10:14])[0] == len(b); im.w(struct.unpack("<I", r[2:6])[0], b); im.f.close(); print("program rewritten")

if __name__ == "__main__": {"reprogram": reprogram, "layout": layout, "check": check}[sys.argv[1]](sys.argv[2])
