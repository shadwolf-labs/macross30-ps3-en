"""Split the Japanese script (work/script_ja) into translation jobs.
usage: python -X utf8 -I tools/trjobs.py        -> work/tr/jobs/<job>.json  (input for one translator)
Each job: list of {"key", "speaker" (name), "ja"} - unique lines only (repeats get the same English at build time).
The translator writes script/en/jobs/<job>.json = {key: English}; build.py sorts keys into tables.
       python -X utf8 -I tools/trjobs.py status -> which jobs have output and how many lines are missing"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SJ = os.path.join(ROOT, "work", "script_ja"); JOBS = os.path.join(ROOT, "work", "tr", "jobs")
SPEAKERS = {
    "po_rio": "Rion Sakaki", "po_ais": "Aisha Blanchette", "po_min": "Mina Forte", "po_rod": "Rod Baltmer",
    "po_mei": "May Leeron", "po_gns": "Guinness Mordler", "po_uso": "Ushio Todo",
    "ps_hik": "Hikaru Ichijyo", "ps_lyn": "Lynn Minmay", "ps_mis": "Misa Hayase",
    "pp_ism": "Isamu Dyson", "pp_myu": "Myung Fang Lone", "px_gld": "Guld Goa Bowman", "px_sra": "Sharon Apple",
    "p7_gam": "Gamlin Kizaki", "p7_max": "Max (Maximilian Jenius)", "p7_mil": "Milia Jenius",
    "p7_mln": "Mylene Jenius", "p7_nkb": "Basara Nekki",
    "pa_mao": "Mao Nome", "pa_sar": "Sara Nome", "pa_sin": "Shin Kudo", "ph_ddi": "D.D. Ivanov",
    "ph_nor": "Nora Polyansky",
    "pf_alt": "Alto Saotome", "pf_jef": "Jeffrey Wilder", "pf_klm": "Klan Klang (Micronized, small)",
    "pf_kln": "Klan Klang (Zentradi size)", "pf_luk": "Luca Angeloni", "pf_mcl": "Michel (Michael Blanc)",
    "pf_ozm": "Ozma Lee", "pf_rnk": "Ranka Lee", "pf_she": "Sheryl Nome",
    "py_blr": "Brera Sterne", "py_gra": "Grace O'Connor", "pz_qmj": "Quamzin",
}
def speaker(code):
    if not code: return None
    if code in SPEAKERS: return SPEAKERS[code]
    return "generic voice " + code + " (pk_bm/pk_bw = bandit man/woman?, pk_hv* = hunter?, pk_bz* = Zentradi?, " \
           "pk_cz* = citizen?, pk_mlt = Meltran?: judge from the lines)"

# (table, number of parts)
SPLIT = [("scenariotext", 10), ("battletext", 5), ("item", 2), ("dictionary", 1), ("qboard", 1),
         ("mainquest+subquesttext", 1), ("systemtext+guide+movie+town+vanquishrace", 1), ("eboot", 3)]

def load(t):
    return [e for e in json.load(open(os.path.join(SJ, t + ".json"), encoding="utf-8")) if "dup_of" not in e]

def jobs():
    for name, parts in SPLIT:
        es = []
        for t in name.split("+"):
            es += [dict(table=t, key=e["key"], speaker=speaker(e["speaker"]), ja=e["ja"], **({"max_bytes": e["bytes"]} if "bytes" in e else {})) for e in load(t)]
        for p in range(parts):
            part = es[len(es) * p // parts: len(es) * (p + 1) // parts]
            yield f"{name.split('+')[0]}_{p + 1:02d}" if parts > 1 else name.split("+")[0], part

def out_path(job):
    return os.path.join(ROOT, "script", "en", "jobs", job + ".json")

def main():
    os.makedirs(JOBS, exist_ok=True)
    for job, es in jobs():
        if len(sys.argv) > 1 and sys.argv[1] == "status":
            p = out_path(job)
            got = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
            miss = sum(1 for e in es if e["key"] not in got)
            print(f"{job:24} {len(es):5} lines  {'missing ' + str(miss) if miss else 'done'}")
            continue
        json.dump(es, open(os.path.join(JOBS, job + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(job, len(es), sum(len(e["ja"]) for e in es))

if __name__ == "__main__":
    main()
