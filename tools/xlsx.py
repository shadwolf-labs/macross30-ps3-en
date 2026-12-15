"""Whole script as a spreadsheet: script/M30_script.xlsx (one sheet per table: key, speaker, Japanese, English,
note, repeats). Built from work/script_ja + script/en/jobs. usage: python -X utf8 tools/xlsx.py"""
import glob, json, os, sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); import trjobs

def main():
    en, notes = {}, {}
    for f in glob.glob(os.path.join(ROOT, "script", "en", "jobs", "*.json")):
        d = json.load(open(f, encoding="utf-8")); notes.update(d.pop("_notes", {})); en.update(d)
    wb = Workbook(); wb.remove(wb.active); done = total = 0
    for f in sorted(glob.glob(os.path.join(ROOT, "work", "script_ja", "*.json"))):
        t = os.path.basename(f)[:-5]; es = json.load(open(f, encoding="utf-8"))
        ws = wb.create_sheet(t[:31]); ws.append(["key", "speaker", "Japanese", "English", "note", "same as"])
        for c in ws[1]: c.font = Font(bold=True)
        for e in es:
            k = e.get("dup_of") or e["key"]; v = en.get(k, "")
            total += 1; done += bool(v)
            ws.append([e["key"], trjobs.speaker(e["speaker"]) or "", e["ja"].replace("\\n", "\n"),
                       v.replace("\\n", "\n"), notes.get(e["key"], ""), e.get("dup_of", "")])
        for col, w in zip("ABCDEF", (28, 18, 60, 60, 30, 24)): ws.column_dimensions[col].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "A2"
    # extra sheets: on-screen strings of the Lua scripts, movie subtitles (speech recognition + translation)
    lua = os.path.join(ROOT, "script", "en", "lua.json")
    if os.path.exists(lua):
        d = json.load(open(lua, encoding="utf-8")); ws = wb.create_sheet("lua")
        ws.append(["Japanese (in the scripts)", "English"])
        for k, v in d.items():
            if not k.startswith("_"): ws.append([k.replace("\\n", "\n"), v.replace("\\n", "\n")]); total += 1; done += 1
        ws.column_dimensions["A"].width = 50; ws.column_dimensions["B"].width = 50
    for sheet, ens, jb in (("movies", ["movies.json"], "movies.json"), ("seminar", ["seminar_1.json", "seminar_2.json"], "seminar.json")):
      d = {}
      for f in ens:
        f = os.path.join(ROOT, "script", "en", f)
        if os.path.exists(f):
            x = json.load(open(f, encoding="utf-8"))
            for kk in ("_ja_fix", "_notes"): d.setdefault(kk, {}).update(x.pop(kk, {}))
            d.update(x)
      jobs = os.path.join(ROOT, "work", "tr", "jobs", jb)
      if d and os.path.exists(jobs):
        fix = d.get("_ja_fix", {}); mn = d.get("_notes", {})
        ws = wb.create_sheet(sheet); ws.append(["key", "movie", "start", "end", "Japanese (heard)", "English", "note"])
        for e in json.load(open(jobs, encoding="utf-8")):
            v = d.get(e["key"], "") if isinstance(d.get(e["key"], ""), str) else ""; total += 1; done += 1
            ws.append([e["key"], e["movie"], e["start"], e["end"], fix.get(e["key"], e["ja"]), v.replace("\n", "\n"),
                       mn.get(e["key"], "" if v else "(not subtitled: song, noise or unclear)")])
        for col, w in zip("ABCDEFG", (14, 8, 13, 13, 60, 60, 40)): ws.column_dimensions[col].width = w
    os.makedirs(os.path.join(ROOT, "script"), exist_ok=True)
    wb.save(os.path.join(ROOT, "script", "M30_script.xlsx")); print(f"{done}/{total} lines in English")

if __name__ == "__main__":
    main()
