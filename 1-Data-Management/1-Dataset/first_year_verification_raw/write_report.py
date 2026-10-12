"""Write 4-Tables/first_year_verification_report.md from final_records.json.

usage: python3 -I write_report.py <repo_root>
"""
import json, os, sys
from collections import Counter

root = sys.argv[1]
raw = os.path.join(root, "1-Data-Management/1-Dataset/first_year_verification_raw")
rec = json.load(open(os.path.join(raw, "final_records.json")))
X = sorted(rec.values(), key=lambda x: (x["state"], x["county"]))
corr = [x for x in X if x["final_status"] == "corrected"]
conf = [x for x in X if x["final_status"] == "confirmed"]
unv = [x for x in X if x["final_status"] == "unverified"]
bnd = [x for x in X if x["final_status"] == "bounded"]
p2 = lambda L: sum(1 for x in L if x.get("pass_") == 2)
rejected = [x for x in X if x["verdict"] == "reject"]
post2022 = [x for x in X if x["research_status"] == "corrected" and x["verdict"] in ("accept", "revise")
            and (x["verifier_final_year"] or 0) > 2022]
audit_down = [x for x in X if x.get("pass_") == "audit" and x["final_status"] == "unverified"]
late = sum(1 for x in corr if x["shift"] < 0) + len(bnd)
pre = [x for x in X if x["pre2002"]]


def esc(s, n=None):
    s = (s or "").replace("|", "\\|").replace("\n", " ").strip()
    return s if n is None or len(s) <= n else s[:n].rstrip() + "…"


def links(urls):
    return " ".join(f"[{i + 1}]({u.replace(' ', '%20')})" for i, u in enumerate(urls))


shift = Counter(x["shift"] for x in corr)
shifts = sorted(x["shift"] for x in corr)
median = shifts[len(shifts) // 2]
by_type = Counter((x["first_project"], x["final_status"]) for x in X)

L = []
w = L.append
w("# Verification of `first_year`: first formal approval of each county's jail project\n")
w("## Summary\n")
w(f"`first_year` in the analysis panel (`jail_construction_cov_exp_incartrend_2002_2022.csv`) came from the year shown in Vera Institute's jail-construction tooltips. "
  f"That year often marks financing, construction or completion rather than the decision. I re-coded it as the "
  f"**year the jail proposal was first formally approved** for all {len(X)} counties with a passed project.\n")
w(f"| Outcome | Counties | `first_year` in the corrected panel |\n|---|---:|---|")
w(f"| Corrected (exact approval year accepted by a verifier or by 2 of 3 audit judges; differs from Vera) | {len(corr)} ({p2(corr)} from pass 2) | verified approval year |")
w(f"| Confirmed (approval year = Vera year) | {len(conf)} ({p2(conf)} from pass 2) | Vera year |")
w(f"| Bounded (exact year unknown; proven approved by an earlier year) | {len(bnd)} | Vera year; bound in `first_year_upper_bound` |")
w(f"| Unverified (no accepted dated evidence) | {len(unv)} | Vera year, flagged |")
w(f"| **Total** | **{len(X)}** | |\n")
w(f"- **Corrections almost always move earlier.** {sum(s < 0 for s in shifts)} of {len(corr)} are earlier "
  f"than Vera's year, with a median shift of {median} years and a range of {shifts[0]} to +{shifts[-1]}. "
  f"Where Vera's year could be checked, it often matched completion, a construction contract or a bond sale, "
  f"not the vote.")
w(f"- **{len(pre)} counties now have approval years before 2002.** They are already treated when the 2002–2022 panel starts.")
w(f"- Of the counties with an exact dated approval, {len(corr)} of {len(corr) + len(conf)} "
  f"({100 * len(corr) / (len(corr) + len(conf)):.0f}%) differ from Vera. A further {len(bnd)} counties are "
  f"**proven to have been approved earlier than Vera's year** (an upper bound). Counting the "
  f"{sum(1 for x in corr if x['shift'] < 0)} earlier corrections plus the {len(bnd)} bounds, for "
  f"{late} of {len(corr) + len(conf) + len(bnd)} counties with accepted dated evidence "
  f"({100 * late / (len(corr) + len(conf) + len(bnd)):.0f}%), Vera's year is too late.")
w(f"- Only {len(unv)} counties ({100 * len(unv) / len(X):.0f}%) remain without accepted dated evidence after "
  f"two research passes and the audit.\n")

w("## Definition and method\n")
w("**Approval event:** the earliest year a governing body or the voters *formally approved* a proposal to build "
  "the new jail or jail expansion. That means a board or commission vote or resolution approving the project, a "
  "bond or sales-tax referendum that passed, or approval of financing for it, including a vote to apply for a "
  "state construction grant with a county match. If an earlier approved version of the same facility was later "
  "re-scoped, its earlier year counts. The following do not count: needs assessments, officials' statements, "
  "site purchases on their own, groundbreaking, opening, and defeated votes.\n")
w("**Target project:** the passed tooltip entry that `first_year` was taken from, which is the earliest passed project.\n")
w("**Upper bound (status `bounded`):** where the exact approval year could not be found, a dated source "
  "proving the project had *already* been approved or financed by some year (bonds issued, construction contract "
  "awarded, construction under way, or explicit \"voter-approved\" wording; completion or opening dates "
  "give only weak bounds) gives `first_year_upper_bound`. The "
  "true approval year is that year or earlier. As requested, `first_year` keeps Vera's year for these counties.\n")
w("**Process:**")
w("1. Research agents searched local news, commission minutes and agendas, bond and referendum records, state "
  "records and architect pages. Each county got up to 4 searches.")
w("2. A year was marked corrected only with a dated source URL and a verbatim quote, and either a "
  "high-confidence source or two independent sources.")
w("3. An independent skeptic agent then re-opened the cited sources for **every** correction, checked that the "
  "event was a formal approval of the same project, and looked for an even earlier approval. It returned "
  "accept, revise or reject.")
w("4. The orchestrating assistant spot-checked cited sources for 10 counties: 9 opened, 8 matched as coded, "
  "Solano CA matched its pre-audit year, and Sherburne MN could not be opened. See "
  "`1-Data-Management/1-Dataset/first_year_verification_raw/spot_checks.md`.")
w("5. **Pass 2** re-researched every county left unverified after pass 1. It started from each county's pass-1 "
  "leads, used up to 6 searches per county, and drew on sources pass 1 rarely used: state auditor and "
  "comptroller financial reports, bond disclosures, CEQA records, archived county minutes and referendum "
  "results. It also recorded proven upper bounds. A verifier checked every claimed correction and every bound. "
  "Confirmations, where the approval year equals Vera's, were not sent to a verifier in either pass; the audit "
  "reviewer checked them.")
w("6. **Audit:** every one of the 536 results was re-audited afterwards (see `first_year_review_report.md`). "
  "Changes were applied only with 2 of 3 independent judges, and concerns went through a resolution round.\n")
_p2 = json.load(open(os.path.join(raw, "pass2_master.json")))
_bv = Counter(r["verdicts"]["bound"]["verdict"] for r in _p2.values() if r["verdicts"].get("bound"))
_ev = Counter(x["verdict"] for x in X if x["verdict"])
w(f"Verifier verdicts on exact years: {_ev['accept']} accept, {_ev['revise']} revise, {_ev['reject']} reject. On "
  f"pass-2 upper bounds: {_bv['accept']} accept, {_bv['revise']} revise, {_bv['reject']} reject. Rejected claims and claims "
  f"placing the first approval after 2022 were reverted to unverified. Vera's 2002–2022 data already records "
  f"those projects as passed, so a post-2022 vote cannot be the first approval.\n")

w("## Distribution of corrections\n")
w("| Shift (verified − Vera, years) | Counties |\n|---:|---:|")
for k in sorted(shift):
    w(f"| {k:+d} | {shift[k]} |")
w("")
w("| Project type | Corrected | Confirmed | Unverified |\n|---|---:|---:|---:|")
for t in ("New Jail", "Jail Expansion"):
    w(f"| {t} | {by_type[(t, 'corrected')]} | {by_type[(t, 'confirmed')]} | {by_type[(t, 'unverified')]} |")
w("")

bshift = sorted(x["vera_year"] - x["upper_bound"] for x in bnd)
if bnd:
    w(f"Upper bounds sit {bshift[0]}–{bshift[-1]} years before Vera's year (median {bshift[len(bshift) // 2]}); "
      f"{sum(1 for x in bnd if x['upper_bound'] < 2002)} bounds are before 2002.\n")
w("## Implications for the DiD\n")
w(f"- **{len(corr)} treated counties now have a different treatment year.** "
  f"{sum(1 for x in corr if x['shift'] < 0)} are earlier, mostly by 1–7 years, and "
  f"{sum(1 for x in corr if x['shift'] > 0)} is later (Woodbury IA). The `first_year` used for event time "
  "changes for all of them.")
w(f"- **{len(pre)} counties are now approved before 2002** (listed below). With panel years 2002–2022 they are "
  "always-treated. Staggered estimators such as Callaway–Sant'Anna drop them, or they need explicit handling.")
w(f"- **Bounded counties ({len(bnd)}):** `first_year` is still Vera's year, which is provably too late. For a "
  "sensitivity analysis, set treatment at `first_year_upper_bound` (a late-but-closer estimate) or drop these "
  "counties.")
w("- **The remaining Vera years probably also skew late.** Unverified counties keep Vera's year, which this "
  "check shows is often a completion or financing year. A sensitivity analysis is worth doing: use only "
  "counties with an exact verified year (`first_year_status` corrected or confirmed), or shift treatment "
  "earlier.")
w("- Anticipation effects between approval and construction now fall in the post period. If spending responds "
  "at construction rather than approval, event-study leads and lags will show it.\n")

w(f"## Counties approved before 2002 ({len(pre)})\n")
w("| County | State | Vera | Verified | Approval event |\n|---|---|---:|---:|---|")
for x in pre:
    w(f"| {x['county']} | {x['state']} | {x['vera_year']} | {x['final_year']} | {esc(x['final_event'], 160)} |")
w("")
w(f"A further {sum(1 for x in bnd if x['upper_bound'] < 2002)} bounded counties are proven approved before 2002 "
  "(upper bound < 2002); `approved_pre2002_any` flags all of them together with the exact years above.\n")

jc = [x for x in X if x.get("audit_resolution") == "judgment_call"]
w(f"## Judgment calls to review ({len(jc)})\n")
w("The audit's resolvers found these codings follow the rule, but a reasonable alternative reading gives a "
  "different year. The alternative is recorded in `audit_alternative_year` in the evidence log; use it for a "
  "sensitivity analysis. Details are in `first_year_review_report.md`.\n")
w("| County | St | Vera | Coded | Alternative `first_year` | Alternative reading |\n|---|---|---:|---|---:|---|")
for x in jc:
    cd = f"≤{x['upper_bound']} (bounded)" if x["final_status"] == "bounded" else f"{x['final_year']} ({x['final_status']})"
    w(f"| {x['county']} | {x['state']} | {x['vera_year']} | {cd} | {x.get('audit_alternative_year') or ''} | "
      f"{esc(x.get('audit_alternative_reading'), 260)} |")
w("")
w("For bounded and unverified judgment calls, the alternative can be a bound, or a year later than Vera's. These "
  "are kept in the evidence log only. The panel's `first_year_alternative` covers corrected and confirmed codings.\n")
w("- Many corrections rest on a **grant-application or financing vote**, which is common in California's "
  "AB 900, SB 1022 and SB 863 programs and Georgia's SPLOST referendums. These count as approval under the "
  "rule; if you want project votes only, filter on `final_event` in the evidence log.")
w("")
if rejected or post2022 or audit_down:
    w("## Claims not accepted\n")
    for x in rejected:
        now = (f"now bounded (≤{x['upper_bound']}) after pass 2/audit" if x["final_status"] == "bounded"
               else f"now {x['final_status']} {x['final_year']}")
        w(f"- **{x['county']}, {x['state']}**: the pass-1 verifier rejected the claimed year {x['approved_year']} "
          f"({now}). {esc(x['verifier_reason'], 300)}")
    for x in post2022:
        w(f"- **{x['county']}, {x['state']}**: the only approval found was in {x['verifier_final_year']}, "
          f"after Vera's coverage, so Vera's {x['vera_year']} is kept.")
    for x in audit_down:
        prev = (f"bounded ≤{x['review_prev_bound']}" if x["review_prev_status"] == "bounded"
                else f"{x['review_prev_status']} {x['review_prev_year']}")
        w(f"- **{x['county']}, {x['state']}**: downgraded to unverified by the audit (was {prev}). "
          f"{esc(x['review_rationale'], 260)}")
    w("")

w(f"## All corrections with evidence ({len(corr)})\n")
w("Evidence shown is the operative evidence for the final coding (`final_event`, `final_quote` and "
  "`final_urls` in `1-Data-Management/1-Dataset/first_year_verification.csv`). Verdict is the pass-1/2 verifier "
  "verdict, or \"audit k/3\" for codings set by the audit with k of 3 judges in support.\n")
w("| County | St | Vera | Verified | Approval event / basis | Evidence (verbatim) | Sources | Verdict |\n"
  "|---|---|---:|---:|---|---|---|---|")
for x in corr:
    tag = f"audit {x['review_judges']}" if x.get("pass_") == "audit" else (x["verdict"] or "")
    w(f"| {x['county']} | {x['state']} | {x['vera_year']} | **{x['final_year']}** | "
      f"{esc(x['final_event'], 200)} | “{esc(x['final_quote'], 260)}” | {links(x['final_urls'])} | {tag} |")
w("")

w(f"## Bounded: proven approved by an earlier year ({len(bnd)})\n")
w("| County | St | Vera | Approved by | Evidence (verbatim) | Sources | Verdict |\n|---|---|---:|---:|---|---|---|")
for x in bnd:
    tag = f"audit {x['review_judges']}" if x.get("pass_") == "audit" else (x["bound_verdict"] or "")
    w(f"| {x['county']} | {x['state']} | {x['vera_year']} | **{x['upper_bound']}** | "
      f"“{esc(x['final_quote'], 260)}” | {links(x['final_urls'])} | {tag} |")
w("")
w(f"## Confirmed: Vera year equals approval year ({len(conf)})\n")
w(", ".join(f"{x['county']} {x['state']} ({x['final_year']})" for x in conf) + "\n")

w(f"## Unverified: Vera year kept ({len(unv)})\n")
w("After two research passes and the audit, no accepted dated approval or upper bound was found. The usual causes are local newspaper "
  "archives that aren't online, paywalls, and county minutes that are missing or blocked. Many notes in the "
  "evidence log give an upper bound (\"approved before X\") or a lead to check.\n")
by_state = {}
for x in unv:
    by_state.setdefault(x["state"], []).append(f"{x['county'].replace(' County', '')} ({x['vera_year']})")
for st in sorted(by_state):
    w(f"- **{st}**: " + ", ".join(by_state[st]))
w("")

w("## Files\n")
w("- `1-Data-Management/1-Dataset/jail_construction_cov_exp_2002_2022_first_year_corrected.csv` and "
  "`1-Data-Management/1-Dataset/jail_construction_cov_exp_incartrend_2002_2022_first_year_corrected.csv`: corrected "
  "copies of the two analysis panels. Only `first_year` changed. Nine columns were added: `first_year_vera`, "
  "`first_year_status`, `first_year_confidence`, `first_year_pre2002`, `first_year_upper_bound`, "
  "`approved_pre2002_any`, `first_year_alternative`, `vera_entry_questioned` and `defeat_before_first_year`. Both "
  "files have 13,666 rows with the same keys as their sources, and the sources are untouched. See "
  "`first_year_final_report.md` for definitions.")
w("- `1-Data-Management/1-Dataset/first_year_verification.csv`: one row per county. `final_event`, "
  "`final_quote` and `final_urls` hold the operative evidence for the final coding. The other columns keep "
  "the full trail: research, verifier, upper bound, and audit (`review_*` and `audit_*`).")
w("- `1-Data-Management/1-Dataset/first_year_verification_raw/`: raw agent outputs plus the reproducible "
  "pipeline. See its `README.md`.")

out = os.path.join(root, "4-Tables/first_year_verification_report.md")
open(out, "w").write("\n".join(L) + "\n")
print(out, len(L), "lines")
