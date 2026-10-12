"""Turn review-workflow results into overrides.json (consumed by build_outputs.py) and review_summary.json.

A reviewer's proposed change is APPLIED when >= 2 of the 3 judges (source / rule / project lenses)
support it. If the change is rejected but >= 2 judges name the same alternative year, the record is
listed for manual attention instead of being changed automatically.

usage: python3 -I apply_review.py <raw_dir> <review_run*.output | journal.jsonl ...>
"""
import json, os, sys
from collections import Counter

raw, files = sys.argv[1], sys.argv[2:]
reviews, judgments = {}, {}


def take_group(g):
    if not isinstance(g, dict):
        return
    for r in g.get("reviews") or []:
        reviews[r["fips"].zfill(5)] = r
    for f, lenses in (g.get("judgments") or {}).items():
        judgments.setdefault(f.zfill(5), {}).update({k: v for k, v in lenses.items() if v})


for f in files:
    if f.endswith(".jsonl"):
        # journals hold reviewer outputs ({reviews}); judge outputs are per-agent and carry no fips,
        # so journals alone cannot rebuild judgments — use workflow .output files when available.
        for line in open(f):
            e = json.loads(line)
            if isinstance(e.get("result"), dict) and "reviews" in e["result"]:
                take_group(e["result"])
    else:
        for g in json.load(open(f))["result"].get("results") or []:
            take_group(g)

overrides, manual, rejected, concerns = {}, [], [], []
for f, r in reviews.items():
    if r["outcome"] == "concern":
        concerns.append(r)
    if r["outcome"] != "change":
        continue
    votes = judgments.get(f, {})
    sup = sum(1 for v in votes.values() if v.get("support"))
    r["judge_votes"] = {k: {"support": v.get("support"), "alternative_year": v.get("alternative_year"),
                            "reason": v.get("reason", "")[:600], "quote_read": v.get("quote_read", "")[:400]}
                        for k, v in votes.items()}
    if len(votes) < 3:
        r["apply_note"] = f"only {len(votes)} judge verdicts returned"
    if sup >= 2:
        overrides[f] = {
            "final_status": r["proposed_status"], "final_year": r["proposed_year"],
            "upper_bound": r["proposed_bound"], "evidence_quote": r["evidence_quote"],
            "evidence_urls": r["evidence_urls"], "issue_types": r["issue_types"],
            "rationale": r["rationale"], "judge_support": sup, "judge_votes": r["judge_votes"]}
    else:
        alts = Counter(v.get("alternative_year") for v in votes.values() if v.get("alternative_year"))
        top = alts.most_common(1)
        if top and top[0][1] >= 2:
            r["judges_alternative_year"] = top[0][0]
            manual.append(r)
        else:
            rejected.append(r)

json.dump(overrides, open(os.path.join(raw, "overrides.json"), "w"), indent=1)
json.dump({"reviews": reviews, "manual": manual, "rejected": rejected, "concerns": concerns},
          open(os.path.join(raw, "review_summary.json"), "w"), indent=1)
print("reviewed:", len(reviews), Counter(r["outcome"] for r in reviews.values()))
print("changes applied:", len(overrides), "| rejected by judges:", len(rejected), "| manual:", len(manual))
print("applied by type:", Counter(t for o in overrides.values() for t in o["issue_types"]))
print("concerns by type:", Counter(t for r in concerns for t in r["issue_types"]))
