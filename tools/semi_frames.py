"""One frame per second (640x360 JPEG) of each Seminar lecture movie, from the original disc, to find the Japanese
captions burned into the picture (title cards, info boxes, name plates).
-> work/movies/semi_frames/<movie>/s0000.jpg (s = second).  usage: python -X utf8 tools/semi_frames.py [movie ...]"""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "ps3")]
import iso_extract, pamf_mux, movies
FF = "D:/claude/SubtitleEdit-Windows-x64/SpeechToText/Purfview-Faster-Whisper-XXL/ffmpeg.exe"

def main():
    import build
    out = os.path.join(ROOT, "work", "movies", "semi_frames"); os.makedirs(out, exist_ok=True)
    names = sys.argv[1:] or [f"SEMI{a}_{b}" for a in range(1, 7) for b in range(1, 6)]
    with open(build.ORIG, "rb") as iso:
        files = iso_extract.files(iso)
        for n in names:
            d = os.path.join(out, n)
            if os.path.isdir(d) and os.listdir(d): continue
            os.makedirs(d, exist_ok=True)
            tmp = os.path.join(out, "_" + n + ".PAM"); movies.extract(iso, files, n, tmp)
            es = pamf_mux.parse(tmp)["es"]; os.remove(tmp)
            ext = ".m2v" if pamf_mux.is_mpeg2(es) else ".h264"
            v = os.path.join(out, "_v" + ext); open(v, "wb").write(es)
            subprocess.run([FF, "-v", "error", "-y", "-i", v, "-vf", "fps=1,scale=640:360", "-q:v", "4",
                            os.path.join(d, "s%04d.jpg")], check=True)
            os.remove(v); print(n, len(os.listdir(d)), flush=True)

if __name__ == "__main__":
    main()
