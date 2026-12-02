export const meta = {
  name: 'jail-first-year-resolve',
  description: 'Resolve audit concerns and dissented changes: resolver proposes keep/change/judgment-call; changes need 2 of 3 lens judges',
  phases: [
    { title: 'Resolve', detail: 'one resolver per open item' },
    { title: 'Judge', detail: '3 independent lenses per proposed change' },
  ],
}

const RAW = '/Users/yiyuanli/Documents/Document/Work/Public_Health/Jail_Construction/1-Data-Management/1-Dataset/first_year_verification_raw'
const ITEMS = args.items          // list of item ids (ints) -> resolve/q_XXX.json
const pad = (i) => String(i).padStart(3, '0')

const CONTEXT = `DATA CONTEXT: For each U.S. county, the Vera Institute "tooltip" lists jail projects as "<type>: <cost> (<year>)" separated by "|"; entries may be Passed (no prefix), "Defeated ..." or "(Pending)". The study variable first_year was originally the year of the county's earliest PASSED entry (vera_year). It is being re-coded as the year that project was FIRST FORMALLY APPROVED. Statuses: corrected (exact approval year found, differs from Vera), confirmed (approval year = Vera year), bounded (exact year unknown; proven approved no later than upper_bound < vera_year; first_year stays the Vera year), unverified (nothing dated found; first_year stays the Vera year).`

const RULE = `CODING RULE:
- approved_year = the EARLIEST year a governing body (county commission/board of supervisors/fiscal court/quorum court/county legislature or delegation, or a city/regional jail authority) or the voters FORMALLY APPROVED a proposal to build that new jail / jail expansion: a vote or resolution approving the project (incl. CEQA project approval), a bond/sales-tax/millage referendum passing, adoption of a dedicated jail tax, approval of financing (bond resolution, lease-revenue/COP financing), or a vote to apply for a state construction grant with a county match. An approved earlier version of the same facility later revised/re-scoped counts (earlier year). Unrelated earlier projects and defeated votes do not count.
- NOT approval: needs assessments/feasibility studies, officials' statements, hiring an architect/design contract without project approval, site purchase alone, groundbreaking, opening. A construction-contract award, bid award, or bond ISSUANCE is evidence the project was already approved, i.e. an UPPER BOUND, not an exact approval year (unless the same body's approval of the project/financing is shown in that same year).
- An approval after 2022 cannot be the first approval.
- UPPER BOUND (bounded): a dated source proving the project had ALREADY been formally approved/financed by a year.
- Unverifiable sources: an exact year that rests only on unreadable sources or search snippets with no readable corroboration should be downgraded (to bounded if a readable dated source proves an upper bound, else unverified).`

const TOOLS = `TOOLS: WebFetch to read sources (preferred); AT MOST 4 WebSearch calls in total. Do NOT use browser-automation tools (claude-in-chrome or similar), proxies, reader services or search-engine scraping. Any quote you return must be text you personally read in this session.`

const RESOLVE_SCHEMA = {
  type: 'object',
  properties: {
    fips: { type: 'string' },
    disposition: { type: 'string', enum: ['keep', 'change', 'judgment_call'] },
    proposed_status: { type: ['string', 'null'], enum: ['corrected', 'confirmed', 'bounded', 'unverified', null] },
    proposed_year: { type: ['integer', 'null'] },
    proposed_bound: { type: ['integer', 'null'] },
    alternative_year: { type: ['integer', 'null'], description: 'for judgment_call: the year a stricter/looser reading would give' },
    alternative_reading: { type: 'string', description: 'for judgment_call: what reading gives the alternative year' },
    evidence_quote: { type: 'string' },
    evidence_urls: { type: 'array', items: { type: 'string' } },
    rationale: { type: 'string' },
  },
  required: ['fips', 'disposition', 'proposed_status', 'proposed_year', 'proposed_bound', 'alternative_year', 'alternative_reading', 'evidence_quote', 'evidence_urls', 'rationale'],
}
const JUDGE_SCHEMA = {
  type: 'object',
  properties: {
    support: { type: 'boolean' },
    alternative_year: { type: ['integer', 'null'] },
    quote_read: { type: 'string' },
    reason: { type: 'string' },
  },
  required: ['support', 'alternative_year', 'quote_read', 'reason'],
}
const LENSES = {
  source: 'SOURCE-FIDELITY lens: WebFetch the cited evidence. Does the source really contain the quoted text and date the event to the proposed year? If you cannot read any supporting source, oppose (unless the proposal is a downgrade to unverified/bounded BECAUSE sources are unreadable — then check that claim).',
  rule: 'RULE lens: Under the coding rule, is the proposed status/year correct — a FORMAL APPROVAL (or valid bound), and the EARLIEST supported? Use up to 2 WebSearch to test for an earlier approval.',
  project: 'PROJECT-IDENTITY lens: Is the evidence about the same project as Vera\'s tooltip entry for vera_year (facility, scope, cost, timeline), and consistent with the other tooltip entries and defeat ordering?',
}

const resolvePrompt = (i) => `You are the final resolver for one disputed record in a research audit that dates when U.S. county jail projects were first formally approved.

Read ${RAW}/resolve/q_${pad(i)}.json. It contains: "record" (current coding and all evidence so far), "review" (an auditor's finding — a concern or an applied change), and "judge_votes" (if any, independent judges' votes, including dissents).

${CONTEXT}

${RULE}

${TOOLS}

Task: settle the open question. Investigate (read sources; search if needed) and choose:
- keep: current coding is right (explain why the concern does not hold).
- change: coding should change — give proposed_status and proposed_year (corrected/confirmed) or proposed_bound (bounded), with verbatim evidence you read. This will be checked by three judges.
- judgment_call: the coding follows the rule but a reasonable alternative reading gives a different year — keep the current coding and give alternative_year + alternative_reading.
Be decisive and evidence-based; do not change without evidence you personally read.`

const judgePrompt = (i, rv, lens) => `You are an independent judge. A resolver proposes changing the coded first-approval year/status of a U.S. county jail project. Decide whether to SUPPORT it; default to opposing if the evidence is not solid.

Read ${RAW}/resolve/q_${pad(i)}.json first (current record, auditor finding, earlier votes).

${CONTEXT}

${RULE}

${TOOLS}

${LENSES[lens]}

PROPOSED CHANGE (JSON): ${JSON.stringify(rv)}`

phase('Resolve')
const results = await pipeline(
  ITEMS,
  (i) => agent(resolvePrompt(i), { label: `resolve:q_${pad(i)}`, phase: 'Resolve', schema: RESOLVE_SCHEMA, agentType: 'general-purpose' }),
  async (rv, i) => {
    if (!rv) return { item: i, resolution: null, votes: {} }
    const votes = {}
    if (rv.disposition === 'change') {
      await parallel(Object.keys(LENSES).map(lens => async () => {
        votes[lens] = await agent(judgePrompt(i, rv, lens), { label: `judge:${lens}:q_${pad(i)}`, phase: 'Judge', schema: JUDGE_SCHEMA, agentType: 'general-purpose' })
      }))
    }
    log(`q_${pad(i)} ${rv.fips}: ${rv.disposition}${rv.disposition === 'change' ? ' — support ' + Object.values(votes).filter(v => v && v.support).length + '/3' : ''}`)
    return { item: i, resolution: rv, votes }
  },
)
return { results }
