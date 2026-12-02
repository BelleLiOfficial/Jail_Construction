"""Write 4-Tables/first_year_final_report.md — the summary report for collaborators.

All numbers are computed from final_records.json, the audit summaries and the corrected panels.
usage: python3 -I write_final_report.py <repo_root>
"""
import csv, json, os, sys
from collections import Counter
from statistics import median

root = sys.argv[1]
DS = os.path.join(root, "1-Data-Management/1-Dataset")
raw = os.path.join(DS, "first_year_verification_raw")
J = lambda n: json.load(open(os.path.join(raw, n)))
fr, summ, rsum, ov = J("final_records.json"), J("review_summary.json"), J("resolve_summary.json"), J("overrides.json")
ridx = J("resolve/index.json")
panel = {}
for r in csv.DictReader(open(os.path.join(DS, "jail_construction_cov_exp_2002_2022_first_year_corrected.csv"))):
    panel.setdefault(r["fips"], r)
vera = list(csv.DictReader(open(os.path.join(DS, "vera_jail_data.csv"), encoding="utf-8-sig")))
n_vera_passed = sum(1 for r in vera if r["status"] == "Passed")

X = sorted(fr.values(), key=lambda x: (x["state"], x["county"]))
N = len(X)
by = lambda s: [x for x in X if x["final_status"] == s]
corr, conf, bnd, unv = by("corrected"), by("confirmed"), by("bounded"), by("unverified")
coded = corr + conf + bnd
late = sum(1 for x in corr if x["shift"] < 0) + len(bnd)
shifts = sorted(x["shift"] for x in corr)
gaps = sorted(x["vera_year"] - x["upper_bound"] for x in bnd)
pre = [x for x in X if x["pre2002"]]
pre_b = [x for x in bnd if x["upper_bound"] < 2002]
q = lambda v, p: v[int(p * (len(v) - 1))]
pct = lambda a, b: f"{100 * a / b:.0f}%"
reviews = summ["reviews"]
oc = Counter(r["outcome"] for r in reviews.values())
supp = Counter(o["judge_support"] for o in ov.values())
by_audit = [x for x in coded if x["pass_"] == "audit"]
by_verifier = [x for x in coded if x["pass_"] != "audit" and (x["verdict"] or x["bound_verdict"])]
by_research_only = [x for x in coded if x["pass_"] != "audit" and not (x["verdict"] or x["bound_verdict"])]
rd = Counter(x["evidence_readability"] for x in coded)
weak = [x for x in coded if x["evidence_readability"] in ("snippet_only", "mixed")]
weak_pre = [x for x in weak if x["approved_pre2002_any"]]
n_subst = sum(1 for r in summ["concerns"] if set(r["issue_types"]) & {"not_formal_approval", "earlier_approval_exists",
              "wrong_project", "source_mismatch", "unsupported_confirmation", "date_error", "bound_improvable",
              "missed_evidence", "defeat_ordering", "bound_invalid", "exact_year_found"} and r["fips"] in set(ridx.values()))

calls = [x for x in X if x.get("audit_resolution") == "judgment_call"]
calls_panel = [x for x in calls if x["final_status"] in ("corrected", "confirmed")]
calls_out = [x for x in calls if x not in calls_panel]
qv = [x for x in X if x["vera_entry_questioned"]]
src = Counter(x["audit_review_source_check"] for x in coded)
unread = [x for x in coded if x["audit_review_source_check"] == "unreadable"]
n_items = len(ridx)
n_concern_items = sum(1 for f in ridx.values() if f in {r["fips"] for r in summ["concerns"]})
not_applied = len(summ.get("rejected", [])) + len(summ.get("manual", [])) + len(rsum.get("rejected", []))
n_review_props = oc["change"]
n_resolve_props = sum(1 for g in [*rsum.get("applied", {}).values(), *rsum.get("rejected", [])])
woodbury = [x for x in corr if x["shift"] > 0]


def cohort(col, proj):
    c = Counter()
    for x in X:
        if x["first_project"] != proj:
            continue
        y = x[col]
        c["<=2002" if y <= 2002 else ("2003" if y == 2003 else "later")] += 1
    return c


dbp_rows = [x for x in X if panel[x["fips"]]["defeat_before_pass"] == "1"
            and panel[x["fips"]]["defeat_before_first_year"] in ("0", "")]
dbp_logic = [x for x in dbp_rows if not any(
    int(y) < x["vera_year"] for s in x["tooltip"].split(" | ") if "Defeated" in s
    for y in __import__("re").findall(r"\((\d{4})\)", s))]
dbp_retime = [x for x in dbp_rows if x not in dbp_logic]
nm = lambda L: ", ".join(f"{x['county'].replace(' County', '').replace(' Parish', '')} {x['state']}"
                         + (" (same-year tie)" if panel[x['fips']]['defeat_before_first_year'] == "" else "")
                         for x in L)

L = []
w = L.append
w("# Re-coding `first_year` as the year each jail project was first formally approved: final report\n")
w(f"*Scope: the {N} treated counties in the 2002–2022 analysis panel. These are the panel counties with a passed "
  f"jail project in Vera Institute's data, which lists {n_vera_passed:,} counties with a passed project overall. "
  "The detailed evidence is in `4-Tables/first_year_verification_report.md`, and the audit in "
  "`4-Tables/first_year_review_report.md`.*\n")
w("> **Provenance.** The research, verification, review, judging and resolution were all done by LLM agents "
  f"(Claude, via Claude Code) with web access. Every coded year cites a source URL and a quote. For "
  f"{rd['read']} of the {len(coded)} coded counties an agent read the dated source itself. For {rd['mixed']} it "
  f"was only partly read, and for {rd['snippet_only']} the date was seen only in search-engine snippets "
  f"(`first_year_evidence`). The orchestrating assistant (also Claude) tried to spot-check sources for 10 "
  f"counties and opened 9 (`1-Data-Management/1-Dataset/first_year_verification_raw/spot_checks.md`). **No "
  f"human has yet reviewed individual codings.** The judgment calls and flagged cases below are the best "
  f"place to start.\n")

w("## Bottom line\n")
w(f"- The original `first_year` is the year printed in Vera's tooltip for each county's first passed jail project. "
  f"Where it could be checked, that year was often the completion, financing or construction year rather than "
  f"the decision. **In {late} of the {len(coded)} counties with accepted dated evidence ({pct(late, len(coded))}), "
  f"the project was approved before Vera's year.**")
w(f"- `first_year` now holds the **first formal approval year** for {len(corr)} counties (corrected) and is "
  f"confirmed for {len(conf)}. For {len(bnd)} more counties, approval is proven to have happened no later than "
  f"an earlier year (`first_year_upper_bound`), and `first_year` keeps Vera's year. For {len(unv)} counties "
  f"({pct(len(unv), N)}) no accepted dated evidence was found, and Vera's year is kept.")
w(f"- Corrected years move a median of **{-median(shifts):.0f} years earlier** (interquartile range "
  f"{-q(shifts, .75):.0f}–{-q(shifts, .25):.0f} years; range {shifts[0]} to +{shifts[-1]}). **{len(pre) + len(pre_b)} "
  f"counties were approved before 2002**: {len(pre)} with an exact year and {len(pre_b)} with a proven bound "
  f"(`approved_pre2002_any`). They are already treated when the panel starts.")
w(f"- **How each coding was accepted:**")
w(f"  - {len(by_verifier)} corrections and bounds by an independent verifier agent;")
w(f"  - {len(by_research_only)} confirmations (Vera's year matched) from the research agent alone, with no "
  f"separate verifier;")
w(f"  - {len(by_audit)} codings set during the audit, by at least 2 of 3 judge agents.")
w(f"  All {N} results were then re-audited by a reviewer agent, and every proposed change went to a 3-judge vote.")
w("- **Decisions needed:** the counties approved before 2002, the bounded and unverified counties, the questioned "
  "Vera entries, and `defeat_before_pass` (see [Data issues](#data-issues-that-need-a-decision)).\n")

w("## What changed in the data\n")
w("Two new files in `1-Data-Management/1-Dataset/`, one corrected copy of each analysis panel. The source panels "
  "are unchanged.\n")
w("- `jail_construction_cov_exp_2002_2022_first_year_corrected.csv`: corrected copy of the panel read by "
  "`2-Analysis/DiD_exp_analysis.R`, `2-Analysis/negative_control_evaluation.R` and "
  "`2-Analysis/expenditure_summary_generation.R`. Of those, only `DiD_exp_analysis.R` uses `first_year`.")
w("- `jail_construction_cov_exp_incartrend_2002_2022_first_year_corrected.csv`: the panel with jail population "
  "and capacity, read by `2-Analysis/DID_sanity_check.R`.\n")
w("Each has 13,666 rows with the same county-year keys as its source. The only existing column that changed is "
  "`first_year`. Ten columns were added after it. All of them are blank for the 122 control counties, which "
  "have no passed project.\n")
w("| Column | Meaning |\n|---|---|")
w("| `first_year` | **Changed.** The first formal approval year when `first_year_status` is corrected; otherwise Vera's year. |")
w("| `first_year_vera` | The original value: Vera's tooltip year. |")
w("| `first_year_status` | `corrected`: exact approval year found, different from Vera. `confirmed`: approval year equals Vera's. `bounded`: exact year unknown, but approval is proven no later than `first_year_upper_bound`. `unverified`: no accepted dated evidence. |")
w("| `first_year_confidence` | Corrected and confirmed only. For years from the research passes, this is the research agent's own rating (high/medium/low). For years set by the audit: high = 3 of 3 judges, medium = 2 of 3. |")
w("| `first_year_pre2002` | 1 if `first_year` < 2002 (an exact year). |")
w("| `first_year_upper_bound` | Bounded only. Approval happened in this year or earlier. It is always earlier than `first_year`. |")
w("| `approved_pre2002_any` | 1 if the approval is known to come before 2002, from an exact year or a bound: "
  f"{len(pre) + len(pre_b)} counties. |")
w(f"| `first_year_alternative` | Corrected and confirmed judgment calls only ({len(calls_panel)} counties): the year a reasonable alternative reading of the evidence gives. The other {len(calls_out)} judgment calls, on bounded or unverified counties, are in the evidence log's `audit_alternative_year`. |")
w(f"| `first_year_evidence` | Coded counties only. `read`: an agent read a source that dates the final year or bound. `mixed`: the project was read, but the date came partly from snippets. `snippet_only`: the date was seen only in search-engine snippets or summaries ({rd['read']} / {rd['mixed']} / {rd['snippet_only']} counties). |")
w(f"| `vera_entry_questioned` | 1 if the audit questioned whether Vera's entry is an identifiable county project ({len(qv)} counties). |")
w("| `defeat_before_first_year` | 1 if a defeated proposal in Vera's tooltip is dated before `first_year`. NA if none is before it but one is in the same year (order unknown). Otherwise 0: no defeat, or defeats only after `first_year`. For bounded and unverified counties, `first_year` is Vera's year. |\n")
w("**Evidence log:** `1-Data-Management/1-Dataset/first_year_verification.csv` has one row per county. "
  "`final_event`, `final_quote` and `final_urls` hold the evidence for the final coding; `final_evidence_source` "
  "says which stage set it. The other columns keep the full trail, and for counties the audit changed they "
  "describe superseded claims: research (`approval_*`, `evidence_quote`, `source_urls`), verifier "
  "(`verifier_*`), upper bound (`bound_*`), and audit (`review_*`, `audit_*`).\n")

w("## Definition and scope\n")
w("**First formal approval** is the earliest year a governing body or the voters formally approved a proposal to "
  "build the jail project. It can be:\n")
w("- a commission or board vote or resolution approving the project, including a CEQA project approval;")
w("- a bond, sales-tax or millage referendum that passed, or adoption of a dedicated jail tax;")
w("- approval of financing: a bond resolution, or lease-revenue or COP financing;")
w("- a vote to apply for a state construction grant with a county match.\n")
w("An approved earlier version of the same facility, later re-scoped, counts. These do **not** count: needs "
  "assessments, officials' statements, hiring an architect, site purchase alone, groundbreaking, opening, and "
  "defeated votes. An approval after 2022 cannot be the first approval, because Vera already lists the project "
  "as passed.\n")
w("**Upper bounds** come from evidence that the project had *already* been approved by a given year: bond "
  "issuance, a construction or construction-manager contract, construction under way, budget adoption, or "
  "explicit \"voter-approved\" wording. A few rest only on completion or opening dates, which makes them weak bounds.\n")
w("**Scope limits:**\n")
w("- Only the passed entry that defined the original `first_year` was re-dated. Later passed entries in the "
  "same county were not researched, so `first_project` is unchanged.")
w("- The 122 control counties (pending or defeated only) were not researched. Under approval-based timing, some "
  "\"pending\" projects may already have had a formal approval.\n")

w("## Method\n")
w("1. **Pass 1.** Research agents (about 5 counties each, 3–4 web searches per county) searched local news, "
  "minutes, and referendum and bond records. A separate verifier agent re-checked every claimed correction.")
w("2. **Pass 2.** Every county still unverified was re-researched: 4 counties per agent, up to 6 searches each, "
  "starting from the pass-1 leads. Agents used state auditor and comptroller reports, bond disclosures, CEQA "
  "records, archived minutes and election results, and recorded proven upper bounds. In both passes a verifier "
  "checked every claimed correction and every bound. Confirmations, where the approval year equals Vera's, "
  "were not sent to a verifier.")
w(f"3. **Audit.** One reviewer agent re-audited each of the {N} results. It re-opened the sources, re-applied "
  f"the rule, re-matched the project, searched for earlier approvals, and checked the order against defeats. "
  f"Outcomes: {oc['ok']} OK, {oc['change']} change proposals and {oc['concern']} concerns. Each proposed change "
  f"went to 3 judge agents, one each for source fidelity, the coding rule and project identity, and was applied "
  f"only with at least 2 of 3. A resolution round then took {n_items} items:")
w(f"   - {n_concern_items} concerns: {n_subst} with a substantive issue, plus {n_concern_items - n_subst} on "
  f"counties with a coded year or bound;")
w("   - the disputed or rejected changes;")
w("   - 3 cross-county consistency cases.")
w(f"\n   The other {oc['concern'] - n_concern_items} concerns, mostly questioned Vera entries on unverified "
  f"counties, needed no coding decision. A single resolver agent decided keep or judgment call; any change again needed 2 of 3 "
  f"judges.")
w(f"4. **Audit outcome.** {len(ov)} codings were changed: {supp.get(3, 0)} with 3 of 3 judges and "
  f"{supp.get(2, 0)} with 2 of 3. {not_applied} proposals did not get 2 of 3 and were not applied. One of them "
  "was Butte CA, which the resolution round later re-coded to 2013 on new evidence.")
w("5. **Spot checks.** The orchestrating assistant tried 10 counties and opened the cited sources for 9. "
  "Eight matched as coded. Solano CA matched its pre-audit year, which the audit then moved earlier on newer "
  "evidence. Sherburne MN's archived source could not be opened. Details are in "
  "`1-Data-Management/1-Dataset/first_year_verification_raw/spot_checks.md`.")
w(f"6. **Evidence-readability check.** Agents re-read every coded county's evidence trail, without web access, "
  f"and classified whether the dated source behind the final year or bound had actually been read. The result "
  f"is the `first_year_evidence` column.\n")

w("## Results\n")
w("| Status | Counties | Share |\n|---|---:|---:|")
for s, v in (("corrected", corr), ("confirmed", conf), ("bounded", bnd), ("unverified", unv)):
    w(f"| {s} | {len(v)} | {pct(len(v), N)} |")
w(f"| **Total** | **{N}** | |\n")
sh = Counter(shifts)
w("**Shift of corrected years** (approval year minus Vera year): " +
  ", ".join(f"{k:+d}: {sh[k]}" for k in sorted(sh)) + ".\n")
if woodbury:
    x = woodbury[0]
    w(f"The single positive shift is {x['county']}, {x['state']} ({x['vera_year']} → {x['final_year']}). Vera's "
      f"{x['vera_year']} matches an architect design agreement, which the rule excludes. The first project vote "
      f"found was a contract award with financing in {x['final_year']}. It is a judgment call, with alternative "
      f"{x.get('audit_alternative_year') or x['vera_year']}.\n")
w(f"**Upper bounds** sit {gaps[0]}–{gaps[-1]} years before Vera's year (median {median(gaps):.0f}). "
  f"{len(pre_b)} bounds are before 2002.\n")
w("**Coverage is uneven by Vera year.** Early projects are harder to date, because local records from around "
  "2000 are rarely online:\n")
w("| Vera year | Counties | With accepted dated evidence | Corrected | Median shift (corrected) | Unverified |\n|---|---:|---:|---:|---:|---:|")
for a, b in ((2002, 2006), (2007, 2011), (2012, 2016), (2017, 2022)):
    G = [x for x in X if a <= x["vera_year"] <= b]
    gc = [x["shift"] for x in G if x["final_status"] == "corrected"]
    w(f"| {a}–{b} | {len(G)} | {pct(sum(1 for x in G if x['final_status'] != 'unverified'), len(G))} | "
      f"{len(gc)} | {median(gc):+.0f} | {sum(1 for x in G if x['final_status'] == 'unverified')} |")
w("")
w("| Project type | Corrected | Confirmed | Bounded | Unverified |\n|---|---:|---:|---:|---:|")
for t in ("New Jail", "Jail Expansion"):
    c = Counter(x["final_status"] for x in X if x["first_project"] == t)
    w(f"| {t} | {c['corrected']} | {c['confirmed']} | {c['bounded']} | {c['unverified']} |")
w("")

w("## Reliability and limitations\n")
w(f"- **Evidence standard.** The rule is that an exact year needs a dated source that an agent read. Several "
  f"years resting only on snippets or unreadable pages were downgraded in the audit; Etowah AL is one. This was "
  f"not uniform, so the readability check flags the rest: {rd['snippet_only']} coded counties are "
  f"`snippet_only` and {rd['mixed']} are `mixed`. {len(weak_pre)} of them are known to be approved before 2002, "
  f"which decides always-treated status: " + ", ".join(f"{x['county'].replace(' County', '')} {x['state']} "
  f"({x['final_year'] if x['final_status'] != 'bounded' else '≤' + str(x['upper_bound'])}, {x['evidence_readability']})"
  for x in weak_pre) + ". Treat these as weaker evidence.")
w(f"- **Judgment calls ({len(calls)}).** These follow the rule, but a reasonable alternative reading gives a "
  f"different year. Typical cases are a grant-application vote versus a later project vote, a \"proceed with "
  f"design\" vote, or a re-scoped earlier version of the project. For the {len(calls_panel)} corrected or "
  f"confirmed ones, the alternative is in `first_year_alternative`. For the {len(calls) - len(calls_panel)} "
  f"bounded or unverified ones, the panel column stays blank by rule. Their alternatives (" +
  ", ".join(f"{x['county'].replace(' County', '')} {x['state']} {x['audit_alternative_year']}" for x in calls_out) +
  ") are in the evidence log's `audit_alternative_year`. Some are exact years, some bounds, and some fall after "
  f"Vera's year. Use them for sensitivity (d) only after reading the note.")
w("- **Approval types.** Many corrections rest on financing or grant-application votes (California's AB 900, "
  "SB 1022 and SB 863 programs) or on sales-tax referendums (Georgia SPLOST and similar). These count as approval "
  "under the definition. A stricter \"project vote only\" definition would move some years later.")
w(f"- **Selection.** The {len(unv)} unverified counties are concentrated among early Vera years (see the "
  f"coverage table). Their kept Vera year may be too late too, but that was not measured.")
w(f"- **Questioned Vera entries ({len(qv)}).** Typical cases are \"$0.0M\" or \"Amount unknown\" entries, possible "
  f"duplicates, and state or city facilities. {sum(1 for x in qv if x['final_status'] == 'unverified')} of these "
  f"are unverified; {sum(1 for x in qv if x['final_status'] != 'unverified')} have a coded year or bound. They "
  "are flagged with `vera_entry_questioned`.\n")

w("## Data issues that need a decision\n")
w(f"1. **`defeat_before_pass` is not \"defeat before treatment\".** "
  "`1-Data-Management/2-Cleaning-Script/jail_construction_data_cleaning&penal_view.R` sets it to 1 when *any* "
  "passed project follows a defeat, not specifically the first one, which defines treatment. Under the corrected "
  f"timing, {len(dbp_rows)} counties have `defeat_before_pass` = 1 but no defeat before `first_year`:")
w(f"   - {len(dbp_logic)} because of the script logic, where the defeat came after the first passed project: "
  f"{nm(dbp_logic)};")
w(f"   - {len(dbp_retime)} because of the re-timing, where the corrected `first_year` now precedes or equals the "
  f"defeat: {nm(dbp_retime)}. A same-year tie is coded NA in `defeat_before_first_year`.")
w("\n   Use `defeat_before_first_year` for a pre-treatment covariate. `defeat_before_pass` is unchanged.")
nc, nv = cohort("final_year", "New Jail"), cohort("vera_year", "New Jail")
ec, ev = cohort("final_year", "Jail Expansion"), cohort("vera_year", "Jail Expansion")
w(f"2. **Already treated at panel start.** `did::att_gt` drops units whose treatment year is ≤ 2002, the first "
  f"panel period, with a warning. Under the corrected timing that is {nc['<=2002']} New Jail and "
  f"{ec['<=2002']} Jail Expansion counties, against {nv['<=2002']} and {ev['<=2002']} under Vera's years. With "
  f"`anticipation = 1`, the 2003 cohort ({nc['2003']} and {ec['2003']}) also has no usable pre-period. So the main "
  f"specification already drops them, and the decision is whether that is acceptable, or whether to use an "
  f"estimator or design that keeps always-treated units. Separately, {len(pre_b)} bounded counties are known "
  f"to be approved before 2002 but keep a later Vera year. `approved_pre2002_any` identifies them.")
w(f"3. **Bounded ({len(bnd)}) and unverified ({len(unv)}) counties** keep Vera's year. For bounded counties that "
  "year is provably too late.")
w(f"4. **Questioned Vera entries ({len(qv)}).** Consider a robustness check that drops "
  "`vera_entry_questioned == 1`.\n")

w("## Recommended use in the DiD\n")
w("- **Main specification:** `treat_year = first_year` from the corrected panel. The analysis scripts build "
  "`treat_year` from `first_year`, so switching the file name is enough for them to run. Note that this changes "
  "the estimation sample (data issue 2).")
w("- **Sensitivity analyses:**")
w("  - (a) Vera timing (`first_year_vera`);")
w("  - (b) bounded counties treated at their upper bound;")
w("  - (c) only counties with an exact verified year (corrected or confirmed), with the other treated counties dropped;")
w("  - (d) judgment-call alternatives;")
w("  - (e) dropping every county known to be approved before 2002 (`approved_pre2002_any`);")
w("  - (f) dropping questioned Vera entries;")
w("  - (g) treating `snippet_only` codings as unverified (Vera's year).")
w("- **Anticipation.** Treatment now starts at approval, often several years before construction. "
  "`2-Analysis/DiD_exp_analysis.R` uses `anticipation = 1` and `2-Analysis/DID_sanity_check.R` uses 0. Revisit "
  "both, and use event-study leads and lags to see whether spending responds at approval or later.\n")
w("```r")
w("library(data.table); library(here)")
w("d <- fread(here(\"1-Data-Management\", \"1-Dataset\",")
w("                \"jail_construction_cov_exp_2002_2022_first_year_corrected.csv\"))")
w("d[, treat_main  := fifelse(is.na(first_year), 0L, as.integer(first_year))]")
w("d[, treat_vera  := fifelse(is.na(first_year_vera), 0L, as.integer(first_year_vera))]                # (a)")
w("d[, treat_bound := fifelse(!is.na(first_year_upper_bound), as.integer(first_year_upper_bound), treat_main)]  # (b)")
w("d[, treat_alt   := fifelse(!is.na(first_year_alternative), as.integer(first_year_alternative), treat_main)]  # (d)")
w("d_verified  <- d[is.na(first_year) | first_year_status %in% c(\"corrected\", \"confirmed\")]               # (c)")
w("d_no_pre02  <- d[is.na(first_year) | approved_pre2002_any == 0]                                          # (e)")
w("d_no_vera_q <- d[is.na(first_year) | vera_entry_questioned == 0]                                         # (f)")
w("d[, treat_read := fifelse(first_year_evidence %in% \"snippet_only\", treat_vera, treat_main)]                # (g)")
w("```\n")
w("No analysis script has been modified or re-run.\n")

w("## Reproducibility\n")
w("Everything is in `1-Data-Management/1-Dataset/first_year_verification_raw/` (see its `README.md`). It holds "
  "the raw agent outputs from every round, the frozen batch inputs and the scripts. Rebuilding all outputs from "
  "the saved agent results needs no web access and reproduces these files byte for byte. Run from the repo root:\n")
w("```sh")
w("R=1-Data-Management/1-Dataset/first_year_verification_raw")
w("python3 $R/consolidate.py $R $R/run3_journal.jsonl $R/run5_journal.jsonl   # pass 1 -> master.json")
w("python3 $R/merge_pass2.py $R $R/pass2_run*.output                          # pass 2 -> pass2_master.json")
w("python3 $R/apply_review.py $R $R/review_run*.output                        # audit -> overrides.json")
w("python3 $R/apply_resolve.py $R $R/resolve_run*.output                      # resolution round")
w("python3 $R/build_outputs.py .     # corrected panels + evidence log")
w("python3 $R/write_report.py . && python3 $R/write_review_report.py . && python3 $R/write_final_report.py .")
w("```\n")
w("`resolve/` holds the frozen resolution-round inputs. `build_resolve_items.py` was run once, after the "
  "review round. Do not re-run it when rebuilding: the item numbering would change and no longer match "
  "`resolve_run*.output`. The `.js` files are the multi-agent research scripts; re-running them repeats the "
  "web research, and the results would differ somewhat.\n")
out = os.path.join(root, "4-Tables/first_year_final_report.md")
open(out, "w").write("\n".join(L) + "\n")
print(out, len(L), "lines")
