"""English version of the official 1.02 program (dev_hdd0/game/BLJS10184/USRDIR/EBOOT.BIN).
usage: python -X utf8 tools/update_build.py   -> work/update/out/EBOOT.BIN
Needs work/update/eboot102/EBOOT.BIN (official) + EBOOT.elf (decrypted with `rpcs3 --decrypt`), and the disc's
work/eboot/EBOOT.elf. Same changes as tools/build.py patch_eboot (LIVESUB=1), found again by content:
- text: every Japanese string of the disc program, wherever it is now; plus script/en/eboot_102.json;
- the column names of the placement table stay Japanese (DECISIONS 18), found as one identical block;
- caption_patch / livesub_asm with the 1.02 addresses (tools/update_find.py); code goes after segment 1."""
import glob, json, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "ps3"))
import caption_patch as cp, livesub_asm as ls, update_find as uf, ebootx, fself
W = os.path.join(ROOT, "work", "update")
KEEP = (0x8e9528, 0x8e9770)          # in the disc program (build.py EBOOT_KEEP_JA)
TITLE = ("マクロス30～銀河を繋ぐ歌声～", "Macross 30: Voices across the Galaxy", 0xa64754, 0xa74754)   # (ja, en, disc, 1.02)
# race sign-up voice: same call, other code order in 1.02, so set by hand (checked: third caller of PLAYER_T,
# after the "%s.at3" formatting, r3 = path)
RACE = (0x514b9c, 0x51b6b0)

def addresses(old, new):
    f = {k: uf.locate(old, new, v, False)[0] for k, v in uf.FUNCS.items()}
    s = {v: uf.locate(old, new, v, True)[0] for v in uf.CALLS.values()}; s[RACE[0]] = [RACE[1]]
    assert all(len(v) == 1 for v in s.values()), s
    s = {k: v[0] for k, v in s.items()}; back = {v: k for k, v in uf.FUNCS.items()}; res = {}
    for a, b in s.items():
        name = back[old.target(a)]; t = new.target(b); assert res.setdefault(name, t) == t, name
    for k, v in f.items():
        if k in res: assert len(v) != 1 or v[0] == res[k], k
        else: assert len(v) == 1, k; res[k] = v[0]
    return res, s

def main():
    raw = open(os.path.join(W, "eboot102", "EBOOT.elf"), "rb").read(); d = bytearray(raw)
    new = uf.Elf(raw); old = uf.Elf(open(os.path.join(ROOT, "work", "eboot", "EBOOT.elf"), "rb").read())
    # ---- text
    en = {}
    for f in glob.glob(os.path.join(ROOT, "script", "en", "jobs", "eboot_*.json")): en.update(json.load(open(f, encoding="utf-8")))
    tr = {e["ja"].replace("\\n", "\n"): en[e["key"]].replace("\\n", "\n")
          for e in json.load(open(os.path.join(ROOT, "work", "script_ja", "eboot.json"), encoding="utf-8")) if e["key"] in en}
    extra = {k: v for k, v in json.load(open(os.path.join(ROOT, "script", "en", "eboot_102.json"), encoding="utf-8")).items() if k != "_note"}
    tr.update(extra)
    blk = old.d[KEEP[0]:KEEP[1]]; k0 = raw.find(blk); assert k0 > 0 and raw.find(blk, k0 + 1) < 0
    found = ebootx.strings(raw); n = 0; left = []
    for ja, offs in found.items():
        if ja not in tr: left.append(ja); continue
        a, b = ja.encode(), tr[ja].encode(); assert len(b) <= len(a), ja
        for o in offs:
            if k0 <= o < k0 + len(blk): continue
            assert d[o:o + len(a)] == a; d[o:o + len(a)] = b + bytes(len(a) - len(b)); n += 1
    assert not [k for k in extra if k not in found]
    a, b = TITLE[0].encode(), TITLE[1].encode(); assert old.d[TITLE[2]:TITLE[2] + len(a)] == a == raw[TITLE[3]:TITLE[3] + len(a)]
    d[TITLE[3]:TITLE[3] + len(a)] = b + bytes(len(a) - len(b))
    print(n + 1, "strings; left Japanese:", left)
    # ---- code
    fn, site = addresses(old, new)
    strva = lambda va: new.vas(b"\0" + old.d[old.fo(va):old.d.index(b"\0", old.fo(va)) + 1])[0] + 1
    toc = {struct.unpack(">I", raw[new.fo(v) + 4:new.fo(v) + 8])[0] for v in new.vas(struct.pack(">I", fn["CAPTION"]))}; assert len(toc) == 1
    end = new.va + new.fs
    cp.CAVE = (end + 0x1f) & ~0xf
    cp.SITES = tuple(site[x] for x in cp.SITES); cp.SITES_T = tuple(site[x] for x in cp.SITES_T)
    cp.PLAYER, cp.PLAYER_T, cp.GOP_OPEN, cp.GOP_GET, cp.CAPTION = (fn[k] for k in ("PLAYER", "PLAYER_T", "GOP_OPEN", "GOP_GET", "CAPTION"))
    cp.TOC2 = ls.TOC2 = toc.pop(); cp.S_DATAGOP = ls.S_DATAGOP = strva(uf.STRINGS["S_DATAGOP"]); cp.S_STRTEXT = strva(uf.STRINGS["S_STRTEXT"])
    code = cp.build()
    ls.HOOK = (cp.CAVE + len(code[cp.CAVE]) + 0x3f) & ~0x3f
    ls.SITE, ls.NEXT, ls.GOP_OPEN, ls.GOP_GET = site[uf.ls.SITE], fn["NEXT"], fn["GOP_OPEN"], fn["GOP_GET"]
    code.update(ls.build(ls.movies_from_gop(ROOT)))
    limit = min(new.seg[1][3], new.va + new.seg[1][2]); top = end; used = []
    for va, c in sorted(code.items()):
        o = va - new.va + new.off
        if va >= end:
            assert va + len(c) <= limit and not any(d[o:o + len(c)]); used.append((va, va + len(c))); top = max(top, va + len(c))
        else: assert len(c) == 4 and struct.unpack(">I", d[o:o + 4])[0] >> 26 == 18
        d[o:o + len(c)] = c
    assert all(x[1] <= y[0] for x, y in zip(used, used[1:]))
    ph = struct.unpack(">Q", d[0x20:0x28])[0]; fs = top - new.va; struct.pack_into(">QQ", d, ph + 32, fs, fs)
    sh = struct.unpack(">Q", d[0x28:0x30])[0] + 27 * 64   # RPCS3: executable section over our code (see build.py)
    t, fl, ad = struct.unpack(">IQQ", d[sh + 4:sh + 24]); assert (t, fl, ad) == (1, 0, 0), (t, fl, ad)
    struct.pack_into(">QQQ", d, sh + 8, 6, end, end - new.va); struct.pack_into(">Q", d, sh + 32, top - end)
    out = fself.make(open(os.path.join(W, "eboot102", "EBOOT.BIN"), "rb").read(), bytes(d))
    os.makedirs(os.path.join(W, "out"), exist_ok=True); p = os.path.join(W, "out", "EBOOT.BIN"); open(p, "wb").write(out)
    print({k: hex(v) for k, v in fn.items()}, {hex(k): hex(v) for k, v in site.items()}, "TOC2", hex(cp.TOC2))
    print("code", [tuple(map(hex, x)) for x in used], "limit", hex(limit), "->", p, len(out))

if __name__ == "__main__":
    main()
