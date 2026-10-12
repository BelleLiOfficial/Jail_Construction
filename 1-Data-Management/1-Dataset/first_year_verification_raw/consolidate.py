"""Merge all research/verify results collected so far into master.json.

master.json maps fips -> research row plus a "verdict" object (or null) from the
adversarial verifier. Also writes queue.json: counties still needing research and
corrected rows still needing verification.

usage: python3 -I consolidate.py <raw_dir> [journal.jsonl ...]
"""
import json, os, sys, glob

raw = sys.argv[1]
journals = sys.argv[2:]
rows, verdicts = {}, {}


def add_rows(rs):
    for r in rs or []:
        n = r.get("notes", "").lower()
        if r.get("approved_year") is None and (
                "not_researched" in n or "not researched" in n or "search budget" in n
                or "usage limit" in n or "web search budget" in n):
            continue  # never actually researched (search cap hit)
        rows[r["fips"].zfill(5)] = r


def add_verdicts(vs):
    for v in vs or []:
        verdicts[v["fips"].zfill(5)] = v


add_rows(json.load(open(os.path.join(raw, "partial_run1.json"))).values())
for f in sorted(glob.glob(os.path.join(raw, "run*.output"))):
    res = json.load(open(f))["result"]
    for g in res.get("results") or []:
        if g:
            add_rows(g.get("rows"))
            add_verdicts(g.get("verdicts"))
    add_verdicts(res.get("prior_verdicts"))
for j in journals:
    for line in open(j):
        e = json.loads(line)
        val = e.get("result")
        if not isinstance(val, dict):
            continue
        add_rows(val.get("rows"))
        add_verdicts(val.get("verdicts"))

master = {f: dict(r, verdict=verdicts.get(f)) for f, r in rows.items()}
json.dump(master, open(os.path.join(raw, "master.json"), "w"), indent=1)

allc = [c for b in json.load(open(os.path.join(raw, "batches.json"))) for c in b]
by_fips = {c["fips"]: c for c in allc}
research = [c for c in allc if c["fips"] not in master]
verify = [dict(r, tooltip=by_fips[f]["tooltip"]) for f, r in master.items()
          if r["status"] == "corrected" and not r["verdict"]]
json.dump({"research": research, "verify": verify}, open(os.path.join(raw, "queue.json"), "w"))

from collections import Counter
print("researched:", len(master), Counter(r["status"] for r in master.values()))
print("verdicts:", Counter(r["verdict"]["verdict"] for r in master.values() if r["verdict"]))
print("queue: research", len(research), "verify", len(verify))
