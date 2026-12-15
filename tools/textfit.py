"""Fit English into the game's text boxes: break lines at spaces (the game itself breaks inside words).
Widths are in the game font's advance units (font_j24x24.abf; on screen x1.118 at 720p).
usage: python -X utf8 -I tools/textfit.py check script/en/gop/<table>.json   -> lists lines that don't fit
       python -X utf8 -I tools/textfit.py checkjob script/en/jobs/<job>.json  -> same for a translator job
       python -X utf8 -I tools/textfit.py wrap "<table>" "<key>" "English text"
In the English, "\\n" (two characters) forces a break; otherwise breaks are placed by wrap().
RULES: (table, field) -> (width, max lines). Measured: scenario (story subtitles) ~626-640 wide (test t2).
Others marked "guess" until measured in the game."""
import json, os, re, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "work", "bundles", "resident", "data", "font", "font_j24x24.abf")
RULES = {
    ("scenariotext", 1): (520, 3),     # 3 lines measured (t2); 520 keeps clear of the battle HUD ammo panel (t5)
    ("subquesttext", 1): (520, 3),     # guess: same subtitle display as the story
    ("battletext", 1): (520, 2),       # guess: to measure
    ("systemtext", 1): (600, 7),       # guess: Japanese lines up to 608
    ("item", 1): (310, 1),             # guess: item names, Japanese up to 307
    ("item", 2): (540, 4),             # guess
    ("dictionary", 1): (440, 1),       # guess
    ("dictionary", 2): (800, 11),      # guess: Japanese lines up to 819
    ("guide", 1): (230, 1), ("guide", 2): (510, 1), ("guide", 3): (860, 1),   # guess
    ("qboard", 97): (250, 1), ("qboard", 99): (230, 1), ("qboard", 101): (300, 1),
    ("qboard", 103): (300, 1), ("qboard", 105): (300, 1),
    ("qboard", 100): (760, 3),         # guess: Japanese uses long lines, wrapped by the game
    ("mainquest", 1): (320, 1), ("mainquest", 2): (760, 3), ("mainquest", 4): (760, 3), ("mainquest", 6): (760, 3),
    ("movie", 1): (440, 1), ("town", 1): (200, 1), ("vanquishrace", 1): (300, 1),
}
EXTRA = "○△×□●◆★☆♪→←↑↓αβγ"  # in the font and fine in English text (buttons as the game shows them)
DEFAULT = (420, 1)  # hints, prizes and other short fields: guess
_adv = None

def adv():
    global _adv
    if _adv is None:
        d = open(FONT, "rb").read(); i = d.index(b"BFNTCBLK"); size, = struct.unpack(">I", d[i + 8:i + 12]); _adv = {}
        for k in range(i + 16, i + 16 + size - 15, 32):
            _adv[struct.unpack(">I", d[k:k + 4])[0]] = struct.unpack(">h", d[k + 16:k + 18])[0]
    return _adv

def width(s):
    a = adv(); return sum(a.get(ord(c), 24) for c in s)

def rule(table, field):
    if table == "mainquest" and field >= 7: return (420, 1)
    return RULES.get((table, field), DEFAULT)

def wrap(text, w):
    """Lines of text broken at spaces so each line's width <= w (forced breaks: \\n)."""
    out = []
    for para in text.split("\\n"):
        line = ""
        for word in para.split(" "):
            cand = word if not line else line + " " + word
            if width(cand) <= w or not line: line = cand
            else: out.append(line); line = word
        out.append(line)
    return out

def fit(table, field, text):
    """(game string with \\n breaks, problem or None)"""
    w, n = rule(table, field)
    lines = wrap(text, w)
    prob = None
    if len(lines) > n: prob = f"{len(lines)} lines (max {n})"
    elif any(width(l) > w for l in lines): prob = "a word is wider than the box"
    elif re.search(r"[^\x20-\x7e" + EXTRA + "]", text): prob = "character not allowed: " + "".join(sorted(set(re.findall(r"[^\x20-\x7e" + EXTRA + "]", text))))
    return "\\n".join(lines), prob

def field_of(key):
    m = re.search(r":(\d+)$", key); return int(m.group(1)) if m else 1

def main():
    if sys.argv[1] == "wrap":
        print(fit(sys.argv[2], field_of(sys.argv[3]), sys.argv[4])); return
    if sys.argv[1] == "checkjob":   # script/en/jobs/<job>.json: table of each key from work/script_ja
        import glob
        where, ja, budget = {}, {}, {}
        for f in glob.glob(os.path.join(ROOT, "work", "script_ja", "*.json")):
            for e in json.load(open(f, encoding="utf-8")):
                where[e["key"]] = os.path.basename(f)[:-5]; ja[e["key"]] = e["ja"]; budget[e["key"]] = e.get("bytes")
        d = json.load(open(sys.argv[2], encoding="utf-8")); bad = 0
        for k, v in d.items():
            if k.startswith("_"): continue
            if k not in where: bad += 1; print(f"{k}: unknown key"); continue
            if where[k] == "eboot":   # program text: byte budget, and no line wider / no more lines than the Japanese
                s, p = v, None; real = v.replace("\\n", "\n"); jl = ja[k].split("\\n")
                if len(real.encode()) > budget[k]: p = f"{len(real.encode())} bytes, room for {budget[k]}"
                elif len(v.split("\\n")) > len(jl): p = f"{len(v.split(chr(92) + 'n'))} lines, Japanese has {len(jl)}"
                elif max(width(l) for l in v.split("\\n")) > max(max(width(l) for l in jl) * 1.25, 150): p = "a line is much wider than the Japanese"
                elif re.search(r"[^\x20-\x7e" + EXTRA + "]", v): p = "character not allowed"
            else:
                s, p = fit(where[k], field_of(k), v)
            codes = re.findall(r"%[0-9.]*l*[a-z]", ja[k])
            if not p and codes != re.findall(r"%[0-9.]*l*[a-z]", v): p = f"format codes must be {codes} in this order"
            if not p and v.count("\\n") > ja[k].count("\\n") and where[k] in ("scenariotext", "battletext", "subquesttext"):
                p = "don't put \\n in dialogue (it is wrapped automatically)"
            if p: bad += 1; print(f"{k}: {p}: {s}")
        print(f"{len(d)} lines, problems: {bad}"); return
    path = sys.argv[2]; table = os.path.basename(path)[:-5].replace("gop_", "")
    d = json.load(open(path, encoding="utf-8")); bad = 0
    for k, v in d.items():
        if k.startswith("_"): continue
        en = v if isinstance(v, str) else v.get("en", "")
        s, p = fit(table, field_of(k), en)
        if p: bad += 1; print(f"{k}: {p}: {s}")
    print(f"problems: {bad}")

if __name__ == "__main__":
    main()
