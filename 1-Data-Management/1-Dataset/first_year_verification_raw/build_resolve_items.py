"""Select open audit items for the resolution round and write resolve/q_XXX.json.

Selected:
  1. reviewer concerns with a substantive issue type (any status), and concerns on records that carry a
     coded year/bound (corrected/confirmed/bounded) even if the only issue is "other"/"vera_entry_questionable";
  2. applied review changes where a judge dissented and named an alternative year;
  3. cross-record consistency cases: exact years coded from a contract/bid award or bond issuance
     (rule says those are upper bounds) that the review did not already change.

usage: python3 -I build_resolve_items.py <raw_dir>
"""
import json, os, re, sys, glob

raw = sys.argv[1]
fr = json.load(open(os.path.join(raw, "final_records.json")))
summ = json.load(open(os.path.join(raw, "review_summary.json")))
ov = json.load(open(os.path.join(raw, "overrides.json")))
SUBST = {"not_formal_approval", "earlier_approval_exists", "wrong_project", "source_mismatch",
         "unsupported_confirmation", "date_error", "bound_improvable", "missed_evidence", "defeat_ordering",
         "bound_invalid", "exact_year_found"}
items = {}

for r in summ["concerns"]:
    x = fr[r["fips"]]
    t = set(r["issue_types"])
    if t & SUBST or x["final_status"] in ("corrected", "confirmed", "bounded"):
        items[r["fips"]] = {"why": "reviewer concern", "review": r, "judge_votes": {}}

for f, o in ov.items():
    dissent = {k: v for k, v in o["judge_votes"].items() if not v["support"] and v.get("alternative_year")}
    if dissent:
        items[f] = {"why": "applied change with a dissenting judge naming another year",
                    "review": summ["reviews"].get(f), "judge_votes": o["judge_votes"]}

for kind in ("rejected", "manual"):
    for r in summ[kind]:
        items[r["fips"]] = {"why": f"proposed change {kind} by judges (see judge_votes; dissent may name another year)",
                            "review": r, "judge_votes": r.get("judge_votes", {})}

pat = re.compile(r"contract|bid|issued|issuance|sold|closed", re.I)
for f, x in fr.items():
    if x["final_status"] in ("corrected", "confirmed") and not x.get("review_change") and f not in items:
        ev = x.get("approval_event") or ""
        if pat.search(ev) and not re.search(r"referend|voters|resolution|ordinance|voted|approv|authoriz|adopt", ev, re.I):
            items[f] = {"why": "consistency: exact year appears to rest on a contract/bid award or bond issuance "
                               "(an upper bound under the rule) — decide exact vs bounded",
                        "review": summ["reviews"].get(f), "judge_votes": {}}

out = os.path.join(raw, "resolve")
os.makedirs(out, exist_ok=True)
for p in glob.glob(os.path.join(out, "q_*.json")):
    os.remove(p)
index = {}
for i, (f, it) in enumerate(sorted(items.items(), key=lambda kv: (fr[kv[0]]["state"], fr[kv[0]]["county"]))):
    rec = {k: v for k, v in fr[f].items() if k not in ("shift",)}
    json.dump({"why": it["why"], "record": rec, "review": it["review"], "judge_votes": it["judge_votes"]},
              open(os.path.join(out, f"q_{i:03d}.json"), "w"), indent=1)
    index[i] = f
json.dump(index, open(os.path.join(out, "index.json"), "w"), indent=1)
from collections import Counter
print(len(items), "items", Counter(it["why"].split(":")[0][:40] for it in items.values()))
