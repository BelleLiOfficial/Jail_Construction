# first_year verification: raw evidence and pipeline

This folder holds everything behind the corrected `first_year` (the year each county's jail project was first formally approved). The summary is in `4-Tables/first_year_final_report.md`.

## Pipeline (rebuild from saved results; no web access needed)

Run from the repo root:

```sh
R=1-Data-Management/1-Dataset/first_year_verification_raw
python3 $R/consolidate.py $R $R/run3_journal.jsonl $R/run5_journal.jsonl   # pass 1   -> master.json, queue.json
python3 $R/merge_pass2.py $R $R/pass2_run*.output                          # pass 2   -> pass2_master.json, pass2_queue.json
python3 $R/apply_review.py $R $R/review_run*.output                        # audit    -> overrides.json, review_summary.json
python3 $R/apply_resolve.py $R $R/resolve_run*.output                      # resolution round -> overrides.json, judgment_calls.json, resolve_summary.json
python3 $R/build_outputs.py .      # corrected panels + evidence log + final_records.json
python3 $R/write_report.py .       # 4-Tables/first_year_verification_report.md
python3 $R/write_review_report.py .  # 4-Tables/first_year_review_report.md
python3 $R/write_final_report.py .   # 4-Tables/first_year_final_report.md
```

This reproduces the corrected panels, the evidence log and the three reports byte for byte.

`resolve/` holds the frozen resolution-round inputs. `build_resolve_items.py` was run once, after the review round. Do not re-run it when rebuilding: the item numbering would change and no longer match `resolve_run*.output`.

All research, verification, review, judging and resolution were done by LLM agents (Claude, via Claude Code) with web access. Manual spot checks by the orchestrating assistant are listed in `spot_checks.md`.

## Contents

| What | Files |
|---|---|
| County list (536 counties with a passed Vera project) | `batches.json` |
| Pass 1 results (research + skeptic verification) | `partial_run1.json`, `run2a/2b/6a/6b/6c/7.output`, `run3_journal.jsonl`, `run5_journal.jsonl`, `groups/` (inputs) |
| Pass 2 results (deeper research on unverified counties, incl. upper bounds) | `pass2/` (inputs), `pass2_run1-4.output` |
| Audit of all 536 results (reviewer + 3-lens judges) | `review/` (inputs), `review_run1-4.output` |
| Resolution round (concerns, disputed changes) | `resolve/` (inputs, `index.json`), `resolve_run1-4.output` |
| Merged / derived | `master.json`, `queue.json`, `pass2_master.json`, `pass2_queue.json`, `overrides.json`, `review_summary.json`, `resolve_summary.json`, `judgment_calls.json`, `final_records.json`, `todo.json` (pass-1 work queue) |
| Evidence-readability check (which coded years rest on evidence an agent actually read) | `evidence_check/` (inputs), `evidence_readability.json` |
| Pipeline scripts (Python, standard library only) | `consolidate.py`, `merge_pass2.py`, `apply_review.py`, `build_resolve_items.py` (run once; see above), `apply_resolve.py`, `build_outputs.py`, `write_report.py`, `write_review_report.py`, `write_final_report.py` |
| Partial journals saved when the audit was paused (superseded by `review_run*.output`) | `review_journals/` |
| Manual spot checks | `spot_checks.md` |
| Multi-agent research scripts (Claude Code Workflow scripts; re-running repeats the web research) | `pass1_workflow.js`, `pass1_chunk_workflow.js`, `pass2_workflow.js`, `review_workflow.js`, `resolve_workflow.js` |

## Decision rule (summary)

- **Pass 1 and pass 2:**
  - A claimed correction or upper bound was coded only with a dated source URL and a quote, after an independent verifier agent accepted it.
  - Confirmations (approval year equals Vera's) were not sent to a verifier; the audit reviewer checked them.
- **Audit:** a change is applied only if at least 2 of 3 judges support it (source, rule and project lenses). Concerns are settled in a resolution round under the same rule.
- **Not accepted:** an approval after 2022, because Vera already lists the project as passed.
- **Unread evidence:** exact years resting only on unreadable pages or search-engine snippets were downgraded when the audit caught them. This was not perfectly uniform: `evidence_readability.json` (and the `first_year_evidence` column of the corrected panels) flags the coded years whose date was seen only in snippets (`snippet_only`) or only partly read (`mixed`).
