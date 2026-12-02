"""Build the verified first_year outputs from master.json (see consolidate.py).

Decision rule per county (536 counties with a passed Vera project):
  confirmed                          -> first_year = Vera year
  corrected + verifier accept/revise -> first_year = verifier's final_year
  corrected + verifier reject/none   -> unverified, Vera year kept
  unverified / not researched        -> unverified, Vera year kept
Pass 2 (only for counties still unverified after pass 1; pass2_master.json):
  exact year != Vera + verifier accept/revise (<= 2022) -> corrected (pass 2)
  exact year == Vera                                    -> confirmed (pass 2)
  upper bound < Vera + verifier accept/revise           -> first_year_upper_bound, status "bounded";
                                                           first_year stays the Vera year

usage: python3 -I build_outputs.py <repo_root>
"""
import csv, json, os, re, sys
from collections import Counter

root = sys.argv[1]
raw = os.path.join(root, "1-Data-Management/1-Dataset/first_year_verification_raw")
master = json.load(open(os.path.join(raw, "master.json")))
p2path = os.path.join(raw, "pass2_master.json")
pass2 = json.load(open(p2path)) if os.path.exists(p2path) else {}
counties = [c for b in json.load(open(os.path.join(raw, "batches.json"))) for c in b]
_j = lambda n: json.load(open(os.path.join(raw, n))) if os.path.exists(os.path.join(raw, n)) else {}
_rs = _j("review_summary.json").get("reviews", {})
_res = _j("resolve_summary.json")
_resolved = {**{r["fips"]: r for r in _res.get("kept", [])}, **{r["fips"]: r for r in _res.get("rejected", [])},
             **_res.get("applied", {}), **_j("judgment_calls.json")}
_ev = _j("evidence_readability.json")   # fips -> {readability, basis}; from the readability check
ovpath = os.path.join(raw, "overrides.json")
overrides = json.load(open(ovpath)) if os.path.exists(ovpath) else {}

rec = {}
for c in counties:
    m = master.get(c["fips"])
    x = dict(c, research_status=m["status"] if m else "not_researched", approved_year=None,
             approval_event="", approval_date="", evidence_quote="", source_urls=[], confidence="",
             first_project_should_change=False, notes="", verdict="", verifier_final_year=None,
             verifier_reason="", verifier_quote="", verifier_sources=[])
    if m:
        for k in ("approved_year", "approval_event", "approval_date", "evidence_quote", "source_urls",
                  "confidence", "first_project_should_change", "notes"):
            x[k] = m.get(k) if m.get(k) is not None else x[k]
        v = m.get("verdict")
        if v:
            x.update(verdict=v["verdict"], verifier_final_year=v.get("final_year"),
                     verifier_reason=v.get("reason", ""), verifier_quote=v.get("extra_quote", ""),
                     verifier_sources=v.get("extra_sources", []))
    rs = x["research_status"]
    if rs == "confirmed":
        x["final_status"], x["final_year"] = "confirmed", x["vera_year"]
    elif rs == "corrected" and x["verdict"] in ("accept", "revise") and x["verifier_final_year"] \
            and x["verifier_final_year"] > 2022:
        # Vera's data (2002-2022) already records this project as passed, so an
        # approval must exist by 2022; a post-2022 vote cannot be the first approval.
        x["final_status"], x["final_year"] = "unverified", x["vera_year"]
        x["notes"] = ("Only a post-2022 approval was found; Vera lists the project as passed by "
                      f"{x['vera_year']}, so the earliest approval was not located. ") + x["notes"]
    elif rs == "corrected" and x["verdict"] in ("accept", "revise") and x["verifier_final_year"]:
        x["final_year"] = x["verifier_final_year"]
        x["final_status"] = "confirmed" if x["final_year"] == x["vera_year"] else "corrected"
    else:
        x["final_status"], x["final_year"] = "unverified", x["vera_year"]
    x.update(pass_=1 if x["final_status"] != "unverified" else "", upper_bound=None, bound_event="",
             bound_quote="", bound_urls=[], bound_verdict="", bound_reason="", notes_pass2="")
    p = pass2.get(c["fips"])
    if x["final_status"] == "unverified" and p:
        x["notes_pass2"] = p.get("notes", "")
        ve, vb = p["verdicts"].get("exact"), p["verdicts"].get("bound")
        if p["status"] == "confirmed" and p.get("approved_year") == x["vera_year"]:
            x.update(final_status="confirmed", final_year=x["vera_year"], pass_=2,
                     research_status="pass2_confirmed", approved_year=p["approved_year"],
                     approval_event=p.get("approval_event", ""), approval_date=p.get("approval_date", ""),
                     evidence_quote=p.get("evidence_quote", ""), source_urls=p.get("source_urls", []),
                     confidence=p.get("confidence", ""))
        elif p.get("approved_year") and ve and ve["verdict"] in ("accept", "revise") \
                and ve.get("final_year") and ve["final_year"] <= 2022:
            fy = ve["final_year"]
            x.update(final_year=fy, final_status="confirmed" if fy == x["vera_year"] else "corrected", pass_=2,
                     research_status="pass2_" + p["status"], approved_year=p["approved_year"],
                     approval_event=p.get("approval_event", ""), approval_date=p.get("approval_date", ""),
                     evidence_quote=p.get("evidence_quote", ""), source_urls=p.get("source_urls", []),
                     confidence=p.get("confidence", ""), verdict=ve["verdict"], verifier_final_year=fy,
                     verifier_reason=ve.get("reason", ""), verifier_quote=ve.get("extra_quote", ""),
                     verifier_sources=ve.get("extra_sources", []))
        if x["final_status"] == "unverified" and vb and vb["verdict"] in ("accept", "revise") \
                and vb.get("final_year") and vb["final_year"] < x["vera_year"]:
            x.update(final_status="bounded", upper_bound=vb["final_year"], pass_=2,
                     bound_event=p.get("by_year_event", ""), bound_quote=p.get("by_year_quote", ""),
                     bound_urls=p.get("by_year_urls", []), bound_verdict=vb["verdict"],
                     bound_reason=vb.get("reason", ""),
                     verifier_quote=vb.get("extra_quote", ""), verifier_sources=vb.get("extra_sources", []))
    # ---- audit overrides (review workflow; applied when >= 2 of 3 judges supported the change) ----
    x.update(review_change="", review_prev_status="", review_prev_year=None, review_prev_bound=None,
             review_quote="", review_urls=[], review_rationale="", review_judges="")
    o = overrides.get(c["fips"])
    if o and o.get("final_status"):
        x.update(review_prev_status=x["final_status"], review_prev_year=x["final_year"],
                 review_prev_bound=x["upper_bound"], review_change=",".join(o["issue_types"]),
                 review_quote=o["evidence_quote"], review_urls=o["evidence_urls"],
                 review_rationale=o["rationale"], review_judges=f"{o['judge_support']}/3", pass_="audit")
        st = o["final_status"]
        x["confidence"] = "high" if o["judge_support"] == 3 else "medium"   # audit-coded: from judge support
        if st in ("corrected", "confirmed") and o.get("final_year") and o["final_year"] <= 2022:
            x.update(final_status="confirmed" if o["final_year"] == x["vera_year"] else "corrected",
                     final_year=o["final_year"], upper_bound=None)
        elif st == "bounded" and o.get("upper_bound") and o["upper_bound"] < x["vera_year"]:
            x.update(final_status="bounded", final_year=x["vera_year"], upper_bound=o["upper_bound"])
        elif st == "unverified":
            x.update(final_status="unverified", final_year=x["vera_year"], upper_bound=None)
    # ---- audit trail (review + resolution), recorded for every county ----
    rv, rr = _rs.get(c["fips"], {}), _resolved.get(c["fips"], {})
    x.update(audit_review_outcome=rv.get("outcome", ""), audit_review_issues=",".join(rv.get("issue_types", [])),
             audit_review_source_check=rv.get("source_check", ""), audit_review_note=(rv.get("rationale") or "")[:1500],
             audit_resolution=rr.get("disposition", ""), audit_alternative_year=rr.get("alternative_year"),
             audit_alternative_reading=(rr.get("alternative_reading") or "")[:800],
             audit_resolution_note=(rr.get("rationale") or "")[:1500],
             audit_resolution_quote=(rr.get("evidence_quote") or "")[:1500],
             audit_resolution_urls=rr.get("evidence_urls") or [])
    # ---- operative evidence for the FINAL coding (earlier stages' columns are kept for the trail) ----
    if x["final_status"] == "unverified":
        fe = ("", "", [], "none")
    elif x["pass_"] == "audit":
        fe = (x["review_rationale"], x["review_quote"], x["review_urls"], "audit (review_* columns)")
    elif x["final_status"] == "bounded":
        fe = (x["bound_event"], x["bound_quote"] or x["verifier_quote"], x["bound_urls"] or x["verifier_sources"],
              "pass-2 upper bound (bound_* columns)")
    elif x["verdict"] == "revise":
        fe = (x["verifier_reason"], x["verifier_quote"], x["verifier_sources"], "verifier revision (verifier_* columns)")
    else:
        fe = (x["approval_event"], x["evidence_quote"], x["source_urls"],
              f"pass-{x['pass_']} research, verifier-accepted" if x["final_status"] == "corrected"
              else f"pass-{x['pass_']} research")
    x.update(final_event=fe[0], final_quote=fe[1], final_urls=fe[2], final_evidence_source=fe[3])
    er = _ev.get(c["fips"], {}) if x["final_status"] != "unverified" else {}
    x["evidence_readability"], x["evidence_readability_basis"] = er.get("readability", ""), er.get("basis", "")
    x["approved_pre2002_any"] = int(x["final_year"] < 2002 or bool(x["upper_bound"] and x["upper_bound"] < 2002))
    x["vera_entry_questioned"] = int("vera_entry_questionable" in (x["audit_review_issues"] or ""))
    x["shift"] = x["final_year"] - x["vera_year"]
    x["pre2002"] = int(x["final_year"] < 2002)
    rec[c["fips"]] = x

# ---- evidence log ----
cols = ["fips", "id", "state", "county", "first_project", "tooltip", "vera_year", "final_year", "shift",
        "final_status", "pass_", "confidence", "final_event", "final_quote", "final_urls", "final_evidence_source",
        "evidence_readability", "evidence_readability_basis",
        "pre2002", "approved_pre2002_any", "vera_entry_questioned", "upper_bound", "bound_event", "bound_quote", "bound_urls",
        "bound_verdict", "bound_reason", "research_status", "approved_year", "approval_event", "approval_date",
        "evidence_quote", "source_urls", "verdict", "verifier_final_year", "verifier_reason",
        "verifier_quote", "verifier_sources", "first_project_should_change", "notes", "notes_pass2", "review_change", "review_prev_status",
        "review_prev_year", "review_prev_bound", "review_quote", "review_urls", "review_rationale", "review_judges",
        "audit_review_outcome", "audit_review_issues", "audit_review_source_check", "audit_review_note",
        "audit_resolution", "audit_alternative_year", "audit_alternative_reading", "audit_resolution_note",
        "audit_resolution_quote", "audit_resolution_urls"]
with open(os.path.join(root, "1-Data-Management/1-Dataset/first_year_verification.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for x in sorted(rec.values(), key=lambda x: x["fips"]):
        w.writerow({**x, "source_urls": " ; ".join(x["source_urls"]),
                    "verifier_sources": " ; ".join(x["verifier_sources"]),
                    "bound_urls": " ; ".join(x["bound_urls"]),
                    "review_urls": " ; ".join(x["review_urls"]),
                    "audit_resolution_urls": " ; ".join(x["audit_resolution_urls"]),
                    "final_urls": " ; ".join(x["final_urls"])})

# ---- corrected panel (the source panel is left untouched) ----
# Source panel: the tracked jail_construction_cov_exp_incartrend_2002_2022.csv (identical to the
# working copy target.csv the verification started from).
PANELS = [  # (source panel, corrected output); sources are left untouched
    ("jail_construction_cov_exp_incartrend_2002_2022.csv",
     "jail_construction_cov_exp_incartrend_2002_2022_first_year_corrected.csv"),
    ("jail_construction_cov_exp_2002_2022.csv",  # the file 2-Analysis/DiD_exp_analysis.R reads
     "jail_construction_cov_exp_2002_2022_first_year_corrected.csv"),
]
DS = os.path.join(root, "1-Data-Management/1-Dataset")

def defeat_before(x):
    """1 if a Defeated tooltip entry is dated before first_year, 0 if none is dated on/before it,
    NA ('') if the only relevant defeat is in the same year (order unknown)."""
    D = [int(m) for s in x["tooltip"].split(" | ") if "Defeated" in s for m in re.findall(r"\((\d{4})\)", s)]
    if any(y < x["final_year"] for y in D):
        return 1
    if any(y == x["final_year"] for y in D):
        return ""
    return 0


new_cols = ["first_year_vera", "first_year_status", "first_year_confidence", "first_year_pre2002",
            "first_year_upper_bound", "approved_pre2002_any", "first_year_alternative", "first_year_evidence",
            "vera_entry_questioned", "defeat_before_first_year"]
for src, dst in PANELS:
    with open(os.path.join(DS, src), newline="") as fi, open(os.path.join(DS, dst), "w", newline="") as fo:
        rd = csv.DictReader(fi)
        i = rd.fieldnames.index("first_year")
        w = csv.DictWriter(fo, rd.fieldnames[:i + 1] + new_cols + rd.fieldnames[i + 1:], lineterminator="\n")
        w.writeheader()
        for row in rd:
            x = rec.get(row["fips"]) if row["first_year"] else None
            if x:
                row.update(first_year_vera=row["first_year"], first_year=x["final_year"],
                           first_year_status=x["final_status"],
                           first_year_confidence=x["confidence"] if x["final_status"] in ("corrected", "confirmed") else "",
                           first_year_pre2002=x["pre2002"],
                           first_year_upper_bound=x["upper_bound"] if x["upper_bound"] else "",
                           approved_pre2002_any=x["approved_pre2002_any"],
                           # alternative approval year from a judgment call; only for exact codings
                           # (for bounded/unverified judgment calls see the evidence log)
                           first_year_alternative=(x.get("audit_alternative_year") or "")
                           if x["final_status"] in ("corrected", "confirmed") else "",
                           first_year_evidence=x["evidence_readability"],
                           vera_entry_questioned=x["vera_entry_questioned"],
                           defeat_before_first_year=defeat_before(x))
            else:
                row.update({c: "" for c in new_cols})
            w.writerow(row)

json.dump(rec, open(os.path.join(raw, "final_records.json"), "w"), indent=1)
print(Counter(x["final_status"] for x in rec.values()))
print("research:", Counter(x["research_status"] for x in rec.values()))
print("verdicts:", Counter(x["verdict"] for x in rec.values() if x["verdict"]))
print("shifts:", sorted(Counter(x["shift"] for x in rec.values() if x["final_status"] == "corrected").items()))
print("review overrides applied:", sum(1 for x in rec.values() if x["review_change"]))
print("by pass:", Counter((x["final_status"], x["pass_"]) for x in rec.values()))
print("pre2002:", sum(x["pre2002"] for x in rec.values()),
      "first_project flags:", sum(bool(x["first_project_should_change"]) for x in rec.values()))
