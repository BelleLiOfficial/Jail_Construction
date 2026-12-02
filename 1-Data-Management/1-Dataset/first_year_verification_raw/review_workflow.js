export const meta = {
  name: 'jail-first-year-review',
  description: 'Independent audit of every first_year verification result; proposed changes judged by a 3-lens panel (source, rule, project)',
  phases: [
    { title: 'Review', detail: 'status-specific audit, 6 counties per reviewer' },
    { title: 'Judge', detail: '3 independent lenses per proposed change; apply on 2 of 3' },
  ],
}

const RAW = '/Users/yiyuanli/Documents/Document/Work/Public_Health/Jail_Construction/1-Data-Management/1-Dataset/first_year_verification_raw'
const GROUPS = args.groups
const pad = (i) => String(i).padStart(3, '0')

const CONTEXT = `DATA CONTEXT: For each U.S. county, the Vera Institute "tooltip" lists jail projects as "<type>: <cost> (<year>)" separated by "|"; entries may be Passed (no prefix), "Defeated ..." or "(Pending)". The study variable first_year was originally the year of the county's earliest PASSED entry (the record's vera_year / first_project). We are re-coding first_year as the year that project was FIRST FORMALLY APPROVED. A separate study variable, defeat_before_pass, is 1 if a Defeated entry precedes the passed project. Records have final_status: corrected (exact approval year found, differs from Vera), confirmed (approval year = Vera year), bounded (exact year unknown; proven approved no later than upper_bound < vera_year; first_year stays Vera), unverified (nothing dated found).`

const RULE = `CODING RULE:
- approved_year = the EARLIEST year a governing body (county commission/board of supervisors/fiscal court/quorum court/county legislature or delegation, or a city/regional jail authority) or the voters FORMALLY APPROVED a proposal to build that new jail / jail expansion: a vote or resolution approving the project (incl. CEQA project approval), a bond/sales-tax/millage referendum passing, adoption of a dedicated jail tax, approval of financing (bond resolution, lease-revenue/COP financing), or a vote to apply for a state construction grant with a county match. An approved earlier version of the same facility later revised/re-scoped counts (earlier year). Unrelated earlier projects and defeated votes do not count.
- NOT approval: needs assessments/feasibility studies, officials' statements, hiring an architect/design contract without project approval, site purchase alone, groundbreaking, opening.
- An approval after 2022 cannot be the first approval (Vera lists the project as passed by vera_year).
- UPPER BOUND (bounded status): a dated source proving the project had ALREADY been formally approved/financed by a year (bond issuance, construction contract award, construction under way, explicit "voter-approved" wording). Opening/completion dates are valid but weak bounds.`

const TOOLS = `TOOLS: Use WebFetch to read cited sources (preferred) and AT MOST 2 WebSearch calls per county. Do NOT use any browser-automation tools (claude-in-chrome or similar). Never use proxies, reader services or search-engine scraping. If WebSearch reports a usage/budget limit, stop searching and say so in notes. Never invent quotes: any quote you return must be text you personally read in this session.`

const CHECKLIST = {
  corrected: `For each record (status corrected):
1. SOURCE: WebFetch the cited source(s) (source_urls, then verifier_sources). Confirm the evidence quote exists and that the event's DATE (year) is as coded (final_year). If the primary source is unreadable, use the others.
2. RULE: Is the coded event a FORMAL APPROVAL under the rule (not an excluded event such as design contract, groundbreaking, opening)? Watch the auto_flags.
3. PROJECT: Is it the same project as Vera's tooltip entry for vera_year (facility, scope, cost order of magnitude, timeline)? If the tooltip has several entries, is the right one matched?
4. EARLIER: Use up to 2 WebSearch to look for an even EARLIER formal approval of the same project.
5. DEFEATS: If the tooltip lists Defeated entries in or after the coded year, establish the actual order (dates) of the defeat vs. the approval, and say whether defeat_before_pass logic is affected.
Outcome: "ok" if everything holds; "change" if the year or status should change (give the proposed values and verbatim evidence you read); "concern" if something is noteworthy but you do not propose a change.`,
  confirmed: `For each record (status confirmed: approval year equals Vera's year):
1. SOURCE: WebFetch the cited source(s); confirm the quote and that the approval happened in vera_year.
2. RULE: Is the event a formal approval (not an excluded event)?
3. EARLIER: Up to 2 WebSearch for an EARLIER formal approval of the same project (e.g. a referendum, grant-application vote or bond resolution before the vote cited). Vera years are frequently completion/financing years, so be skeptical.
Outcome: ok / change (e.g. to corrected with an earlier year, or to unverified if the evidence does not support the confirmation) / concern.`,
  bounded: `For each record (status bounded: exact year unknown, upper_bound proven):
1. SOURCE: WebFetch the bound source(s) (bound_urls, verifier_sources); confirm the quote and its date.
2. VALIDITY: Does the evidence really prove the project had already been formally approved/financed by upper_bound (and is it the same project as Vera's tooltip entry)?
3. IMPROVE: From the evidence, notes and up to 2 WebSearch, can you establish an EXACT approval year (→ corrected/confirmed) or a strictly EARLIER proven bound?
Outcome: ok / change (exact year found, earlier bound, or bound invalid → unverified) / concern.`,
  unverified: `For each record (status unverified):
1. MISSED EVIDENCE: Read notes / notes_pass2 / source_urls. Does already-collected material actually support an exact approval year or a proven upper bound below vera_year that was not coded? WebFetch the cited URLs to check.
2. FRESH TRY: Up to 2 WebSearch with an angle the notes have NOT tried (e.g. state auditor/comptroller financial reports with debt notes, bond official statements, referendum results, CEQA/state grant award lists, county minutes PDFs, contractor project pages). Disambiguate same-name counties.
3. VERA ENTRY: Is Vera's entry identifiable at all (e.g. $0.0M / "Amount unknown" / duplicate of another entry)? If the project appears not to exist or to be mis-coded, report a concern of type vera_entry_questionable with your reasoning.
Outcome: change only with dated verbatim evidence you personally read (exact year → corrected/confirmed; bound → bounded); otherwise ok (genuinely unverifiable) or concern.`,
}

const ALL_CHECKLISTS = Object.entries(CHECKLIST).map(([k, v]) => `[${k}]\n${v}`).join('\n\n')

const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    reviews: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          fips: { type: 'string' },
          county: { type: 'string' },
          outcome: { type: 'string', enum: ['ok', 'change', 'concern'] },
          issue_types: {
            type: 'array',
            items: { type: 'string', enum: ['source_mismatch', 'date_error', 'not_formal_approval', 'wrong_project', 'earlier_approval_exists', 'bound_invalid', 'bound_improvable', 'exact_year_found', 'missed_evidence', 'defeat_ordering', 'vera_entry_questionable', 'unsupported_confirmation', 'other'] },
          },
          source_check: { type: 'string', enum: ['verified', 'partially_verified', 'unreadable', 'contradicted', 'not_applicable'] },
          proposed_status: { type: ['string', 'null'], enum: ['corrected', 'confirmed', 'bounded', 'unverified', null] },
          proposed_year: { type: ['integer', 'null'], description: 'proposed exact approval year (first_year) if status corrected/confirmed' },
          proposed_bound: { type: ['integer', 'null'], description: 'proposed upper bound if status bounded' },
          evidence_quote: { type: 'string', description: 'verbatim text you read supporting the proposal or the ok finding' },
          evidence_urls: { type: 'array', items: { type: 'string' } },
          defeat_order_note: { type: 'string', description: 'if tooltip has Defeated entries: their order relative to the approval' },
          rationale: { type: 'string' },
        },
        required: ['fips', 'county', 'outcome', 'issue_types', 'source_check', 'proposed_status', 'proposed_year', 'proposed_bound', 'evidence_quote', 'evidence_urls', 'defeat_order_note', 'rationale'],
      },
    },
  },
  required: ['reviews'],
}

const JUDGE_SCHEMA = {
  type: 'object',
  properties: {
    support: { type: 'boolean' },
    alternative_year: { type: ['integer', 'null'], description: 'if you oppose but believe a different year/bound is correct' },
    quote_read: { type: 'string', description: 'verbatim text you read (empty if none)' },
    reason: { type: 'string' },
  },
  required: ['support', 'alternative_year', 'quote_read', 'reason'],
}

const LENSES = {
  source: 'SOURCE-FIDELITY lens: WebFetch the cited evidence. Does the source really contain the quoted text, and does it really date the event to the proposed year? If you cannot read any supporting source, oppose.',
  rule: 'RULE lens: Under the coding rule, is the proposed event a FORMAL APPROVAL (or, for a bound, valid proof of prior approval), and is the proposed year the EARLIEST supported? Use up to 2 WebSearch to look for an earlier approval that would make the proposal wrong.',
  project: 'PROJECT-IDENTITY lens: Is the proposed evidence about the same project as Vera\'s tooltip entry for vera_year (facility, scope, cost, timeline), not another jail project in the county? Does the proposal stay consistent with the other tooltip entries (Defeated/Pending/other passed) and with defeat ordering?',
}

const reviewPrompt = (i) => `You are auditing results of a research project that dated when U.S. county jail projects were first formally approved. Be rigorous and skeptical; your job is to find errors.

Read ${RAW}/review/r_${pad(i)}.json — {status, records:[...]} with each record's current coding, evidence, verifier notes and auto_flags (machine-detected warnings you must address).

${CONTEXT}

${RULE}

${TOOLS}

Apply the checklist matching the file's "status":

${ALL_CHECKLISTS}

Return one review per record, same order.`

const judgePrompt = (rec, rv, lens) => `You are an independent judge. An auditor proposes changing the coded first-approval year/status of a U.S. county jail project. Decide whether to SUPPORT the proposed change. Default to opposing if the evidence is not solid.

${CONTEXT}

${RULE}

${TOOLS}

${LENSES[lens]}

CURRENT RECORD (JSON): ${JSON.stringify(rec)}

PROPOSED CHANGE (JSON): ${JSON.stringify({ proposed_status: rv.proposed_status, proposed_year: rv.proposed_year, proposed_bound: rv.proposed_bound, issue_types: rv.issue_types, evidence_quote: rv.evidence_quote, evidence_urls: rv.evidence_urls, defeat_order_note: rv.defeat_order_note, rationale: rv.rationale })}`

phase('Review')
let done = 0
const results = await pipeline(
  GROUPS,
  (i) => agent(reviewPrompt(i), { label: `review:r_${pad(i)}`, phase: 'Review', schema: REVIEW_SCHEMA, agentType: 'general-purpose' }),
  async (res, i) => {
    done++
    if (!res) { log(`r_${i}: review failed`); return { group: i, reviews: null, judgments: {} } }
    const changes = res.reviews.filter(r => r.outcome === 'change')
    log(`r_${pad(i)}: ${res.reviews.filter(r => r.outcome === 'ok').length} ok, ${changes.length} change, ${res.reviews.filter(r => r.outcome === 'concern').length} concern — ${done}/${GROUPS.length}`)
    const judgments = {}
    await parallel(changes.flatMap(rv => Object.keys(LENSES).map(lens => async () => {
      const v = await agent(judgePrompt({ fips: rv.fips, county: rv.county, file: `${RAW}/review/r_${pad(i)}.json` }, rv, lens) +
        `\n\nThe full current record for fips ${rv.fips} is in ${RAW}/review/r_${pad(i)}.json — read it first.`,
        { label: `judge:${lens}:${rv.fips}`, phase: 'Judge', schema: JUDGE_SCHEMA, agentType: 'general-purpose' })
      ;(judgments[rv.fips] = judgments[rv.fips] || {})[lens] = v
    })))
    return { group: i, reviews: res.reviews, judgments }
  },
)
return { results }
