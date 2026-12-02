"""Merge pass-2 results (workflow outputs and/or journals) into pass2_master.json.

pass2_master.json maps fips -> pass-2 research row plus "verdicts": {"exact": {...}, "bound": {...}}.
Rows marked NOT_RESEARCHED are skipped so they can be re-queued (pass2_queue.json lists them).

usage: python3 -I merge_pass2.py <raw_dir> <pass2_run*.output | journal.jsonl ...>
"""
import json, os, sys, glob
from collections import Counter

raw, files = sys.argv[1], sys.argv[2:]
rows, verdicts = {}, {}


def take(val):
    if not isinstance(val, dict):
        return
    for r in val.get("rows") or []:
        n = (r.get("notes") or "").lower()
        if r.get("approved_year") is None and r.get("approved_by_year") is None and (
                "not_researched" in n or "usage limit" in n):
            continue
        rows[r["fips"].zfill(5)] = r
    for v in val.get("verdicts") or []:
        verdicts.setdefault(v["fips"].zfill(5), {})[v.get("kind", "exact")] = v


for f in files:
    if f.endswith(".jsonl"):
        for line in open(f):
            e = json.loads(line)
            take(e.get("result"))
    else:
        res = json.load(open(f))["result"]
        for g in res.get("results") or []:
            take(g)

master = {f: dict(r, verdicts=verdicts.get(f, {})) for f, r in rows.items()}
json.dump(master, open(os.path.join(raw, "pass2_master.json"), "w"), indent=1)

todo = [c for p in sorted(glob.glob(os.path.join(raw, "pass2", "p_*.json"))) for c in json.load(open(p))
        if c["fips"] not in master]
json.dump(todo, open(os.path.join(raw, "pass2_queue.json"), "w"), indent=1)
print("pass2 researched:", len(master), Counter(r["status"] for r in master.values()))
print("verdicts:", Counter((k, v["verdict"]) for r in master.values() for k, v in r["verdicts"].items()))
print("still to research:", len(todo))
