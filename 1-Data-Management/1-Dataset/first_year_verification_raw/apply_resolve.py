"""Merge resolution-round outcomes into overrides.json and write judgment_calls.json / resolve_summary.json.

Run AFTER apply_review.py (which rewrites overrides.json from the review round).
  change + >= 2 of 3 judges -> override (replaces any review override for that county)
  change + < 2 judges       -> no change; listed as "change_rejected"
  judgment_call             -> no change; listed in judgment_calls.json with the alternative year
  keep                      -> no change (a review override, if any, stands)

usage: python3 -I apply_resolve.py <raw_dir> <resolve_run*.output ...>
"""
import json, os, sys
from collections import Counter

raw, files = sys.argv[1], sys.argv[2:]
index = json.load(open(os.path.join(raw, "resolve", "index.json")))
ov = json.load(open(os.path.join(raw, "overrides.json")))
res = {}
for f in files:
    for g in json.load(open(f))["result"].get("results") or []:
        if g and g.get("resolution"):
            res[index[str(g["item"])]] = g

applied, rejected, calls, kept = {}, [], {}, []
for fips, g in res.items():
    r, votes = g["resolution"], {k: v for k, v in (g.get("votes") or {}).items() if v}
    item = json.load(open(os.path.join(raw, "resolve", f"q_{int(g['item']):03d}.json")))
    base = {"fips": fips, "why": item["why"], "disposition": r["disposition"], "rationale": r["rationale"],
            "evidence_quote": r["evidence_quote"], "evidence_urls": r["evidence_urls"],
            "votes": {k: {"support": v["support"], "alternative_year": v.get("alternative_year"),
                          "reason": v["reason"][:600]} for k, v in votes.items()}}
    if r["disposition"] == "change":
        sup = sum(1 for v in votes.values() if v["support"])
        if sup >= 2:
            ov[fips] = {"final_status": r["proposed_status"], "final_year": r["proposed_year"],
                        "upper_bound": r["proposed_bound"], "evidence_quote": r["evidence_quote"],
                        "evidence_urls": r["evidence_urls"], "issue_types": ["resolution:" + item["why"][:60]],
                        "rationale": r["rationale"], "judge_support": sup, "judge_votes": base["votes"],
                        "round": "resolve"}
            applied[fips] = dict(base, support=sup, proposed=(r["proposed_status"], r["proposed_year"], r["proposed_bound"]))
        else:
            rejected.append(dict(base, support=sup, proposed=(r["proposed_status"], r["proposed_year"], r["proposed_bound"])))
    elif r["disposition"] == "judgment_call":
        calls[fips] = dict(base, alternative_year=r["alternative_year"], alternative_reading=r["alternative_reading"])
    else:
        kept.append(base)

json.dump(ov, open(os.path.join(raw, "overrides.json"), "w"), indent=1)
json.dump(calls, open(os.path.join(raw, "judgment_calls.json"), "w"), indent=1)
json.dump({"applied": applied, "rejected": rejected, "kept": kept}, open(os.path.join(raw, "resolve_summary.json"), "w"), indent=1)
print("resolved:", len(res), "of", len(index), Counter(g["resolution"]["disposition"] for g in res.values()))
print("changes applied:", len(applied), "| change rejected by judges:", len(rejected), "| judgment calls:", len(calls))
print("applied to:", Counter(v["proposed"][0] for v in applied.values()))
