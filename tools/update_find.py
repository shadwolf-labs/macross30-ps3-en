"""Find where our program patch goes in another build of the game program (official update 1.01 / 1.02).
Every address used by caption_patch.py / livesub_asm.py is looked up by the shape of the code around it (branch
targets and 16-bit immediates ignored), so code that only moved is found again. Reads only; prints a table and
writes work/update/addresses.json. A MISSING / AMBIGUOUS line needs a look by hand: never guess an address.
usage: python -X utf8 tools/update_find.py NEW.elf [OLD.elf]"""
import json, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import caption_patch as cp, livesub_asm as ls

FUNCS = {"PLAYER": cp.PLAYER, "PLAYER_T": cp.PLAYER_T, "GOP_OPEN": cp.GOP_OPEN, "GOP_GET": cp.GOP_GET,
         "CAPTION": cp.CAPTION, "NEXT": ls.NEXT}
CALLS = {**{f"SITE_{a:x}": a for a in cp.SITES + cp.SITES_T}, "MOVIE_SITE": ls.SITE}
STRINGS = {"S_DATAGOP": cp.S_DATAGOP, "S_STRTEXT": cp.S_STRTEXT}

class Elf:
    def __init__(self, d):
        self.d = d; ph = struct.unpack(">Q", d[0x20:0x28])[0]; n = struct.unpack(">H", d[0x38:0x3a])[0]
        self.seg = [s for s in (struct.unpack(">IIQQQQQQ", d[ph + 56 * i:ph + 56 * i + 56]) for i in range(n)) if s[0] == 1 and s[5]]
        t, fl, off, va, pa, fs, ms, al = self.seg[0]; self.off, self.va, self.fs = off, va, fs
        w = struct.unpack(f">{fs // 4}I", d[off:off + fs // 4 * 4]); self.w = w
        self.m = b"".join(struct.pack(">I", mask(x)) for x in w)
    def idx(self, va): return (va - self.va) // 4
    def target(self, va):
        x = self.w[self.idx(va)]; assert x >> 26 == 18, hex(va); o = x & 0x3fffffc
        return va + (o - 0x4000000 if o & 0x2000000 else o)
    def fo(self, va):
        for s in self.seg:
            if s[3] <= va < s[3] + s[5]: return va - s[3] + s[2]
    def vas(self, blob):
        return [s[3] + m.start() for s in self.seg for m in re.finditer(re.escape(blob), self.d[s[2]:s[2] + s[5]])]

def mask(x):
    op = x >> 26
    if op == 18: return x & 0xfc000003
    if op == 16: return x & 0xffff0003
    if op in (7, 8, 10, 11, 12, 13, 14, 15, 24, 25, 28, 29) or 32 <= op <= 55: return x & 0xffff0000
    if op in (58, 62): return x & 0xffff0003
    return x

def hits(hay, pat):
    out, i = [], hay.find(pat)
    while i >= 0:
        if i % 4 == 0: out.append(i // 4)
        i = hay.find(pat, i + 1)
    return out

def locate(a, b, va, back):
    """Places in b that look like va in a; the window grows until one is left (or none)."""
    i = a.idx(va); last = []
    for n in (6, 8, 12, 16, 24, 32, 48, 64):
        k = min(n, i) if back else 0
        h = [x + k for x in hits(b.m, a.m[4 * (i - k):4 * (i + n)])]
        if len(h) == 1: return [b.va + 4 * h[0]], n
        if not h: return [b.va + 4 * x for x in last], n
        last = h
    return [b.va + 4 * x for x in last], n

def main():
    new = Elf(open(sys.argv[1], "rb").read())
    old = Elf(open(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "work", "eboot", "EBOOT.elf"), "rb").read())
    res, bad = {}, []
    def put(name, was, found, note=""):
        state = "ok" if len(found) == 1 else "MISSING" if not found else f"AMBIGUOUS x{len(found)}"
        if len(found) == 1: res[name] = found[0]
        else: bad.append(name)
        print(f"{name:14} {was:#9x} -> {', '.join(map(hex, found[:4])) or '-':12} {state} {note}")
    for k, va in {**FUNCS, **CALLS}.items():
        f, n = locate(old, new, va, k in CALLS); put(k, va, f, f"(window {n})")
    # proof: a found call site must call what the old one called
    for k, va in CALLS.items():
        if k not in res: continue
        t = old.target(va); name = next((n for n, v in FUNCS.items() if v == t), None)
        if name is None: print(f"  {k}: old target {t:#x} is not a known function"); bad.append(k); continue
        # an unresolved function is settled by the calls to it
        if name not in res: res[name] = new.target(res[k]); print(f"  {name} taken from {k}: {res[name]:#x}")
        if new.target(res[k]) != res[name]: print(f"  {k}: calls {new.target(res[k]):#x}, expected {name}"); bad.append(k)
    for k, va in STRINGS.items():
        o = old.fo(va); s = old.d[o:old.d.index(b"\0", o)]; v = [x + 1 for x in new.vas(b"\0" + s + b"\0")]; put(k, va, v[:1], f"{s} x{len(v)}")
    # TOC of the caption code: function descriptor (code address, TOC) of CAPTION
    def toc(e, f): return sorted({struct.unpack(">I", e.d[e.fo(v) + 4:e.fo(v) + 8])[0] for v in e.vas(struct.pack(">I", f)) if e.fo(v) % 4 == 0})
    print("old descriptors of CAPTION give TOC:", [hex(x) for x in toc(old, cp.CAPTION)])
    if "CAPTION" in res: put("TOC2", cp.TOC2, [x for x in toc(new, res["CAPTION"]) if x])
    end = new.va + new.fs; nxt = min(s[3] for s in new.seg[1:]); print(f"room after the code: {end:#x}..{nxt:#x} = {nxt - end} bytes")
    res["CODE_END"], res["ROOM"] = end, nxt - end
    bad = sorted(set(b for b in bad if b not in FUNCS or b not in res)); print("needs a look:", bad or "nothing")
    out = os.path.join(ROOT, "work", "update", "addresses.json")
    if len(sys.argv) < 3: json.dump({k: hex(v) for k, v in res.items()}, open(out, "w"), indent=1)

if __name__ == "__main__":
    main()
