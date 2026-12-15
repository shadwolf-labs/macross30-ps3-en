"""Rename a name everywhere in the English script (script/en/jobs/*.json) and the glossary.
usage: python -X utf8 -I tools/rename.py [--do] OLD=NEW ...   (whole words; without --do only counts)"""
import glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def main():
    do = "--do" in sys.argv; pairs = [a.split("=", 1) for a in sys.argv[1:] if "=" in a]
    for f in sorted(glob.glob(os.path.join(ROOT, "script", "en", "jobs", "*.json"))):
        d = json.load(open(f, encoding="utf-8")); n = 0
        for k, v in list(d.items()):
            if not isinstance(v, str): continue
            for a, b in pairs:
                v2, c = re.subn(r"(?<![A-Za-z])" + re.escape(a) + r"(?![A-Za-z])", b, v); n += c; v = v2
            d[k] = v
        if n:
            print(f"{os.path.basename(f)}: {n}")
            if do: json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
main()
