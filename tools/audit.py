"""Audit a built disc for Japanese text left anywhere: every file of every pack (named files and FSTS bundle
members, compressed or not), the program (EBOOT.elf text is checked separately) and loose files.
Reports per file the Japanese runs found (UTF-8, Shift-JIS and UTF-16 searched). Lua: comments are ignored.
usage: python -X utf8 -I tools/audit.py IMAGE.iso [out.tsv]"""
import os, re, struct, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "ps3")]
import pidx, iso_extract
from build import DiscPack, Reader, PACKDIR

JA = r"[぀-ヿ㐀-鿿ｦ-ﾟ]"
RUN = re.compile(JA + r"[　-ヿ㐀-鿿！-ﾟ]{1,}")
def u8_runs(b):
    t = b.decode("utf-8", "ignore"); return RUN.findall(t)
def sjis_runs(b):
    out = []
    for m in re.finditer(rb"(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]){3,}", b):
        try:
            t = m.group().decode("cp932")
            if len(RUN.findall(t)) and sum(1 for c in t if "぀" <= c <= "ヿ") >= 1: out.append(t)
        except UnicodeDecodeError: pass
    return out
def u16_runs(b):
    out = []
    for enc, pat in (("utf-16-le", rb"(?:[\x40-\xff][\x30-\x9f]){3,}"), ("utf-16-be", rb"(?:[\x30-\x9f][\x40-\xff]){3,}")):
        for m in re.finditer(pat, b):
            s = m.start() - (m.start() % 2)
            t = b[s:m.end() + (m.end() - s) % 2].decode(enc, "ignore")
            r = RUN.findall(t)
            if r and sum(len(x) for x in r) >= 3 and sum(1 for c in t if "぀" <= c <= "ヿ"): out += r
    return out

def scan(name, data):
    if name.endswith(".lua"):
        data = b"\n".join(l.split(b"--")[0] for l in data.split(b"\n"))
    r = u8_runs(data)
    kind = "utf8"
    if not r and not name.endswith((".dds", ".mdl", ".anm", ".gtf")):
        r = sjis_runs(data); kind = "sjis"
        if not r: r = u16_runs(data); kind = "utf16"
    return kind, r

def members(b):
    n, to, no, ns = struct.unpack("<4I", b[4:20]); names = b[no:no + ns]
    for i in range(n):
        e = struct.unpack("<4I", b[to + 16 * i:to + 16 * i + 16])
        nm = names[e[0]:names.index(b"\0", e[0])].decode()
        blob = b[e[1]:e[1] + (e[3] or e[2])]
        yield nm, (pidx.unpack(blob, e[2]) if e[3] else blob)

def main():
    img = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "work", "audit.tsv")
    rows = []; seen = collections.Counter()
    with open(img, "rb") as iso:
        files = iso_extract.files(iso)
        for name in sorted(k for k in files if k.startswith(PACKDIR) and k.endswith(".DAT")):
            pk = DiscPack(iso, name, files[name]); short = name.split("/")[-1]
            try: entries = pidx.read_index(Reader(pk))
            except Exception as e: print(short, "index?", e); entries = []
            for path, off, real, stored in entries:
                try: d = pidx.unpack(pk.read(off, stored or real), real) if stored else pk.read(off, real)
                except Exception as e: rows.append((short, path, "ERR", str(e))); continue
                seen[short] += 1
                k, r = scan(path, d)
                if r: rows.append((short, path, k, " | ".join(dict.fromkeys(r))[:300]))
            hl = struct.unpack("<II", pk.read(0x20, 8)); head = pk.read(0, hl[0] + hl[1])
            bt, bn = struct.unpack("<II", head[0x18:0x20])
            if bt and bt < len(head):
                cnt, = struct.unpack("<I", head[bt:bt + 4])
                for o in struct.unpack(f"<{cnt}I", head[bt + 4:bt + 4 + 4 * cnt]):
                    _, _, boff, bsize, _ = struct.unpack("<5I", head[bt + o:bt + o + 20])
                    b = pk.read(boff, bsize)
                    if b[:4] != b"FSTS": continue
                    for nm, d in members(b):
                        seen[short + " bundles"] += 1
                        k, r = scan(nm, d)
                        if r: rows.append((short + f"@{boff:x}", nm, k, " | ".join(dict.fromkeys(r))[:300]))
        for k in sorted(files):
            if k.startswith(PACKDIR) or k.endswith((".PAM", ".DAT", "EBOOT.BIN")): continue
            (lba, size), *_ = files[k]
            if size > 50_000_000: continue
            iso.seek(lba * 2048); d = iso.read(size); seen["loose"] += 1
            kk, r = scan(k, d)
            if r: rows.append(("loose", k, kk, " | ".join(dict.fromkeys(r))[:300]))
    with open(out, "w", encoding="utf-8") as f:
        for r in rows: f.write("\t".join(r) + "\n")
    print(dict(seen)); print(len(rows), "files with Japanese ->", out)

if __name__ == "__main__":
    main()
