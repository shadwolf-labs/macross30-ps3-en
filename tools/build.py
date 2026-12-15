"""Build a test disc: test_NAME/M30_NAME.iso = copy of the original .iso with translated files written in place.
usage: python -X utf8 tools/build.py NAME
- Text: script/en/gop/<table>.json or script/en/gop/<table>/*.json (parts)  {"<SelfId>": "English"} (first string field after the id) or
  {"<SelfId>:<field no>": "English"}; line breaks as \\n in the English (two characters, as the game's own).
- Every changed file goes back into its own slot in its pack when it fits, else into a slot freed by Space (a
  duplicate file made to share its identical twin). The records in the pack's header and in PACK.IDX get the new
  offset/sizes; bundles (FSTS) holding a changed file are rebuilt the same way. The file system is never changed.
- The game reads the named copy (via PACK.IDX), not the bundle copy (tests t1, 2026-12-12); both are updated.
Environment: BUNDLES_ONLY=1 change only the bundle copies (test). TEST_OVERRIDES=dir  extra {table: {id: text}} json files for experiments (work/mod_tests)."""
import glob, json, os, shutil, struct, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, os.path.join(ROOT, "tools", "ps3"))
import pidx, gop, iso_extract, textfit
ORIG = os.path.join(ROOT, "Macross 30 - Ginga o Tsunagu Utagoe (Japan).iso")
PACKDIR = "PS3_GAME/USRDIR/DATA/PACK/"

class DiscPack:
    """A pack file inside the disc image, read/written through its extents."""
    def __init__(self, iso, name, extents):
        self.iso, self.name, self.ext = iso, name, extents
    def _map(self, off, n):
        pos = 0
        for lba, size in self.ext:
            if off < pos + size:
                k = min(n, pos + size - off); yield lba * 2048 + off - pos, k
                off += k; n -= k
                if not n: return
            pos += size
        assert n == 0, "beyond file end"
    def read(self, off, n):
        out = b""
        for a, k in self._map(off, n): self.iso.seek(a); out += self.iso.read(k)
        return out
    def write(self, off, data):
        i = 0
        for a, k in self._map(off, len(data)): self.iso.seek(a); self.iso.write(data[i:i + k]); i += k

class Reader:
    def __init__(self, p): self.p = p; self.pos = 0
    def seek(self, o): self.pos = o
    def read(self, n): d = self.p.read(self.pos, n); self.pos += n; return d

def load_text():
    """{table file name: {key: English}}"""
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "script", "en", "gop", "*.json"))
                    + glob.glob(os.path.join(ROOT, "script", "en", "gop", "*", "*.json"))):
        t = os.path.basename(f)[:-5] if os.path.dirname(f).endswith("gop") else os.path.basename(os.path.dirname(f))
        out.setdefault(t, {}).update({k: v for k, v in json.load(open(f, encoding="utf-8")).items() if not k.startswith("_")})
    # translator jobs: script/en/jobs/*.json = {key: English}; table from work/script_ja, repeats filled in
    where, dups = {}, {}
    for f in glob.glob(os.path.join(ROOT, "work", "script_ja", "*.json")):
        t = "gop_" + os.path.basename(f)[:-5]
        for e in json.load(open(f, encoding="utf-8")):
            where[e["key"]] = t
            if "dup_of" in e: dups.setdefault(e["dup_of"], []).append(e["key"])
    for f in sorted(glob.glob(os.path.join(ROOT, "script", "en", "jobs", "*.json"))):
        for k, v in json.load(open(f, encoding="utf-8")).items():
            if k.startswith("_") or k not in where: continue
            for kk in [k] + dups.get(k, []):
                out.setdefault(where[kk], {}).setdefault(kk, v)
    od = os.environ.get("TEST_OVERRIDES")
    if od:
        for f in sorted(glob.glob(os.path.join(od, "*.json"))):
            for t, m in json.load(open(f, encoding="utf-8")).items(): out.setdefault(t, {}).update(m)
    return out

def translate_gop(data, tr, table=None):
    g = gop.Gop(data); strings = list(g.strings); fields = g.fields; n = 0
    g.share_all = table == "battletext"   # identical strings once: the grown table must fit the bundles (DECISIONS 20)
    ids = {}
    for r, fi, si in g.string_fields():
        if fields[fi][0] == 0x0e and r not in ids: ids[r] = g.strings[si]   # first id column = the record's id
    for r, fi, si in g.string_fields():
        if fields[fi][0] != 0x0f: continue
        sid = ids.get(r)
        first = fi == min(k for k, f in enumerate(fields) if f[0] == 0x0f)
        key = f"{sid}:{fi}"
        en = tr.get(key, tr.get(sid) if first else None)
        if en is not None:
            if not isinstance(en, str): en = en["en"]
            if table and not os.environ.get("NO_WRAP"): en = textfit.fit(table, fi, en)[0]
            strings[si] = en; n += 1
    if table == "movie" and os.environ.get("LIVESUB"):   # live movie subtitles: scripts + font bank (DECISIONS 27)
        ls = json.load(open(os.path.join(ROOT, "work", "livesub", "livesub.json"), encoding="utf-8"))
        fc = 5; assert fields[fc][0] == 0x0f   # strComment (developer notes, not shown in the game)
        for r, fi, si in g.string_fields():
            if fi == fc and ids.get(r) in ls: strings[si] = ls[ids[r]]; n += 1
    rows = []
    if table == "battletext" and not os.environ.get("NO_NEW_RECORDS"):   # voices without a text line (DECISIONS 20)
        src = os.path.join(ROOT, "script", "en", "voice_notext", "records.json")
        for k, v in json.load(open(src, encoding="utf-8")).items():
            if k.startswith("_"): continue
            en, clip, chara, face = v
            if not os.environ.get("NO_WRAP"): en = textfit.fit(table, 1, en)[0]
            rows.append([k, en, clip, chara, face])
    return g.build(strings, rows), n + len(rows)

# File ranges of the program whose Japanese must stay: the column names of the unit-placement table
# (pointer table at 0xaffbd8). The game looks columns up by these names; "隊番号" renamed = field load
# runs out of memory and crashes (found by halving, DECISIONS 18). Players never see them.
EBOOT_KEEP_JA = [(0x8e9528, 0x8e9770)]
CAVE_END = 0xa60000   # segment 1 (code, file 0 = va 0x10000) may grow into its zero padding up to here
# (file offset, Japanese, English): save-data title shown in the system Save/Load list.
EBOOT_EXTRA = [(0xa64754, "マクロス30～銀河を繋ぐ歌声～", "Macross 30: Voices across the Galaxy")]

def patch_eboot():
    """Decrypted program with the English of script/en/jobs (keys E_...) written over the Japanese, or None.
    Each string keeps its place and length: English + zero bytes. Written as a fake-signed SELF (debug key revision)."""
    ej = os.path.join(ROOT, "work", "script_ja", "eboot.json")
    if os.environ.get("NO_EBOOT") or not os.path.exists(ej): return None
    en = {}
    for f in glob.glob(os.path.join(ROOT, "script", "en", "jobs", "eboot_*.json")):
        en.update({k: v for k, v in json.load(open(f, encoding="utf-8")).items() if not k.startswith("_")})
    if not en: return None
    if "ebootsign" in os.environ.get("BISECT", "").split(","): en = {}   # test: signed, text unchanged
    if os.environ.get("EBOOT_SUBSET"):   # test: only these keys (json list)
        keep = set(json.load(open(os.environ["EBOOT_SUBSET"], encoding="utf-8"))); en = {k: v for k, v in en.items() if k in keep}
    d = bytearray(open(os.path.join(ROOT, "work", "eboot", "EBOOT.elf"), "rb").read()); n = 0
    for e in json.load(open(ej, encoding="utf-8")):
        if e["key"] not in en: continue
        ja = e["ja"].replace("\\n", "\n").encode(); new = en[e["key"]].replace("\\n", "\n").encode()
        assert len(new) <= len(ja), e["key"]
        for off in e["offsets"]:
            if any(a <= off < b for a, b in EBOOT_KEEP_JA): continue   # program-internal names (DECISIONS 18)
            assert d[off:off + len(ja)] == ja, e["key"]
            d[off:off + len(ja)] = new + bytes(len(ja) - len(new)); n += 1
    code = {}
    if not os.environ.get("NO_CAPTION_PATCH"):   # captions for program-played voices (DECISIONS 20)
        import caption_patch
        code.update(caption_patch.build())
    if os.environ.get("LIVESUB"):   # live movie subtitles drawn by the program (DECISIONS 27)
        import livesub_asm
        code.update(livesub_asm.build(livesub_asm.movies_from_gop(ROOT), debug=os.environ.get("LIVESUB_DEBUG")))
    if os.environ.get("TEST_EBOOT_CODE"):   # test builds only: program code patches {va: [asm lines]}
        import ppcasm
        code.update({int(va, 16): ppcasm.asm(l, int(va, 16)) for va, l in
                     json.load(open(os.environ["TEST_EBOOT_CODE"], encoding="utf-8")).items()})
    for va, c in code.items():
        o = va - 0x10000; assert o + len(c) <= CAVE_END, hex(va)
        if o >= 0xa5ad68:   # code cave after segment 1: grow the segment over it
            ph = struct.unpack(">Q", d[0x20:0x28])[0]; fs = max(struct.unpack(">Q", d[ph + 32:ph + 40])[0], o + len(c))
            struct.pack_into(">QQ", d, ph + 32, fs, fs)
        else: assert d[o:o + len(c)] != bytes(len(c))
        d[o:o + len(c)] = c; n += 1
    ph = struct.unpack(">Q", d[0x20:0x28])[0]; fs = struct.unpack(">Q", d[ph + 32:ph + 40])[0]
    if fs > 0xa5ad68:
        # The PS3 loader goes by the segments only; RPCS3 takes the extent of code from the executable sections
        # and would run the cave in its slow fallback ("Invalid branch ... -> 0xa6ad80" in its log). Section 27
        # (not loaded: no address, no flags) is made an executable section over the cave.
        sh = struct.unpack(">Q", d[0x28:0x30])[0] + 27 * 64
        t, fl, ad = struct.unpack(">IQQ", d[sh + 4:sh + 24])
        assert (t, fl) == (1, 0) and ad in (0, 0x10000 + 0xa5ad68), (t, fl, ad)
        struct.pack_into(">QQQ", d, sh + 8, 6, 0x10000 + 0xa5ad68, 0xa5ad68)
        struct.pack_into(">Q", d, sh + 32, fs - 0xa5ad68)
    for off, ja, new in EBOOT_EXTRA:   # strings the extraction missed
        ja, new = ja.encode(), new.encode(); assert len(new) <= len(ja) and d[off:off + len(ja)] == ja, off
        d[off:off + len(ja)] = new + bytes(len(ja) - len(new)); n += 1
    print(f"  EBOOT: {n} strings replaced, fake-signed (tools/ps3/fself.py)")
    import fself
    return fself.make(open(os.path.join(ROOT, "work", "eboot", "EBOOT.BIN"), "rb").read(), bytes(d))

def patch_pack2(iso, files, idx, repl, name="DATA2.DAT"):
    """Whole-file replacements (work/replace) for files of a second pack (DATA2.DAT holds its own copies of the
    cockpit HUD pictures, the control guides, credits ...). In the file's slot if it fits, else in a slot made by
    sharing duplicates (Space). Records updated in the pack header and PACK.IDX."""
    pk = DiscPack(iso, name, files[PACKDIR + name]); entries = pidx.read_index(Reader(pk))
    todo = [e for e in entries if e[0] in repl]
    if not todo: return 0
    offsets = sorted(e[1] for e in entries) + [sum(s for _, s in pk.ext)]
    nxt = {o: offsets[i + 1] for i, o in enumerate(offsets[:-1])}
    hl = struct.unpack("<II", pk.read(0x20, 8)); head = bytearray(pk.read(0, hl[0] + hl[1])); space = None
    for path, off, real, stored in todo:
        st0 = pk.read(off, stored or real); st = pack_like(st0, stored, repl[path]); where = off
        if len(st) > nxt[off] - off and "share" in os.environ.get("BISECT", "").split(","):
            print(f"  {name} {path}: does not fit, left out (BISECT share)"); continue
        if len(st) > nxt[off] - off:
            if space is None: space = Space(pk, entries, nxt, set(repl))
            where, _ = space.take(len(st), (head, idx))
        pk.write(where, st + bytes(max(0, (stored or real) - len(st)) if where == off else 0))
        for buf in (head, idx):
            r = pidx.find_record(bytes(buf), off, real, stored)
            struct.pack_into("<III", buf, r + 12, where, len(repl[path]), len(st) if stored else 0)
        print(f"  {name} {path}: {stored or real} -> {len(st)} bytes" + ("" if where == off else f", moved to {where:#x}"))
    pk.write(0, bytes(head))
    return len(todo)

def md5(d):
    import hashlib
    return hashlib.md5(d).hexdigest()

def fsts_replace_raw(b, rawmap, repl):
    """Rebuild an FSTS bundle: members whose path is in rawmap and whose content is that original (md5) get the
    new content; members in repl (pictures that exist only in bundles) are replaced by path. None if no change."""
    n, to, no, ns = struct.unpack("<4I", b[4:20]); names = b[no:no + ns]
    ents = [list(struct.unpack("<4I", b[to + 16 * i:to + 16 * i + 16])) for i in range(n)]
    blobs = []; hit = 0
    for e in ents:
        nm = names[e[0]:names.index(b"\0", e[0])].decode(); blob = b[e[1]:e[1] + (e[3] or e[2])]
        new = None
        if nm in rawmap:
            raw = pidx.unpack(blob, e[2]) if e[3] else blob
            if md5(raw) == rawmap[nm][0]: new = rawmap[nm][1]
        elif nm in repl: new = repl[nm]
        if new is not None:
            blob = pack_like(blob, e[3], new); e[2] = len(new); hit += 1
        blobs.append(blob)
    if not hit: return None
    pos = (no + ns + 15) & ~15; body = bytearray()
    for e, blob in zip(ents, blobs):
        stored = len(blob) if (e[3] or blob[:4] == b"segs" or blob[:2] == b"\x78\xda") else 0
        e[1] = pos; e[3] = stored if e[3] or stored else 0
        body += blob + bytes((-len(blob)) % 16); pos += len(blob) + (-len(blob)) % 16
    head = bytearray(b[:(no + ns + 15) & ~15])
    for i, e in enumerate(ents): struct.pack_into("<4I", head, to + 16 * i, *e)
    last = max(range(len(ents)), key=lambda i: ents[i][1]); end = ents[last][1] + len(blobs[last])
    return (bytes(head) + bytes(body))[:max(end, len(b) if len(b) < end else end)], hit

def patch_filesets(iso, files, idx, rawmap, repl):
    """FILESET0/1/2.DAT are bundles only (per scene); they carry their own copies of scripts, text tables and
    pictures, and the game reads those (test t9: the Lua alias changed only in LUA.DAT stayed Japanese).
    Every bundle holding a changed file is rebuilt in its slot."""
    total = 0
    for name in ("FILESET0.DAT", "FILESET1.DAT", "FILESET2.DAT"):
        pk = DiscPack(iso, name, files[PACKDIR + name])
        hl = struct.unpack("<II", pk.read(0x20, 8)); head = bytearray(pk.read(0, hl[0] + hl[1]))
        bt, bn = struct.unpack("<II", head[0x18:0x20]); cnt, = struct.unpack("<I", head[bt:bt + 4])
        brecs = [struct.unpack("<5I", head[bt + o:bt + o + 20]) for o in struct.unpack(f"<{cnt}I", head[bt + 4:bt + 4 + 4 * cnt])]
        starts = sorted(r[2] for r in brecs) + [sum(s for _, s in pk.ext)]
        nb = nm_ = 0; too_big = []
        for nameoff, _z, boff, bsize, bcount in brecs:
            b = pk.read(boff, bsize)
            if b[:4] != b"FSTS": continue
            r = fsts_replace_raw(b, rawmap, repl)
            if r is None: continue
            new, hit = r; slot = starts[starts.index(boff) + 1] - boff
            if len(new) > slot: too_big.append((boff, len(new) - slot)); continue
            pk.write(boff, new + bytes(max(0, bsize - len(new))))
            for buf in (head, idx):
                k = bytes(buf).find(struct.pack("<II", boff, bsize))
                if k > 0: struct.pack_into("<II", buf, k, boff, len(new))
            nb += 1; nm_ += hit
        pk.write(0, bytes(head))
        print(f"  {name}: {nb} bundles rebuilt ({nm_} files)" + (f"; {len(too_big)} bundles too big, skipped: {too_big[:5]}" if too_big else ""))
        total += nb
    return total

LUA_CALLS = ("AddPilotAlias", "CreateActionLog", "INFO_EVENT", "EQCaption", "OpenSystemDialogYN")
# Code changes (exact whole line -> same length). Battle chatter (BattleSpeak) plays without a caption unless
# str_flag is ON; the developers left an "ON" line commented out in Speak: uncommented, every battle line shows its
# battle radio text the way ScenarioSpeak lines do (user decision: subtitle all voiced speech).
LUA_CODE = {"data/script/common/common.lua": [("--\tstr_flag = ON\t-- デバッグ用", "  \tstr_flag = ON\t-- デバッグ用")]}
for _p, _l in json.load(open(os.path.join(ROOT, "tools", "lua_code.json"), encoding="utf-8")).items():
    if not _p.startswith("_"): LUA_CODE.setdefault(_p, []).extend(tuple(x) for x in _l)   # caption helper (DECISIONS 19)
if os.environ.get("TEST_LUA_CODE"):   # test builds only: extra {path: [[old line, new line], ...]}
    for _p, _l in json.load(open(os.environ["TEST_LUA_CODE"], encoding="utf-8")).items():
        LUA_CODE.setdefault(_p, []).extend(tuple(x) for x in _l)

def patch_lua(iso, files, idx, rawmap=None):
    """On-screen Japanese in the Lua scripts (LUA.DAT): string literals inside LUA_CALLS lines, from
    script/en/lua.json. Changed lines may get shorter (records carry the size); a longer one drops spaces; recompressed
    like the original and written in its own slot (records updated in LUA.DAT's header and PACK.IDX)."""
    import re
    src = os.path.join(ROOT, "script", "en", "lua.json")
    if not os.path.exists(src): return 0
    tr = {k: v for k, v in json.load(open(src, encoding="utf-8")).items() if not k.startswith("_")}
    lp = DiscPack(iso, "LUA.DAT", files[PACKDIR + "LUA.DAT"]); entries = pidx.read_index(Reader(lp))
    offsets = sorted(e[1] for e in entries) + [sum(s for _, s in lp.ext)]
    nxt = {o: offsets[i + 1] for i, o in enumerate(offsets[:-1])}
    hl = struct.unpack("<II", lp.read(0x20, 8)); head = bytearray(lp.read(0, hl[0] + hl[1])); n = 0
    lit = re.compile(r'"([^"\n]*)"')
    for path, off, real, stored in entries:
        st = lp.read(off, stored or real); raw = pidx.unpack(st, real) if stored else st
        lines = raw.decode("utf-8").split("\n"); hit = False
        for i, line in enumerate(lines):
            code = line.split("--")[0]
            if not any(c in code for c in LUA_CALLS): continue
            new = lit.sub(lambda m: '"' + tr[m.group(1)] + '"' if m.group(1) in tr else m.group(0), line)
            if new != line:
                body = new.rstrip("\r"); cr = new[len(body):]
                pad = len(line.encode()) - len(new.encode())
                while pad < 0:   # longer: drop spaces/tabs outside string literals (Lua ignores them)
                    parts = body.split('"'); k = next((j for j in range(0, len(parts), 2)
                                                         if " " in parts[j] or "\t" in parts[j]), None)
                    assert k is not None, (path, line)
                    w = " " if " " in parts[k] else "\t"; parts[k] = parts[k].replace(w, "", 1)
                    body = '"'.join(parts); pad += 1
                lines[i] = body + cr; hit = True   # shorter is fine: the records carry the size
        for old, new in dict.fromkeys(LUA_CODE.get(path, ())):   # same-length code changes (DECISIONS 17, 19)
            assert len(old.encode()) == len(new.encode()), (path, old)
            if "\n" in old:   # a block of whole lines
                txt = "\n".join(lines)
                if lines[0].endswith("\r"):   # CRLF file: same change, padded back to the same size
                    old = old.replace("\n", "\r\n"); new = new.replace("\n", "\r\n")
                    new += " " * (len(old.encode()) - len(new.encode()))
                assert txt.count(old) == 1 and len(old.encode()) == len(new.encode()), (path, old[:40])
                lines = txt.replace(old, new).split("\n"); hit = True; continue
            k = [i for i, l in enumerate(lines) if l.rstrip("\r") == old]   # identical lines: all of them
            assert k, (path, old)
            for i in k: lines[i] = lines[i].replace(old, new)
            hit = True
        if not hit: continue
        newraw = "\n".join(lines).encode("utf-8")
        if rawmap is not None: rawmap[path] = (md5(raw), newraw)
        newst = pack_like(st, stored, newraw); assert len(newst) <= nxt[off] - off, path
        lp.write(off, newst + bytes(max(0, (stored or real) - len(newst))))
        for buf in (head, idx):
            r = pidx.find_record(bytes(buf), off, real, stored)
            struct.pack_into("<III", buf, r + 12, off, len(newraw), len(newst) if stored else 0)
        n += 1
    lp.write(0, bytes(head))
    print(f"  LUA.DAT: {n} scripts with on-screen text translated")
    return n

def pack_like(orig_blob, raw_was_stored, new):
    """Compress new the way the original blob was stored (raw / segs / zlib)."""
    if not raw_was_stored: return new
    return pidx.pack_segs(new) if orig_blob[:4] == b"segs" else pidx.deflate_min(new, 15)

def load_replace():
    """{game path: new file bytes} from work/replace/<game path> (pictures and other whole files)."""
    out = {}; top = os.path.join(ROOT, "work", "replace")
    for d, _, fs in os.walk(top):
        for f in fs:
            p = os.path.relpath(os.path.join(d, f), top).replace(os.sep, "/")
            if p.startswith("data/"): out[p] = open(os.path.join(d, f), "rb").read()
    return out

def fsts_replace(b, newfiles, repl={}):
    """Rebuild an FSTS bundle with new stored data for members whose (path) is in newfiles (stored form ready)
    or repl (raw bytes, compressed like the original member); None if none."""
    assert b[:4] == b"FSTS"
    n, to, no, ns = struct.unpack("<4I", b[4:20]); names = b[no:no + ns]
    ents = [list(struct.unpack("<4I", b[to + 16 * i:to + 16 * i + 16])) for i in range(n)]
    blobs = []; hit = False
    for e in ents:
        nm = names[e[0]:names.index(b"\0", e[0])].decode()
        blob = b[e[1]:e[1] + (e[3] or e[2])]
        if nm in newfiles:
            assert newfiles[nm][0] == blob, nm
            blob = newfiles[nm][1]; e[2] = newfiles[nm][2]; hit = True
        elif nm in repl:
            blob = pack_like(blob, e[3], repl[nm]); e[2] = len(repl[nm]); hit = True
        blobs.append(blob)
    if not hit: return None
    pos = (no + ns + 15) & ~15; body = bytearray()
    for e, blob in zip(ents, blobs):
        stored = len(blob) if (e[3] or blob[:4] == b"segs" or blob[:2] == b"\x78\xda") else 0
        e[1] = pos; e[3] = stored if e[3] or stored else 0
        body += blob + bytes((-len(blob)) % 16); pos += len(blob) + (-len(blob)) % 16
    head = bytearray(b[:(no + ns + 15) & ~15])
    for i, e in enumerate(ents): struct.pack_into("<4I", head, to + 16 * i, *e)
    out = bytes(head) + bytes(body)
    return out

class Space:
    """Free room in a pack, made on demand by pointing a duplicate file's records at its identical twin (same
    stored bytes; DATA.DAT has 447 such groups, mostly map textures copied per map folder) and reusing its slot."""
    def __init__(self, data, entries, nxt, keep):
        import hashlib
        self.data, self.nxt, self.keep = data, nxt, keep; groups = {}
        for e in entries:
            groups.setdefault(hashlib.md5(data.read(e[1], e[3] or e[2])).hexdigest(), []).append(e)
        self.spare = []  # (slot size, entry, twin entry)
        for g in groups.values():
            g.sort(key=lambda e: e[1])
            for e in g[1:]:
                if e[1] != g[0][1]: self.spare.append((nxt[e[1]] - e[1], e, g[0]))
        self.spare.sort(key=lambda t: t[0]); self.used = []
    def take(self, n, bufs):
        """Offset of a free slot of at least n bytes; updates the duplicate's records in bufs (header, PACK.IDX)."""
        for k, (size, e, twin) in enumerate(self.spare):
            if size >= n and e[0] not in self.keep:
                try: pos = [pidx.find_record(bytes(buf), e[1], e[2], e[3]) for buf in bufs]
                except AssertionError: continue          # record not unique (same numbers in another pack): skip
                del self.spare[k]
                for buf, i in zip(bufs, pos): struct.pack_into("<I", buf, i + 12, twin[1])
                self.used.append((e[0], twin[0])); return e[1], size
        # no single slot: free a run of side-by-side duplicates (each shares its twin) big enough for n
        def unique(e):
            try: [pidx.find_record(bytes(buf), e[1], e[2], e[3]) for buf in bufs]; return True
            except AssertionError: return False
        free = sorted((t[1][1], k) for k, t in enumerate(self.spare) if t[1][0] not in self.keep and unique(t[1]))
        best = None; i = 0
        while i < len(free):
            j = i; end = free[i][0] + self.spare[free[i][1]][0]
            while end - free[i][0] < n and j + 1 < len(free) and free[j + 1][0] == end:
                j += 1; end += self.spare[free[j][1]][0]
            if end - free[i][0] >= n and (best is None or end - free[i][0] < best[0]): best = (end - free[i][0], i, j)
            i += 1
        if best:
            size, i, j = best; ks = [free[x][1] for x in range(i, j + 1)]; start = free[i][0]
            for k in ks:
                _, e, twin = self.spare[k]
                for buf in bufs:
                    r = pidx.find_record(bytes(buf), e[1], e[2], e[3]); struct.pack_into("<I", buf, r + 12, twin[1])
                self.used.append((e[0], twin[0]))
            for k in sorted(ks, reverse=True): del self.spare[k]
            return start, size
        raise SystemExit(f"no free slot of {n} bytes (largest spare: {max(s for s, *_ in self.spare) if self.spare else 0})")

def main():
    name = sys.argv[1]; t0 = time.time()
    out_dir = os.path.join(ROOT, f"test_{name}"); os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"M30_{name}.iso")
    with open(ORIG, "rb") as f: files = iso_extract.files(f)
    print("copying the original image ..."); shutil.copyfile(ORIG, out)
    text = load_text(); repl = load_replace()
    skip = set(os.environ.get("BISECT", "").split(","))   # test builds only: leave out repl, gop, lua, eboot, share
    if "repl" in skip: repl = {}
    if "gop" in skip: text = {}
    with open(out, "r+b") as iso:
        idxp = DiscPack(iso, "PACK.IDX", files[PACKDIR + "PACK.IDX"])
        idx = bytearray(idxp.read(0, sum(s for _, s in idxp.ext)))
        data = DiscPack(iso, "DATA.DAT", files[PACKDIR + "DATA.DAT"])
        entries = pidx.read_index(Reader(data))
        offsets = sorted(e[1] for e in entries) + [sum(s for _, s in data.ext)]
        nxt = {o: offsets[i + 1] for i, o in enumerate(offsets[:-1])}
        hlen = struct.unpack("<II", data.read(0x20, 8)); head = bytearray(data.read(0, hlen[0] + hlen[1]))
        changed = 0; newfiles = {}; space = None; rawmap = {}
        for path, off, real, stored in entries:
            base = path.split("/")[-1]
            if path in repl:
                orig_st = data.read(off, stored or real); new = repl[path]; n = "whole file"
                st = pack_like(orig_st, stored, new)
            else:
                if not (base.endswith(".gop") and base[:-4] in text): continue
                orig_st = data.read(off, stored or real); orig = pidx.unpack(orig_st, real)
                new, n = translate_gop(orig, text[base[:-4]], base[4:-4])
                if new == orig: continue
                st = pidx.pack_segs(new) if orig is not None and data.read(off, 4) == b"segs" else pidx.zlib.compress(new, 9)
            slot = nxt[off] - off; where = off
            newfiles[path] = (orig_st, st, len(new))
            rawmap[path] = (md5(pidx.unpack(orig_st, real) if stored else orig_st), new)
            if os.environ.get("BUNDLES_ONLY"): print(f"  {path}: bundle copy only (test)"); continue
            if len(st) > slot and "share" in skip:
                del newfiles[path], rawmap[path]; print(f"  {path}: does not fit, left out (BISECT share)"); continue
            if len(st) > slot:
                if space is None: space = Space(data, entries, nxt, {p for p, *_ in entries if p.endswith(".gop")} | set(repl))
                where, slot = space.take(len(st), (head, idx))
            data.write(where, st + bytes(max(0, stored - len(st)) if where == off else 0))
            for buf in (head, idx):
                i = pidx.find_record(bytes(buf), off, real, stored)
                struct.pack_into("<III", buf, i + 12, where, len(new), len(st) if stored else 0)
            changed += 1; print(f"  {path}: {n} {'' if n == 'whole file' else 'strings'}, {stored} -> {len(st)} bytes" + ("" if where == off else f", moved to {where:#x}"))
        # bundles ("FSTS", second table of the pack header): rebuild those holding a changed file
        bt, bn = struct.unpack("<II", head[0x18:0x20])
        cnt, = struct.unpack("<I", head[bt:bt + 4])
        brecs = [struct.unpack("<5I", head[bt + o:bt + o + 20]) for o in struct.unpack(f"<{cnt}I", head[bt + 4:bt + 4 + 4 * cnt])]
        bstarts = sorted(r[2] for r in brecs) + [offsets[-1]]
        for nameoff, _z, boff, bsize, bcount in brecs:
            b = data.read(boff, bsize)
            new = fsts_replace(b, newfiles, repl)
            if new is None: continue
            slot = bstarts[bstarts.index(boff) + 1] - boff
            where = boff
            if len(new) > slot and "share" in skip:
                print(f"  bundle at {boff:#x}: does not fit, left out (BISECT share)"); continue
            if len(new) > slot:
                if space is None: space = Space(data, entries, nxt, {p for p, *_ in entries if p.endswith(".gop")} | set(repl))
                where, slot = space.take(len(new), (head, idx))
            data.write(where, new + bytes(max(0, bsize - len(new)) if where == boff else 0))
            for buf in (head, idx):
                k = bytes(buf).find(struct.pack("<II", boff, bsize)); assert k > 0 and bytes(buf).find(struct.pack("<II", boff, bsize), k + 1) < 0
                struct.pack_into("<II", buf, k, where, len(new))
            print(f"  bundle at {boff:#x}: {bsize} -> {len(new)} bytes" + (f", moved to {where:#x}" if where != boff else ""))
        if space:
            for a, b in space.used: print(f"  room made: {a} now shares {b}")
        if "lua" not in skip: changed += patch_lua(iso, files, idx, rawmap)
        changed += patch_filesets(iso, files, idx, rawmap, repl)
        changed += patch_pack2(iso, files, idx, repl)
        data.write(0, bytes(head)); idxp.write(0, bytes(idx))
        # text inside the program (EBOOT.BIN): replaced in place (tools/ebootx.py, NOTES "Program text")
        eb = None if "eboot" in skip else patch_eboot()
        if eb:
            (lba, size), *more = files["PS3_GAME/USRDIR/EBOOT.BIN"]; assert not more and len(eb) == size
            iso.seek(lba * 2048); iso.write(eb + bytes(size - len(eb)))
        # movies with burned-in English subtitles (tools/movies.py; same size as the originals; DECISIONS 15)
        mv = os.path.join(ROOT, "work", "movies", "burn"); nmv = 0
        if os.path.isdir(mv) and not os.environ.get("NO_MOVIES"):
            for fn in sorted(os.listdir(mv)):
                key = "PS3_GAME/USRDIR/DATA/MOVIE/" + fn
                if not fn.endswith(".PAM") or key not in files: continue
                (lba, size), *more = files[key]; assert not more and os.path.getsize(os.path.join(mv, fn)) == size, fn
                with open(os.path.join(mv, fn), "rb") as src:
                    iso.seek(lba * 2048)
                    while True:
                        b = src.read(1 << 24)
                        if not b: break
                        iso.write(b)
                nmv += 1
            print(f"  movies: {nmv} with English subtitles"); changed += nmv
        # game name in the PS3 menu in English (as Megazone 23 PS3, user decision there; DECISIONS 8)
        import sfo
        (lba, size), = files["PS3_GAME/PARAM.SFO"]; iso.seek(lba * 2048); sd = iso.read(size)
        iso.seek(lba * 2048); iso.write(sfo.set_text(sd, "TITLE", "Macross 30: Voices across the Galaxy"))
    print(f"{changed} files changed -> {out} ({time.time() - t0:.0f} s)")

if __name__ == "__main__":
    main()
