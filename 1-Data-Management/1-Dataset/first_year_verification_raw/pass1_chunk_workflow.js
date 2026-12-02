export const meta = {
  name: 'jail-first-year-chunk',
  description: 'Research formal approval year for one chunk of counties (search-budget aware) and adversarially verify corrections',
  phases: [
    { title: 'Research', detail: 'agents of ~5 counties, max 3 searches/county' },
    { title: 'Verify', detail: 'skeptic re-checks every corrected year' },
  ],
}

const DIR = '/private/tmp/claude-501/-Users-yiyuanli-Documents-Document-Work-Public-Health-Jail-Construction/e9197355-547b-4244-ada0-4efee2ec96f7/scratchpad'
const chunk = args.chunk            // array of county objects
const priorCorrections = args.verify || []  // corrected rows from earlier runs still needing verification
const PER = 5

const RULE = `CODING RULE — "approved_year":
- Target project = the county's first_project, i.e. the tooltip entry whose year equals vera_year (tooltip lists Vera Institute's projects; "|" separates multiple). Vera's year may reflect funding, bond sale, construction start or completion — NOT necessarily the decision.
- approved_year = the EARLIEST year a governing body (county commission/board of supervisors/fiscal court/quorum court, or city/regional jail authority) or the voters FORMALLY APPROVED a proposal to build that new jail / jail expansion: a vote or resolution approving the project, a bond/sales-tax referendum passing, or approval of financing for it. An approved earlier version of the same facility that was later revised/re-scoped counts (use the earlier year). Unrelated earlier projects do not count. Defeated votes/referenda do not count.
- Do NOT use: needs assessments/feasibility studies, sheriff or commissioner statements, hiring an architect without a project approval, site purchase alone, groundbreaking, construction contract award if an earlier approval exists, opening.
- If approval was before 2002, record the real year (pre-2002 is allowed).
- Multi-project counties: if another PASSED project in the tooltip was actually approved earlier than your approved_year for the target, set first_project_should_change=true and explain in notes.`

const SEARCH_RULE = `SEARCH BUDGET: WebSearch is capped session-wide and shared with other agents. Use AT MOST 3 WebSearch calls per county (WebFetch of specific URLs is fine and preferred for reading sources). Never use curl/wget, proxies, or reader/archive services to work around search limits. If WebSearch reports the budget is exhausted, stop searching and mark remaining counties with notes starting "NOT_RESEARCHED".`

const ROW = {
  type: 'object',
  properties: {
    fips: { type: 'string' }, id: { type: 'string' }, county: { type: 'string' }, state: { type: 'string' },
    vera_year: { type: 'integer' },
    approved_year: { type: ['integer', 'null'] },
    approval_event: { type: 'string' },
    approval_date: { type: 'string' },
    evidence_quote: { type: 'string', description: 'short VERBATIM quote from a source that dates the approval' },
    source_urls: { type: 'array', items: { type: 'string' } },
    confidence: { type: 'string', enum: ['high', 'medium', 'low'] },
    status: { type: 'string', enum: ['confirmed', 'corrected', 'unverified'] },
    first_project_should_change: { type: 'boolean' },
    notes: { type: 'string' },
  },
  required: ['fips', 'id', 'county', 'state', 'vera_year', 'approved_year', 'approval_event', 'evidence_quote', 'source_urls', 'confidence', 'status', 'first_project_should_change', 'notes'],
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
          verdict: { type: 'string', enum: ['accept', 'revise', 'reject'] },
          final_year: { type: ['integer', 'null'] },
          reason: { type: 'string' },
          extra_sources: { type: 'array', items: { type: 'string' } },
          extra_quote: { type: 'string', description: 'verbatim quote supporting final_year that the verifier personally read' },
        },
        required: ['fips', 'verdict', 'final_year', 'reason', 'extra_sources', 'extra_quote'],
      },
    },
  },
  required: ['verdicts'],
}

const researchPrompt = (rows) => `You are verifying when U.S. county jail construction projects were first formally approved.

Counties (JSON):
${JSON.stringify(rows, null, 1)}

${RULE}

${SEARCH_RULE}

For EACH county research with WebSearch and WebFetch (load via ToolSearch "select:WebSearch,WebFetch" if deferred): local newspapers, county commission minutes/agendas, bond/referendum results, state jail/DOC records, architect/contractor project pages. Good queries: "<county> County <state> jail commissioners approve", "<county> County jail bond referendum". Look several years BEFORE vera_year.

Status rules:
- confirmed: a dated source shows approved_year == vera_year.
- corrected: a dated source shows a different approval year. Requires a high-confidence source that explicitly dates the approval, OR two independent sources.
- unverified: no reliable dated evidence (approved_year = null). Don't guess; don't infer from construction/opening dates.
Every non-null approved_year MUST have at least one source URL and a VERBATIM quote containing or clearly tied to the date. Return one row per county, same order, echoing fips/id/county/state/vera_year.`

const verifyPrompt = (rows) => `You are a skeptical fact-checker. A researcher claims these U.S. county jail projects were first formally approved in a year DIFFERENT from the Vera Institute's year (vera_year). Try to REFUTE each.

${RULE}

${SEARCH_RULE.replace('3 WebSearch calls per county', '2 WebSearch calls per claim')}

Claims (JSON):
${JSON.stringify(rows.map(r => ({ fips: r.fips, county: r.county, state: r.state, vera_year: r.vera_year, tooltip: r.tooltip, claimed_approved_year: r.approved_year, approval_event: r.approval_event, evidence_quote: r.evidence_quote, source_urls: r.source_urls, notes: r.notes })), null, 1)}

For each: WebFetch the cited sources first. Check (a) the source really says the quote and dates it; (b) the event is a FORMAL APPROVAL (vote/resolution/referendum/financing), not a study, statement, groundbreaking or opening; (c) it is the same project Vera lists (compare scope/cost in tooltip); (d) whether an even EARLIER formal approval exists.
Verdict: accept (holds); revise (approval real but different year — give final_year + source + verbatim quote you read); reject (unsupported, not a formal approval, or a different project; final_year=null). If no cited source can be read and nothing corroborates, reject. Always fill extra_quote with the verbatim text you personally read that supports your verdict (empty only on reject).`

const groups = []
for (let i = 0; i < chunk.length; i += PER) groups.push(chunk.slice(i, i + PER))

phase('Verify')
const priorP = priorCorrections.length
  ? agent(verifyPrompt(priorCorrections), { label: 'verify:prior', phase: 'Verify', schema: VERDICT_SCHEMA, agentType: 'general-purpose' })
  : Promise.resolve({ verdicts: [] })

phase('Research')
const results = await pipeline(
  groups,
  (g, _, i) => agent(researchPrompt(g), { label: `research:${g[0].county} ${g[0].state}…`, phase: 'Research', schema: RESEARCH_SCHEMA, agentType: 'general-purpose' }),
  async (res, g, i) => {
    if (!res) { log(`group ${i}: research failed`); return { rows: null, verdicts: [] } }
    const corrected = res.rows.filter(r => r.status === 'corrected').map(r => ({ ...r, tooltip: (g.find(c => c.fips === r.fips) || {}).tooltip }))
    log(`group ${i}: ${res.rows.filter(r => r.status === 'confirmed').length} confirmed, ${corrected.length} corrected, ${res.rows.filter(r => r.status === 'unverified').length} unverified`)
    if (!corrected.length) return { rows: res.rows, verdicts: [] }
    const v = await agent(verifyPrompt(corrected), { label: `verify:group ${i}`, phase: 'Verify', schema: VERDICT_SCHEMA, agentType: 'general-purpose' })
    return { rows: res.rows, verdicts: v ? v.verdicts : null }
  },
)
const prior = await priorP
return { results, prior_verdicts: prior ? prior.verdicts : null }
