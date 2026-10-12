# Re-coding `first_year` as the year each jail project was first formally approved: final report

*Scope: the 536 treated counties in the 2002–2022 analysis panel. These are the panel counties with a passed jail project in Vera Institute's data, which lists 1,221 counties with a passed project overall. The detailed evidence is in `4-Tables/first_year_verification_report.md`, and the audit in `4-Tables/first_year_review_report.md`.*

> **Provenance.** The research, verification, review, judging and resolution were all done by LLM agents (Claude, via Claude Code) with web access. Every coded year cites a source URL and a quote. For 347 of the 366 coded counties an agent read the dated source itself. For 11 it was only partly read, and for 8 the date was seen only in search-engine snippets (`first_year_evidence`). The orchestrating assistant (also Claude) tried to spot-check sources for 10 counties and opened 9 (`1-Data-Management/1-Dataset/first_year_verification_raw/spot_checks.md`). **No human has yet reviewed individual codings.** The judgment calls and flagged cases below are the best place to start.

## Bottom line

- The original `first_year` is the year printed in Vera's tooltip for each county's first passed jail project. Where it could be checked, that year was often the completion, financing or construction year rather than the decision. **In 313 of the 366 counties with accepted dated evidence (86%), the project was approved before Vera's year.**
- `first_year` now holds the **first formal approval year** for 194 counties (corrected) and is confirmed for 52. For 120 more counties, approval is proven to have happened no later than an earlier year (`first_year_upper_bound`), and `first_year` keeps Vera's year. For 170 counties (32%) no accepted dated evidence was found, and Vera's year is kept.
- Corrected years move a median of **3 years earlier** (interquartile range 2–5 years; range -24 to +4). **48 counties were approved before 2002**: 25 with an exact year and 23 with a proven bound (`approved_pre2002_any`). They are already treated when the panel starts.
- **How each coding was accepted:**
  - 251 corrections and bounds by an independent verifier agent;
  - 51 confirmations (Vera's year matched) from the research agent alone, with no separate verifier;
  - 64 codings set during the audit, by at least 2 of 3 judge agents.
  All 536 results were then re-audited by a reviewer agent, and every proposed change went to a 3-judge vote.
- **Decisions needed:** the counties approved before 2002, the bounded and unverified counties, the questioned Vera entries, and `defeat_before_pass` (see [Data issues](#data-issues-that-need-a-decision)).

## What changed in the data

Two new files in `1-Data-Management/1-Dataset/`, one corrected copy of each analysis panel. The source panels are unchanged.

- `jail_construction_cov_exp_2002_2022_first_year_corrected.csv`: corrected copy of the panel read by `2-Analysis/DiD_exp_analysis.R`, `2-Analysis/negative_control_evaluation.R` and `2-Analysis/expenditure_summary_generation.R`. Of those, only `DiD_exp_analysis.R` uses `first_year`.
- `jail_construction_cov_exp_incartrend_2002_2022_first_year_corrected.csv`: the panel with jail population and capacity, read by `2-Analysis/DID_sanity_check.R`.

Each has 13,666 rows with the same county-year keys as its source. The only existing column that changed is `first_year`. Ten columns were added after it. All of them are blank for the 122 control counties, which have no passed project.

| Column | Meaning |
|---|---|
| `first_year` | **Changed.** The first formal approval year when `first_year_status` is corrected; otherwise Vera's year. |
| `first_year_vera` | The original value: Vera's tooltip year. |
| `first_year_status` | `corrected`: exact approval year found, different from Vera. `confirmed`: approval year equals Vera's. `bounded`: exact year unknown, but approval is proven no later than `first_year_upper_bound`. `unverified`: no accepted dated evidence. |
| `first_year_confidence` | Corrected and confirmed only. For years from the research passes, this is the research agent's own rating (high/medium/low). For years set by the audit: high = 3 of 3 judges, medium = 2 of 3. |
| `first_year_pre2002` | 1 if `first_year` < 2002 (an exact year). |
| `first_year_upper_bound` | Bounded only. Approval happened in this year or earlier. It is always earlier than `first_year`. |
| `approved_pre2002_any` | 1 if the approval is known to come before 2002, from an exact year or a bound: 48 counties. |
| `first_year_alternative` | Corrected and confirmed judgment calls only (24 counties): the year a reasonable alternative reading of the evidence gives. The other 9 judgment calls, on bounded or unverified counties, are in the evidence log's `audit_alternative_year`. |
| `first_year_evidence` | Coded counties only. `read`: an agent read a source that dates the final year or bound. `mixed`: the project was read, but the date came partly from snippets. `snippet_only`: the date was seen only in search-engine snippets or summaries (347 / 11 / 8 counties). |
| `vera_entry_questioned` | 1 if the audit questioned whether Vera's entry is an identifiable county project (80 counties). |
| `defeat_before_first_year` | 1 if a defeated proposal in Vera's tooltip is dated before `first_year`. NA if none is before it but one is in the same year (order unknown). Otherwise 0: no defeat, or defeats only after `first_year`. For bounded and unverified counties, `first_year` is Vera's year. |

**Evidence log:** `1-Data-Management/1-Dataset/first_year_verification.csv` has one row per county. `final_event`, `final_quote` and `final_urls` hold the evidence for the final coding; `final_evidence_source` says which stage set it. The other columns keep the full trail, and for counties the audit changed they describe superseded claims: research (`approval_*`, `evidence_quote`, `source_urls`), verifier (`verifier_*`), upper bound (`bound_*`), and audit (`review_*`, `audit_*`).

## Definition and scope

**First formal approval** is the earliest year a governing body or the voters formally approved a proposal to build the jail project. It can be:

- a commission or board vote or resolution approving the project, including a CEQA project approval;
- a bond, sales-tax or millage referendum that passed, or adoption of a dedicated jail tax;
- approval of financing: a bond resolution, or lease-revenue or COP financing;
- a vote to apply for a state construction grant with a county match.

An approved earlier version of the same facility, later re-scoped, counts. These do **not** count: needs assessments, officials' statements, hiring an architect, site purchase alone, groundbreaking, opening, and defeated votes. An approval after 2022 cannot be the first approval, because Vera already lists the project as passed.

**Upper bounds** come from evidence that the project had *already* been approved by a given year: bond issuance, a construction or construction-manager contract, construction under way, budget adoption, or explicit "voter-approved" wording. A few rest only on completion or opening dates, which makes them weak bounds.

**Scope limits:**

- Only the passed entry that defined the original `first_year` was re-dated. Later passed entries in the same county were not researched, so `first_project` is unchanged.
- The 122 control counties (pending or defeated only) were not researched. Under approval-based timing, some "pending" projects may already have had a formal approval.

## Method

1. **Pass 1.** Research agents (about 5 counties each, 3–4 web searches per county) searched local news, minutes, and referendum and bond records. A separate verifier agent re-checked every claimed correction.
2. **Pass 2.** Every county still unverified was re-researched: 4 counties per agent, up to 6 searches each, starting from the pass-1 leads. Agents used state auditor and comptroller reports, bond disclosures, CEQA records, archived minutes and election results, and recorded proven upper bounds. In both passes a verifier checked every claimed correction and every bound. Confirmations, where the approval year equals Vera's, were not sent to a verifier.
3. **Audit.** One reviewer agent re-audited each of the 536 results. It re-opened the sources, re-applied the rule, re-matched the project, searched for earlier approvals, and checked the order against defeats. Outcomes: 324 OK, 46 change proposals and 166 concerns. Each proposed change went to 3 judge agents, one each for source fidelity, the coding rule and project identity, and was applied only with at least 2 of 3. A resolution round then took 111 items:
   - 101 concerns: 77 with a substantive issue, plus 24 on counties with a coded year or bound;
   - the disputed or rejected changes;
   - 3 cross-county consistency cases.

   The other 65 concerns, mostly questioned Vera entries on unverified counties, needed no coding decision. A single resolver agent decided keep or judgment call; any change again needed 2 of 3 judges.
4. **Audit outcome.** 69 codings were changed: 63 with 3 of 3 judges and 6 with 2 of 3. 9 proposals did not get 2 of 3 and were not applied. One of them was Butte CA, which the resolution round later re-coded to 2013 on new evidence.
5. **Spot checks.** The orchestrating assistant tried 10 counties and opened the cited sources for 9. Eight matched as coded. Solano CA matched its pre-audit year, which the audit then moved earlier on newer evidence. Sherburne MN's archived source could not be opened. Details are in `1-Data-Management/1-Dataset/first_year_verification_raw/spot_checks.md`.
6. **Evidence-readability check.** Agents re-read every coded county's evidence trail, without web access, and classified whether the dated source behind the final year or bound had actually been read. The result is the `first_year_evidence` column.

## Results

| Status | Counties | Share |
|---|---:|---:|
| corrected | 194 | 36% |
| confirmed | 52 | 10% |
| bounded | 120 | 22% |
| unverified | 170 | 32% |
| **Total** | **536** | |

**Shift of corrected years** (approval year minus Vera year): -24: 1, -14: 1, -11: 1, -10: 1, -9: 3, -8: 11, -7: 9, -6: 13, -5: 16, -4: 26, -3: 36, -2: 33, -1: 42, +4: 1.

The single positive shift is Woodbury County, IA (2002 → 2006). Vera's 2002 matches an architect design agreement, which the rule excludes. The first project vote found was a contract award with financing in 2006. It is a judgment call, with alternative 2002.

**Upper bounds** sit 1–18 years before Vera's year (median 2). 23 bounds are before 2002.

**Coverage is uneven by Vera year.** Early projects are harder to date, because local records from around 2000 are rarely online:

| Vera year | Counties | With accepted dated evidence | Corrected | Median shift (corrected) | Unverified |
|---|---:|---:|---:|---:|---:|
| 2002–2006 | 193 | 55% | 39 | -3 | 87 |
| 2007–2011 | 135 | 76% | 59 | -3 | 33 |
| 2012–2016 | 76 | 71% | 31 | -4 | 22 |
| 2017–2022 | 132 | 79% | 65 | -3 | 28 |

| Project type | Corrected | Confirmed | Bounded | Unverified |
|---|---:|---:|---:|---:|
| New Jail | 102 | 28 | 54 | 49 |
| Jail Expansion | 92 | 24 | 66 | 121 |

## Reliability and limitations

- **Evidence standard.** The rule is that an exact year needs a dated source that an agent read. Several years resting only on snippets or unreadable pages were downgraded in the audit; Etowah AL is one. This was not uniform, so the readability check flags the rest: 8 coded counties are `snippet_only` and 11 are `mixed`. 5 of them are known to be approved before 2002, which decides always-treated status: Newton GA (2000, snippet_only), Tazewell IL (2000, mixed), Cass ND (1999, mixed), Clark NV (1996, snippet_only), Cumberland NC (≤1999, snippet_only). Treat these as weaker evidence.
- **Judgment calls (33).** These follow the rule, but a reasonable alternative reading gives a different year. Typical cases are a grant-application vote versus a later project vote, a "proceed with design" vote, or a re-scoped earlier version of the project. For the 24 corrected or confirmed ones, the alternative is in `first_year_alternative`. For the 9 bounded or unverified ones, the panel column stays blank by rule. Their alternatives (Houston GA 2000, Laurel KY 2016, Emmet MI 2003, St. Clair MI 2002, Stearns MN 2012, Cass MO 1996, Wake NC 2000, Cumberland TN 2008, Beaver UT 2005) are in the evidence log's `audit_alternative_year`. Some are exact years, some bounds, and some fall after Vera's year. Use them for sensitivity (d) only after reading the note.
- **Approval types.** Many corrections rest on financing or grant-application votes (California's AB 900, SB 1022 and SB 863 programs) or on sales-tax referendums (Georgia SPLOST and similar). These count as approval under the definition. A stricter "project vote only" definition would move some years later.
- **Selection.** The 170 unverified counties are concentrated among early Vera years (see the coverage table). Their kept Vera year may be too late too, but that was not measured.
- **Questioned Vera entries (80).** Typical cases are "$0.0M" or "Amount unknown" entries, possible duplicates, and state or city facilities. 68 of these are unverified; 12 have a coded year or bound. They are flagged with `vera_entry_questioned`.

## Data issues that need a decision

1. **`defeat_before_pass` is not "defeat before treatment".** `1-Data-Management/2-Cleaning-Script/jail_construction_data_cleaning&penal_view.R` sets it to 1 when *any* passed project follows a defeat, not specifically the first one, which defines treatment. Under the corrected timing, 7 counties have `defeat_before_pass` = 1 but no defeat before `first_year`:
   - 5 because of the script logic, where the defeat came after the first passed project: Kootenai ID, Johnson IN, Grady OK, Cumberland TN, Montgomery TX;
   - 2 because of the re-timing, where the corrected `first_year` now precedes or equals the defeat: Kern CA, Lancaster NE (same-year tie). A same-year tie is coded NA in `defeat_before_first_year`.

   Use `defeat_before_first_year` for a pre-treatment covariate. `defeat_before_pass` is unchanged.
2. **Already treated at panel start.** `did::att_gt` drops units whose treatment year is ≤ 2002, the first panel period, with a warning. Under the corrected timing that is 35 New Jail and 48 Jail Expansion counties, against 17 and 37 under Vera's years. With `anticipation = 1`, the 2003 cohort (17 and 24) also has no usable pre-period. So the main specification already drops them, and the decision is whether that is acceptable, or whether to use an estimator or design that keeps always-treated units. Separately, 23 bounded counties are known to be approved before 2002 but keep a later Vera year. `approved_pre2002_any` identifies them.
3. **Bounded (120) and unverified (170) counties** keep Vera's year. For bounded counties that year is provably too late.
4. **Questioned Vera entries (80).** Consider a robustness check that drops `vera_entry_questioned == 1`.

## Recommended use in the DiD

- **Main specification:** `treat_year = first_year` from the corrected panel. The analysis scripts build `treat_year` from `first_year`, so switching the file name is enough for them to run. Note that this changes the estimation sample (data issue 2).
- **Sensitivity analyses:**
  - (a) Vera timing (`first_year_vera`);
  - (b) bounded counties treated at their upper bound;
  - (c) only counties with an exact verified year (corrected or confirmed), with the other treated counties dropped;
  - (d) judgment-call alternatives;
  - (e) dropping every county known to be approved before 2002 (`approved_pre2002_any`);
  - (f) dropping questioned Vera entries;
  - (g) treating `snippet_only` codings as unverified (Vera's year).
- **Anticipation.** Treatment now starts at approval, often several years before construction. `2-Analysis/DiD_exp_analysis.R` uses `anticipation = 1` and `2-Analysis/DID_sanity_check.R` uses 0. Revisit both, and use event-study leads and lags to see whether spending responds at approval or later.

```r
library(data.table); library(here)
d <- fread(here("1-Data-Management", "1-Dataset",
                "jail_construction_cov_exp_2002_2022_first_year_corrected.csv"))
d[, treat_main  := fifelse(is.na(first_year), 0L, as.integer(first_year))]
d[, treat_vera  := fifelse(is.na(first_year_vera), 0L, as.integer(first_year_vera))]                # (a)
d[, treat_bound := fifelse(!is.na(first_year_upper_bound), as.integer(first_year_upper_bound), treat_main)]  # (b)
d[, treat_alt   := fifelse(!is.na(first_year_alternative), as.integer(first_year_alternative), treat_main)]  # (d)
d_verified  <- d[is.na(first_year) | first_year_status %in% c("corrected", "confirmed")]               # (c)
d_no_pre02  <- d[is.na(first_year) | approved_pre2002_any == 0]                                          # (e)
d_no_vera_q <- d[is.na(first_year) | vera_entry_questioned == 0]                                         # (f)
d[, treat_read := fifelse(first_year_evidence %in% "snippet_only", treat_vera, treat_main)]                # (g)
```

No analysis script has been modified or re-run.

## Reproducibility

Everything is in `1-Data-Management/1-Dataset/first_year_verification_raw/` (see its `README.md`). It holds the raw agent outputs from every round, the frozen batch inputs and the scripts. Rebuilding all outputs from the saved agent results needs no web access and reproduces these files byte for byte. Run from the repo root:

```sh
R=1-Data-Management/1-Dataset/first_year_verification_raw
python3 $R/consolidate.py $R $R/run3_journal.jsonl $R/run5_journal.jsonl   # pass 1 -> master.json
python3 $R/merge_pass2.py $R $R/pass2_run*.output                          # pass 2 -> pass2_master.json
python3 $R/apply_review.py $R $R/review_run*.output                        # audit -> overrides.json
python3 $R/apply_resolve.py $R $R/resolve_run*.output                      # resolution round
python3 $R/build_outputs.py .     # corrected panels + evidence log
python3 $R/write_report.py . && python3 $R/write_review_report.py . && python3 $R/write_final_report.py .
```

`resolve/` holds the frozen resolution-round inputs. `build_resolve_items.py` was run once, after the review round. Do not re-run it when rebuilding: the item numbering would change and no longer match `resolve_run*.output`. The `.js` files are the multi-agent research scripts; re-running them repeats the web research, and the results would differ somewhat.

