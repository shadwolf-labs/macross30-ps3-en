"""Check sheets for the Seminar caption boxes: for every caption, the original movie with the finished subtitle
file (work/movies/subs/<movie>.ass: speech + caption boxes) at the caption's first frame + 6 (fade-in covered?),
middle and last frame - 3 -> work/movies/semi_caps_check/sheet_<movie>.png (one row per caption).
usage: python -X utf8 tools/semi_caps_sheet.py [movie ...]"""
import glob, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "ps3")]
import build, iso_extract, movies, pamf_mux
FF = "D:/claude/SubtitleEdit-Windows-x64/SpeechToText/Purfview-Faster-Whisper-XXL/ffmpeg.exe"
CK = os.path.join(ROOT, "work", "movies", "semi_caps_check")

def main():
    names = sys.argv[1:] or sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(CK, "SEMI*.txt")))
    with open(build.ORIG, "rb") as iso:
        files = iso_extract.files(iso)
        for m in names:
            fr = []
            for l in open(os.path.join(CK, m + ".txt"), encoding="utf-8"):
                g = re.search(r"frames (\d+)-(\d+)", l)
                if g: a, b = int(g[1]), int(g[2]); fr += [a + 6, (a + b) // 2, b - 3]
            if not fr: continue
            tmp = os.path.join(CK, "_s"); movies.extract(iso, files, m, tmp + ".PAM")
            es = pamf_mux.parse(tmp + ".PAM")["es"]; os.remove(tmp + ".PAM")
            v = tmp + (".m2v" if pamf_mux.is_mpeg2(es) else ".h264"); open(v, "wb").write(es)
            sel = "+".join(f"eq(n\\,{f})" for f in sorted(set(fr)))
            ass = os.path.join("work", "movies", "subs", m + ".ass").replace("\\", "/")
            rows = (len(sorted(set(fr))) + 2) // 3
            subprocess.run([FF, "-v", "error", "-y", "-i", v, "-vf",
                            f"select='{sel}',subtitles={ass}:original_size=1280x720,scale=427:240,tile=3x{rows}",
                            "-frames:v", "1", os.path.join(CK, f"sheet_{m}.png")], check=True, cwd=ROOT)
            os.remove(v); print(m, len(fr) // 3, flush=True)

if __name__ == "__main__":
    main()
