"""Extract the Japanese text of the GOP tables for translation.
usage: python -X utf8 -I tools/scriptx.py      -> work/script_ja/<table>.json (list of entries) + work/script_ja/stats.txt
Entry: {"key": build key ("R_..." = first text field, "R_...:N" = field N), "ja": text, "field": N,
        "speaker": voice-folder code or null, "voice": voice id or null, "dup_of": key of an earlier identical line}
Speaker codes: po_rio = Rion ... (docs/GLOSSARY.md "Speaker codes")."""
import glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gop
J = re.compile("[぀-ヿ一-鿿！-～　-〿]")
# player-visible tables (the others hold only developer field notes)
TABLES = ["scenariotext", "battletext", "subquesttext", "systemtext", "mainquest", "qboard", "item", "dictionary",
          "guide", "movie", "town", "vanquishrace"]
SKIP_FIELDS = {"movie": {5}}  # gop_movie field 5 = developer notes (strComment), never shown

def voice_folders():
    """voice id -> [folder codes] from SOUND.DAT's file list (work/list_SOUND.DAT.txt)."""
    m = {}
    for line in open(os.path.join(ROOT, "work", "list_SOUND.DAT.txt"), encoding="utf-8"):
        p = line.split()[-1]
        r = re.match(r"data/sound/voice/([^/]+)/([^/]+)\.at3$", p)
        if r: m.setdefault(r.group(2), []).append(r.group(1))
    return m

def extract(table, vf):
    g = gop.Gop(open(os.path.join(ROOT, "work", "gop", f"gop_{table}.gop"), "rb").read())
    sf = [i for i, f in enumerate(g.fields) if f[0] == 0x0f]
    idf = [i for i, f in enumerate(g.fields) if f[0] == 0x0e][0]
    out = []
    for r in g.records:
        sid = r[idf]
        for fi in sf:
            if fi in SKIP_FIELDS.get(table, ()): continue
            ja = r[fi]
            if not J.search(ja): continue
            e = {"key": sid if fi == sf[0] else f"{sid}:{fi}", "ja": ja, "field": fi, "speaker": None, "voice": None}
            if table == "scenariotext":
                e["voice"] = r[2] or None
                f = vf.get(r[2], [])
                e["speaker"] = f[0] if len(f) == 1 else None
            elif table == "battletext":
                m = re.match(r"R_BattleText([a-z0-9]+_[a-z0-9]+)_(\d+)", sid)
                if m: e["speaker"], e["voice"] = m.group(1), r[2] or None
            out.append(e)
    return out

def main():
    vf = voice_folders(); os.makedirs(os.path.join(ROOT, "work", "script_ja"), exist_ok=True)
    stats = []
    for t in TABLES:
        es = extract(t, vf); seen = {}
        for e in es:
            if e["ja"] in seen: e["dup_of"] = seen[e["ja"]]
            else: seen[e["ja"]] = e["key"]
        json.dump(es, open(os.path.join(ROOT, "work", "script_ja", f"{t}.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=0)
        uniq = [e for e in es if "dup_of" not in e]
        stats.append(f"{t:14} {len(es):6} lines {len(uniq):6} unique {sum(len(e['ja']) for e in uniq):8} chars")
    open(os.path.join(ROOT, "work", "script_ja", "stats.txt"), "w", encoding="utf-8").write("\n".join(stats) + "\n")
    print("\n".join(stats))

if __name__ == "__main__":
    main()
