"""Burn the English subtitles (work/movies/subs/<movie>.ass, from tools/movie_ass.py) into the game's movies:
original PAMF from the disc -> work/movies/burn/<movie>.PAM (same size as the original, so build.py writes it over
the original file). Full quality (DECISIONS 15). One movie at a time; movies already burned are skipped (delete the
.PAM to redo one).  usage: python -X utf8 -I tools/movies.py [movie ...]"""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "ps3")]
import iso_extract, pamf_burn
MOVIE = "PS3_GAME/USRDIR/DATA/MOVIE/"
# scrolling pictures laid over a movie before its subtitles: (png, x, y per frame n)
import roll320
OVERLAYS = {"320": (os.path.join(roll320.D, "roll_en.png"), str(roll320.X0), f"-{roll320.SPEED}*n")}

def extract(iso, files, name, out):
    (lba, size), *more = files[MOVIE + name + ".PAM"]; assert not more
    with open(out, "wb") as o:
        iso.seek(lba * 2048); left = size
        while left: b = iso.read(min(left, 1 << 24)); o.write(b); left -= len(b)

def main():
    import build
    subs = os.path.join(ROOT, "work", "movies", "subs"); outd = os.path.join(ROOT, "work", "movies", "burn")
    pamd = os.path.join(ROOT, "work", "movies", "pam"); os.makedirs(outd, exist_ok=True)
    names = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(subs) if f.endswith(".ass"))
    with open(build.ORIG, "rb") as iso:
        files = iso_extract.files(iso)
        for n in names:
            out = os.path.join(outd, n + ".PAM")
            if os.path.exists(out): continue
            src = os.path.join(pamd, n + ".PAM"); tmp = None
            if not os.path.exists(src):
                tmp = src = os.path.join(outd, "_orig_" + n + ".PAM"); extract(iso, files, n, src)
            t = time.time()
            pamf_burn.burn(src, os.path.join(subs, n + ".ass"), out + ".part", os.path.join(outd, "_work"),
                           overlay=OVERLAYS.get(n))
            assert os.path.getsize(out + ".part") == os.path.getsize(src), n
            os.replace(out + ".part", out)
            if tmp: os.remove(tmp)
            print(f"{n}: done in {time.time() - t:.0f} s", flush=True)

if __name__ == "__main__":
    main()
