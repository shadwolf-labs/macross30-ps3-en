"""script/en/movies.json + seminar_1/2.json (keys MV_/SM_, timings from work/tr/jobs/movies.json, seminar.json) -> work/movies/subs/<movie>.ass,
ready to burn into the PAMF movies (style as Megazone 23: white Arial 40 bold, black outline, bottom centre).
Empty lines (songs, noise) are left out. A subtitle never runs into the next one."""
import json, os

HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Arial,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,60,60,36,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def sec(t):
    h, m, x = t.split(":"); s, ms = x.split(","); return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

def ts(s):
    cs = int(round(s * 100)); return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"

def main(out="work/movies/subs"):
    os.makedirs(out, exist_ok=True)
    en = {}
    for f in ("script/en/movies.json", "script/en/seminar_1.json", "script/en/seminar_2.json"):
        if os.path.exists(f): en.update(json.load(open(f, encoding="utf8")))
    jobs = []
    for f in ("work/tr/jobs/movies.json", "work/tr/jobs/seminar.json"):
        if os.path.exists(f): jobs += json.load(open(f, encoding="utf8"))
    by = {}
    for e in jobs:
        if en.get(e["key"]): by.setdefault(e["movie"], []).append((sec(e["start"]), sec(e["end"]), en[e["key"]]))
    for m, lines in sorted(by.items()):
        lines.sort(); ev = []
        for i, (a, b, t) in enumerate(lines):
            b = max(b, a + 1.2)                                   # at least 1.2 s on screen
            if i + 1 < len(lines): b = min(b, lines[i + 1][0] - 0.05)
            ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},Sub,,0,0,0,,{t.replace(chr(10), chr(92) + 'N')}")
        open(os.path.join(out, f"{m}.ass"), "w", encoding="utf8").write(HEAD + "\n".join(ev) + "\n")
        print(m, len(ev))
    # hand-made extras (script/en/movie_extra/<movie>.ass, e.g. the opening's title caption): copied, or their
    # styles and events merged into the generated file of the same movie
    xd = "script/en/movie_extra"
    for f in sorted(os.listdir(xd)) if os.path.isdir(xd) else []:
        x = open(os.path.join(xd, f), encoding="utf8").read(); dst = os.path.join(out, f)
        if f[:-4] not in by: open(dst, "w", encoding="utf8").write(x); print(f[:-4], "extra"); continue
        g = open(dst, encoding="utf8").read(); xl = x.splitlines()
        sty = [l for l in xl if l.startswith("Style:")]; dia = [l for l in xl if l.startswith("Dialogue:")]
        g = lift_speech(g, dia)
        g = g.replace("\n[Events]", "\n" + "\n".join(sty) + "\n\n[Events]", 1).rstrip("\n") + "\n" + "\n".join(dia) + "\n"
        open(dst, "w", encoding="utf8").write(g); print(f[:-4], "extra merged")

def secs(t):
    h, m, s = t.split(":"); return int(h) * 3600 + int(m) * 60 + float(s)

def lift_speech(g, dia):
    """A spoken line on screen together with an added box low in the picture (a caption box of the Seminar
    lectures, drawn as m X0 Y0 l X1 Y0 l X1 Y1 l X0 Y1) is lifted to just above the box, or to the top of the
    picture if that would put it in the middle, so the box never hides it."""
    import re
    boxes = []
    for d in dia:
        f = d.split(",", 9); m = re.search(r"m (-?[\d.]+) (-?[\d.]+) l (-?[\d.]+) -?[\d.]+ l -?[\d.]+ (-?[\d.]+)", f[9])
        if m and float(m.group(4)) > 560: boxes.append((secs(f[1]), secs(f[2]), float(m.group(2))))
    out = []
    for l in g.splitlines():
        if l.startswith("Dialogue:") and ",Sub," in l:
            f = l.split(",", 9); a, b = secs(f[1]), secs(f[2])
            tops = [y for (x, z, y) in boxes if x < b and z > a]
            if tops:
                mv = 720 - (min(tops) - 10)
                f[9] = ("{\\an8}" + f[9]) if mv > 300 else f[9]; f[7] = "30" if mv > 300 else str(int(mv))
                l = ",".join(f)
        out.append(l)
    return "\n".join(out) + "\n"

if __name__ == "__main__":
    main()
