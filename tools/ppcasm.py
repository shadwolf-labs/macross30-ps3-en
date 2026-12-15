"""Tiny PowerPC (64-bit, big-endian) encoder for the few instructions of our program patches.
asm(lines, va) -> bytes; lines like "mflr r0", "stdu r1,-0x80(r1)", "bl 0x308e2c", "lis r2,0xad". """
import re, struct

def _r(x): return int(x.strip().lstrip("r"))
def _i(x): return int(x.strip(), 0)
def _mem(x):
    m = re.fullmatch(r"\s*(-?\w+)\((r\d+)\)\s*", x); return _i(m.group(1)), _r(m.group(2))

def one(op, args, va):
    a = [x for x in args.split(",")] if args else []
    D = lambda o, rt, ra, d: (o << 26) | (rt << 21) | (ra << 16) | (d & 0xffff)
    if op == "nop": return 0x60000000
    if op == "blr": return 0x4e800020
    if op == "mflr": return (31 << 26) | (_r(a[0]) << 21) | (8 << 16) | (339 << 1)
    if op == "mtlr": return (31 << 26) | (_r(a[0]) << 21) | (8 << 16) | (467 << 1)
    if op == "mr": rs = _r(a[1]); return (31 << 26) | (rs << 21) | (_r(a[0]) << 16) | (rs << 11) | (444 << 1)
    if op in ("b", "bl"):
        off = _i(a[0]) - va; assert -0x2000000 <= off < 0x2000000 and off % 4 == 0
        return (18 << 26) | (off & 0x3fffffc) | (op == "bl")
    if op == "add": return (31 << 26) | (_r(a[0]) << 21) | (_r(a[1]) << 16) | (_r(a[2]) << 11) | (266 << 1)
    if op == "clrlwi": return (21 << 26) | (_r(a[1]) << 21) | (_r(a[0]) << 16) | (_i(a[2]) << 6) | (31 << 1)
    if op == "lbz": d, ra = _mem(a[1]); return D(34, _r(a[0]), ra, d)
    if op == "stb": d, ra = _mem(a[1]); return D(38, _r(a[0]), ra, d)
    if op == "li": return D(14, _r(a[0]), 0, _i(a[1]))
    if op == "addi": assert _r(a[1]) != 0, "addi rX,r0 means li"; return D(14, _r(a[0]), _r(a[1]), _i(a[2]))
    if op == "lis": return D(15, _r(a[0]), 0, _i(a[1]))
    if op == "ori": return D(24, _r(a[1]), _r(a[0]), _i(a[2]))   # ori ra,rs,ui
    if op == "cmpw": return (31 << 26) | (7 << 23) | (_r(a[0]) << 16) | (_r(a[1]) << 11)   # cr7
    if op == "cmpwi": return D(11, 7 << 2, _r(a[1]), _i(a[2])) if a[0].strip() == "cr7" else D(11, 0, _r(a[0]), _i(a[1]))
    if op == "lwz": d, ra = _mem(a[1]); return D(32, _r(a[0]), ra, d)
    if op == "stw": d, ra = _mem(a[1]); return D(36, _r(a[0]), ra, d)
    if op in ("std", "ld", "stdu"):
        d, ra = _mem(a[1]); assert d % 4 == 0
        return D(62 if op != "ld" else 58, _r(a[0]), ra, d) | (1 if op == "stdu" else 0)
    if op in ("beq", "bne"):   # cr7 only: "beq cr7,TARGET"
        off = _i(a[1]) - va; assert -0x8000 <= off < 0x8000
        bo, bi = (12 if op == "beq" else 4), 7 * 4 + 2
        return (16 << 26) | (bo << 21) | (bi << 16) | (off & 0xfffc)
    X = lambda rt, ra, rb, xo, rc=0: (31 << 26) | (rt << 21) | (ra << 16) | (rb << 11) | (xo << 1) | rc
    if op == "mtctr": return X(_r(a[0]), 9, 0, 467)
    if op == "bdnz":
        off = _i(a[0]) - va; assert -0x8000 <= off < 0x8000; return (16 << 26) | (16 << 21) | (off & 0xfffc)
    if op == "mullw": return X(_r(a[0]), _r(a[1]), _r(a[2]), 235)
    if op == "divw": return X(_r(a[0]), _r(a[1]), _r(a[2]), 491)
    if op == "srawi": return X(_r(a[1]), _r(a[0]), _i(a[2]), 824)
    if op == "mulli": return D(7, _r(a[0]), _r(a[1]), _i(a[2]))
    if op == "addis": return D(15, _r(a[0]), _r(a[1]), _i(a[2]))
    if op == "divwu": return X(_r(a[0]), _r(a[1]), _r(a[2]), 459)
    if op == "subf": return X(_r(a[0]), _r(a[1]), _r(a[2]), 40)          # rt = rb - ra
    if op == "and": return X(_r(a[1]), _r(a[0]), _r(a[2]), 28)          # ra = rs & rb
    if op == "or": return X(_r(a[1]), _r(a[0]), _r(a[2]), 444)
    if op == "slw": return X(_r(a[1]), _r(a[0]), _r(a[2]), 24)
    if op == "srw": return X(_r(a[1]), _r(a[0]), _r(a[2]), 536)
    if op == "lwzx": return X(_r(a[0]), _r(a[1]), _r(a[2]), 23)
    if op == "stwx": return X(_r(a[0]), _r(a[1]), _r(a[2]), 151)
    if op == "lbzx": return X(_r(a[0]), _r(a[1]), _r(a[2]), 87)
    if op == "stbx": return X(_r(a[0]), _r(a[1]), _r(a[2]), 215)
    if op == "lhz": d, ra = _mem(a[1]); return D(40, _r(a[0]), ra, d)
    if op == "sth": d, ra = _mem(a[1]); return D(44, _r(a[0]), ra, d)
    if op == "andi.": return D(28, _r(a[1]), _r(a[0]), _i(a[2]))      # andi. ra,rs,ui
    if op == "rlwinm":   # rlwinm ra,rs,sh,mb,me
        return (21 << 26) | (_r(a[1]) << 21) | (_r(a[0]) << 16) | (_i(a[2]) << 11) | (_i(a[3]) << 6) | (_i(a[4]) << 1)
    if op == "slwi": n = _i(a[2]); return one("rlwinm", f"{a[0]},{a[1]},{n},0,{31 - n}", va)
    if op == "srwi": n = _i(a[2]); return one("rlwinm", f"{a[0]},{a[1]},{(32 - n) % 32},{n},31", va)
    if op == "cmplw": return (31 << 26) | (7 << 23) | (_r(a[0]) << 16) | (_r(a[1]) << 11) | (32 << 1)   # cr7
    if op == "cmplwi": return D(10, 7 << 2, _r(a[0]), _i(a[1]))   # cr7
    if op in ("blt", "bgt", "ble", "bge"):   # cr7 only: "blt cr7,TARGET"
        off = _i(a[1]) - va; assert -0x8000 <= off < 0x8000
        bo, bit = {"blt": (12, 0), "bgt": (12, 1), "ble": (4, 1), "bge": (4, 0)}[op]
        return (16 << 26) | (bo << 21) | ((28 + bit) << 16) | (off & 0xfffc)
    if op == "bctrl": return 0x4e800421
    if op == ".long": return _i(a[0]) & 0xffffffff
    raise ValueError(op)

def asm(lines, va):
    labels, out, pc = {}, [], va
    for l in lines:   # labels "name:" first pass
        l = l.split("#")[0].strip()
        if l.endswith(":"): labels[l[:-1]] = pc
        elif l: pc += 4
    pc = va
    for l in lines:
        l = l.split("#")[0].strip()
        if not l or l.endswith(":"): continue
        for k, v in labels.items(): l = re.sub(rf"\b{k}\b", hex(v), l)
        op, _, args = l.partition(" ")
        out.append(struct.pack(">I", one(op, args, pc))); pc += 4
    return b"".join(out)
