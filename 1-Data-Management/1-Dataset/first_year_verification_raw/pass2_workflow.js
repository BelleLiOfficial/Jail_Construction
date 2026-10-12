export const meta = {
  name: 'jail-first-year-pass2',
  description: 'Second, deeper pass on unverified counties: exact first formal approval year or a proven upper bound, adversarially verified',
  phases: [
    { title: 'Research', detail: '4 counties per agent, pass-1 leads, up to 6 searches/county' },
    { title: 'Verify', detail: 'skeptic re-checks every exact year and every upper bound' },
  ],
}

const RAW = '/Users/yiyuanli/Documents/Document/Work/Public_Health/Jail_Construction/1-Data-Management/1-Dataset/first_year_verification_raw'
const GROUPS = args.groups

const RULE = `CODING RULE — "approved_year":
- Target project = the county's first_project, i.e. the tooltip entry whose year equals vera_year (tooltip lists Vera Institute's projects; "|" separates multiple). Vera's year often reflects funding, bond sale, construction start or completion/opening — NOT the decision.
- approved_year = the EARLIEST year a governing body (county commission/board of supervisors/fiscal court/quorum court/county legislature or delegation, or a city/regional jail authority) or the voters FORMALLY APPROVED a proposal to build that new jail / jail expansion: a vote or resolution approving the project, a bond/sales-tax/millage referendum passing, adoption of a jail tax, approval of financing (bond resolution, lease-revenue/COP financing), or a vote to apply for a state construction grant with a county match. An approved earlier version of the same facility later revised/re-scoped counts (use the earlier year). Unrelated earlier projects and defeated votes do not count.
- Do NOT count: needs assessments/feasibility studies, statements by officials, hiring an architect without project approval, site purchase alone, groundbreaking, opening.
- Pre-2002 years are allowed. An approval after 2022 cannot be the first approval (Vera lists the project as passed by vera_year).
- approved_by_year (UPPER BOUND): if you cannot find the exact approval year but a DATED source proves the project had ALREADY been formally approved/funded by some year (e.g. a 2002 budget calling the jail bond "voter-approved", bonds for the jail issued in 2003, construction contract awarded in 2004), record the earliest such proven year as approved_by_year with its own quote and URLs. Construction start / contract award / bond issuance years are valid UPPER BOUNDS (approval must precede them) but never exact approval years.`

const SEARCH_RULE = (n, unit) => `SEARCH BUDGET: WebSearch is capped session-wide and shared with many agents. Use AT MOST ${n} WebSearch calls per ${unit}; prefer WebFetch of specific URLs. You may WebFetch a specific known page's archived copy (https://web.archive.org/web/2005/<url>) when the live page is dead, but never use search engines, proxies, reader or archive services as a substitute for WebSearch. If WebSearch reports the budget/usage limit is exhausted, stop searching and mark remaining items with notes starting "NOT_RESEARCHED".`

const ROW = {
  type: 'object',
  properties: {
    fips: { type: 'string' }, id: { type: 'string' }, county: { type: 'string' }, state: { type: 'string' },
    vera_year: { type: 'integer' },
    approved_year: { type: ['integer', 'null'] },
    approval_event: { type: 'string' },
    approval_date: { type: 'string' },
    evidence_quote: { type: 'string', description: 'VERBATIM quote dating the approval (empty if approved_year null)' },
    source_urls: { type: 'array', items: { type: 'string' } },
    approved_by_year: { type: ['integer', 'null'], description: 'proven upper bound year when exact year unknown (or null)' },
    by_year_event: { type: 'string' },
    by_year_quote: { type: 'string', description: 'VERBATIM dated quote proving the approval had occurred by approved_by_year' },
    by_year_urls: { type: 'array', items: { type: 'string' } },
    confidence: { type: 'string', enum: ['high', 'medium', 'low'] },
    status: { type: 'string', enum: ['confirmed', 'corrected', 'bounded', 'unverified'] },
    first_project_should_change: { type: 'boolean' },
    notes: { type: 'string' },
  },
  required: ['fips', 'id', 'county', 'state', 'vera_year', 'approved_year', 'approval_event', 'evidence_quote', 'source_urls',
    'approved_by_year', 'by_year_event', 'by_year_quote', 'by_year_urls', 'confidence', 'status', 'first_project_should_change', 'notes'],
}
const RESEARCH_SCHEMA = { type: 'object', properties: { rows: { type: 'array', items: ROW } }, required: ['rows'] }
const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          fips: { type: 'string' },
          kind: { type: 'string', enum: ['exact', 'bound'] },
          verdict: { type: 'string', enum: ['accept', 'revise', 'reject'] },
          final_year: { type: ['integer', 'null'] },
          reason: { type: 'string' },
          extra_sources: { type: 'array', items: { type: 'string' } },
          extra_quote: { type: 'string', description: 'verbatim quote the verifier personally read supporting final_year' },
        },
        required: ['fips', 'kind', 'verdict', 'final_year', 'reason', 'extra_sources', 'extra_quote'],
      },
    },
  },
  required: ['verdicts'],
}

const researchPrompt = (i) => `SECOND PASS. A first research pass could not find when these U.S. county jail projects were first formally approved. Dig deeper.

Read the JSON file ${RAW}/pass2/p_${String(i).padStart(3, '0')}.json — counties with fips, id, state, county, first_project, vera_year, tooltip, plus pass1_notes and pass1_urls (leads, dead ends, and wrong-county pitfalls from pass 1 — use them; don't repeat failed queries).

${RULE}

${SEARCH_RULE(6, 'county')}

Source strategies pass 1 under-used — try these:
- Bond disclosures: MSRB EMMA (emma.msrb.org) official statements for jail/detention/justice-center bonds state the authorizing resolution/ordinance date and any referendum date. Search e.g. "<county> County <state> detention center bonds official statement".
- County ACFR/CAFR/annual budget documents (debt notes name the jail bonds and their authorization year); capital improvement plans.
- Election results / Ballotpedia / county clerk pages for jail bond, sales-tax, SPLOST, millage referendums.
- State records: jail standards/inspection boards (e.g. Texas Commission on Jail Standards, state DOC jail construction approvals), California BSCC/AB 900/SB 1022/SB 863 award lists, state bond bank / local government finance board approvals (e.g. Indiana DLGF), Ohio/Kentucky/Georgia county jail funding records.
- Architect/CM/contractor project pages and trade press (Correctional News, ENR, Bond Buyer, Daily Reporter) that date the "county approved" step.
- Local newspapers' own archives and Google-indexed PDFs of commission minutes (search "<county> commission minutes jail <year>").
- Disambiguate same-name counties by adding the county seat or state name to queries.

Status rules:
- corrected: a dated source shows an exact approval year different from vera_year (high-confidence source explicitly dating it, or two independent sources).
- confirmed: a dated source shows the approval year equals vera_year.
- bounded: no exact year, but approved_by_year < vera_year is PROVEN by a dated source (set approved_year null).
- unverified: neither (both years null). Don't guess; don't infer exact years from construction/opening dates.
You may fill approved_by_year alongside an exact approved_year only if it adds information; otherwise null. Every non-null year needs URL(s) and a verbatim quote. Return one row per county, same order, echoing fips/id/county/state/vera_year.`

const verifyPrompt = (rows, i) => `You are a skeptical fact-checker. (Vera tooltips and pass-1 notes for these counties are in ${RAW}/pass2/p_${String(i).padStart(3, '0')}.json — read it to compare project scope/cost.) For each U.S. county jail project below, a researcher claims either an EXACT first formal-approval year (kind "exact") or a proven UPPER BOUND (kind "bound": the approval had already happened by that year). Vera Institute's year is vera_year. Try to REFUTE each claim.

${RULE}

${SEARCH_RULE(2, 'claim')}

Claims (JSON):
${JSON.stringify(rows, null, 1)}

For each: WebFetch the cited sources first. Check (a) the source really contains the quote and the date; (b) for "exact": the event is a FORMAL APPROVAL (vote/resolution/referendum/financing/grant-application vote) of this project, and look for an even EARLIER approval; for "bound": the dated source really proves the project was already approved/funded by that year (bond issuance, contract award, construction start, or explicit "approved" wording dated that year); (c) it is the same project Vera lists (compare scope/cost/facility in tooltip).
Verdict: accept; revise (real but a different year — give final_year plus the verbatim quote you read); reject (unsupported, wrong project, or not proof; final_year=null). If no cited source can be read and nothing corroborates, reject. One verdict per claim, echoing fips and kind. Fill extra_quote with verbatim text you read (empty only on reject).`

const toClaims = (rows) => rows.flatMap(r => {
  const base = { fips: r.fips, county: r.county, state: r.state, vera_year: r.vera_year, notes: r.notes }
  const out = []
  if (r.approved_year && r.approved_year !== r.vera_year)
    out.push({ ...base, kind: 'exact', claimed_year: r.approved_year, event: r.approval_event, quote: r.evidence_quote, urls: r.source_urls })
  if (r.approved_by_year && r.approved_by_year < r.vera_year && !(r.approved_year && r.approved_year <= r.approved_by_year))
    out.push({ ...base, kind: 'bound', claimed_year: r.approved_by_year, event: r.by_year_event, quote: r.by_year_quote, urls: r.by_year_urls })
  return out
})

phase('Research')
let done = 0
const results = await pipeline(
  GROUPS,
  (i) => agent(researchPrompt(i), { label: `pass2:p_${String(i).padStart(3, '0')}`, phase: 'Research', schema: RESEARCH_SCHEMA, agentType: 'general-purpose' }),
  async (res, i) => {
    done++
    if (!res) { log(`p_${i}: research failed`); return { group: i, rows: null, verdicts: [] } }
    const c = {}
    res.rows.forEach(r => { c[r.status] = (c[r.status] || 0) + 1 })
    log(`p_${i}: ${JSON.stringify(c)} — ${done}/${GROUPS.length}`)
    const claims = toClaims(res.rows)
    if (!claims.length) return { group: i, rows: res.rows, verdicts: [] }
    const v = await agent(verifyPrompt(claims, i), { label: `verify2:p_${String(i).padStart(3, '0')}`, phase: 'Verify', schema: VERDICT_SCHEMA, agentType: 'general-purpose' })
    return { group: i, rows: res.rows, verdicts: v ? v.verdicts : null }
  },
)
return { results }
