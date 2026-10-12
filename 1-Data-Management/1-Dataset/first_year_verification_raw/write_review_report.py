"""Write 4-Tables/first_year_review_report.md: the audit of all 536 first_year results.

usage: python3 -I write_review_report.py <repo_root>
"""
import csv, json, os, re, sys
from collections import Counter

root = sys.argv[1]
raw = os.path.join(root, "1-Data-Management/1-Dataset/first_year_verification_raw")
fr = json.load(open(os.path.join(raw, "final_records.json")))
summ = json.load(open(os.path.join(raw, "review_summary.json")))
ov = json.load(open(os.path.join(raw, "overrides.json")))
J = lambda n: json.load(open(os.path.join(raw, n))) if os.path.exists(os.path.join(raw, n)) else {}
rsum, calls = J("resolve_summary.json"), J("judgment_calls.json")
reviews = summ["reviews"]
X = sorted(fr.values(), key=lambda x: (x["state"], x["county"]))


def esc(s, n=None):
    s = (s or "").replace("|", "\\|").replace("\n", " ").strip()
    return s if n is None or len(s) <= n else s[:n].rstrip() + "…"


def links(urls):
    return " ".join(f"[{i + 1}]({u.replace(' ', '%20')})" for i, u in enumerate(urls or []))


def coding(status, year, bound, vera):
    if status == "bounded":
        return f"bounded ≤{bound}"
    if status == "unverified":
        return f"unverified ({vera})"
    return f"{status} {year}"


pre = Counter((x["review_prev_status"] or x["final_status"]) for x in X)
post = Counter(x["final_status"] for x in X)
changed = [x for x in X if x["review_change"]]
L = []
w = L.append
w("# Audit of all `first_year` verification results\n")
w("## Summary\n")
w(f"Every one of the {len(X)} county results was re-audited by an independent reviewer. A proposed change "
  "was applied only if at least 2 of 3 independent judges supported it, each judging from a different "
  "lens: source fidelity, the coding rule, and project identity. Concerns were then sent to a resolution "
  "round, where any proposed change again needed 2 of 3 judges.\n")
w("| Status | Before audit | After audit |\n|---|---:|---:|")
for s in ("corrected", "confirmed", "bounded", "unverified"):
    w(f"| {s} | {pre[s]} | {post[s]} |")
w(f"| **Total** | **{sum(pre.values())}** | **{sum(post.values())}** |\n")
oc = Counter(r["outcome"] for r in reviews.values())
w(f"- **Reviewer outcomes:** {oc['ok']} OK, {oc['change']} change proposals, {oc['concern']} concerns.")
_n_rev_applied = oc["change"] - len(summ.get("rejected", [])) - len(summ.get("manual", []))
_n_rev_final = sum(1 for x in changed if ov[x['fips']].get('round') != 'resolve')
w(f"- **Codings changed by the audit:** {len(changed)}. The review round applied {_n_rev_applied} of its "
  f"{oc['change']} proposals. {_n_rev_applied - _n_rev_final} of these (Santa Barbara CA) was later superseded "
  f"in the resolution round, so {_n_rev_final} stand. The resolution round applied "
  f"{sum(1 for x in changed if ov[x['fips']].get('round') == 'resolve')} more.")
moved = Counter()
for x in changed:
    moved[(x["review_prev_status"], x["final_status"])] += 1
w("- **Transitions:** " + "; ".join(f"{a} → {b}: {n}" for (a, b), n in moved.most_common()) + ".")
if rsum:
    w(f"- **Resolution round:** {len(rsum.get('applied', {}))} changes applied, "
      f"{len(rsum.get('rejected', []))} proposals rejected by judges, {len(calls)} judgment calls kept as coded "
      f"with the alternative recorded, and {len(rsum.get('kept', []))} items resolved as \"keep\".")
src = Counter(r["source_check"] for r in reviews.values())
w(f"- **Source re-check by reviewers:** {src['verified']} verified, {src['partially_verified']} partially "
  f"verified, {src['unreadable']} unreadable, {src['contradicted']} contradicted, "
  f"{src['not_applicable']} not applicable (mostly unverified records).\n")

w("## Data-concept issues found\n")
w("1. **A build bug, fixed.** The 12 counties confirmed in pass 2 had empty evidence fields "
  "(event, quote, sources) in the outputs. Their status and year were correct. This was fixed before "
  "those counties were audited.")
w("2. **Exact years coded from non-approval events.** Several exact years rested on a construction-contract "
  "or bid award, or on a bond *issuance*. Under the rule these prove the approval came no later than that "
  "year, so they are upper bounds. Each was re-examined in the audit and either re-coded as a bound or "
  "kept with the same-year approval documented.")
w("3. **`defeat_before_pass` is not \"defeat before treatment\".** The cleaning script "
  "(`jail_construction_data_cleaning&penal_view.R`) sets it to 1 when **any** passed project follows a "
  "defeated one, not specifically the first passed project, which defines `first_year`. Under the "
  "corrected years:")
dbp = {r["fips"]: r["defeat_before_pass"] for r in csv.DictReader(open(os.path.join(root, "1-Data-Management/1-Dataset/jail_construction_cov_exp_incartrend_2002_2022.csv")))}
rows = []
for x in X:
    D = [int(m) for s in x["tooltip"].split(" | ") if "Defeated" in s for m in re.findall(r"\((\d{4})\)", s)]
    if not D:
        continue
    old = int(dbp.get(x["fips"]) or 0)
    strict = int(any(y < x["final_year"] for y in D))
    tie = any(y == x["final_year"] for y in D)
    if old != strict or tie:
        rows.append((x, D, old, strict, tie))
w(f"   {len(rows)} counties differ between the data's value and a strict \"defeated before the first "
  "approval\" definition, or have a defeat in the same year as the approval:\n")
w("   | County | St | Defeated (Vera years) | `first_year` (approval; Vera's year if bounded/unverified) | `defeat_before_pass` in data | Strict definition (`defeat_before_first_year`) | Note |\n   |---|---|---|---:|---:|---:|---|")
for x, D, old, strict, tie in rows:
    if tie:
        note = "same-year tie: order needs the meeting/election dates"
    elif old > strict and any(y < x["vera_year"] for y in D):
        note = "re-timing: the defeat preceded Vera's year, but the corrected first_year is earlier than the defeat"
    elif old > strict:
        note = "script logic: the defeat came after the first passed project; 1 reflects a later project"
    else:
        note = ""
    sd = "NA (tie)" if (tie and not strict) else strict
    w(f"   | {x['county']} | {x['state']} | {', '.join(map(str, D))} | {x['final_year']} | {old} | {sd} | {note} |")
w("\n   If `defeat_before_pass` is meant as a pre-treatment covariate, recompute it as \"any defeated "
  "proposal dated before `first_year`\". Same-year ties need the actual dates; the review notes record "
  "them where found.")
qv = [x for x in X if any("vera_entry_questionable" in reviews.get(x["fips"], {}).get("issue_types", []) for _ in [0])]
w(f"4. **Vera entries that may not be real projects.** Reviewers questioned whether Vera's entry is "
  f"identifiable in {len(qv)} counties. Typical cases are a \"$0.0M\" or \"Amount unknown\" entry with no "
  "matching project, one facility seemingly listed twice, or a state or city facility attributed to the "
  "county. These are listed below. Consider whether these counties belong in the treated group.\n")

w(f"## All changes made by the audit ({len(changed)})\n")
w("| County | St | Vera | Before | After | Why | Evidence (verbatim, read by reviewer) | Sources | Judges |\n"
  "|---|---|---:|---|---|---|---|---|---:|")
for x in changed:
    o = ov[x["fips"]]
    w(f"| {x['county']} | {x['state']} | {x['vera_year']} | "
      f"{coding(x['review_prev_status'], x['review_prev_year'], x['review_prev_bound'], x['vera_year'])} | "
      f"**{coding(x['final_status'], x['final_year'], x['upper_bound'], x['vera_year'])}** | "
      f"{esc(x['review_rationale'], 280)} | “{esc(x['review_quote'], 220)}” | {links(x['review_urls'])} | "
      f"{x['review_judges']} |")
w("")

rej = summ.get("rejected", []) + summ.get("manual", []) + rsum.get("rejected", [])
if rej:
    w(f"## Proposed changes not applied ({len(rej)})\n")
    w("These proposals did not get 2 of 3 judges, so they were not applied. The current coding is shown in the "
  "evidence log.\n")
    for r in rej:
        x = fr[r["fips"]]
        prop = r.get("proposed") or (r.get("proposed_status"), r.get("proposed_year"), r.get("proposed_bound"))
        votes = r.get("judge_votes") or r.get("votes") or {}
        dis = "; ".join(f"{k}: {esc(v.get('reason'), 160)}" for k, v in votes.items() if not v.get("support"))
        later = (f" (A different change was later applied in the resolution round: now "
                 f"{coding(x['final_status'], x['final_year'], x['upper_bound'], x['vera_year'])}.)"
                 if x.get("review_change") and ov.get(x["fips"], {}).get("round") == "resolve" else "")
        w(f"- **{x['county']}, {x['state']}**: proposed {prop}; not applied. Dissent: {dis}{later}")
    w("")

if calls:
    w(f"## Judgment calls ({len(calls)})\n")
    w("Each of these is coded by the rule, but a reasonable alternative reading gives a different year. Use "
      "the alternative years in a sensitivity analysis.\n")
    w("| County | St | Vera | Coded | Alternative | Alternative reading |\n|---|---|---:|---|---:|---|")
    for f, c in sorted(calls.items(), key=lambda kv: (fr[kv[0]]["state"], fr[kv[0]]["county"])):
        x = fr[f]
        w(f"| {x['county']} | {x['state']} | {x['vera_year']} | "
          f"{coding(x['final_status'], x['final_year'], x['upper_bound'], x['vera_year'])} | "
          f"{c.get('alternative_year') or ''} | {esc(c.get('alternative_reading'), 300)} |")
    w("")

w(f"## Vera entries questioned ({len(qv)})\n")
w("| County | St | Tooltip | Status | Reviewer's reasoning |\n|---|---|---|---|---|")
for x in qv:
    w(f"| {x['county']} | {x['state']} | {esc(x['tooltip'], 120)} | {x['final_status']} | "
      f"{esc(reviews[x['fips']]['rationale'], 300)} |")
w("")

w("## Method\n")
w("- **Review round:** 91 reviewer agents, each auditing 6 counties against a checklist for their "
  "status. Corrected and confirmed records were checked by re-opening the sources, re-applying the rule, "
  "re-matching the project, searching for an earlier approval, and checking order against defeats. Bounded "
  "records were checked for validity and for possible improvement. Unverified records were checked for "
  "missed evidence, given a fresh search, and checked for whether Vera's entry is identifiable. Reviewers "
  "were limited to 2 searches per county and were not allowed to use browser automation.")
w("- **Judges:** each proposed change went to 3 independent judges, one per lens (source fidelity, coding "
  "rule, project identity). A change was applied only with at least 2 of 3 in support.")
_ridx = json.load(open(os.path.join(raw, "resolve", "index.json")))
_cf = {r["fips"] for r in summ["concerns"]}
w(f"- **Resolution round ({len(_ridx)} items):** {sum(1 for f in _ridx.values() if f in _cf)} reviewer concerns "
  "(those with a substantive issue type, or on a county with a coded year or bound), changes with a dissenting "
  "judge, changes the judges rejected, and 3 cross-county consistency cases. Concerns on unverified counties "
  "with no substantive issue, mostly questioned Vera entries, needed no coding decision. Each item went to a "
  "resolver. The resolver chose keep, change or judgment call; any change "
  "again needed 2 of 3 judges.")
w("- **Files:** reviewer, judge and resolver outputs are in `1-Data-Management/1-Dataset/first_year_verification_raw/` "
  "(`review_run*.output`, `resolve_run*.output`, `overrides.json`, `judgment_calls.json`). Every audit "
  "change is recorded in the `review_*` columns of `1-Data-Management/1-Dataset/first_year_verification.csv`. "
  "All reviewers, judges and resolvers were LLM agents (Claude).")
out = os.path.join(root, "4-Tables/first_year_review_report.md")
open(out, "w").write("\n".join(L) + "\n")
print(out, len(L), "lines")
