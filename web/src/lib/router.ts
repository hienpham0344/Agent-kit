import catalog from '../data/catalog.json' with { type: 'json' }

export type Skill = typeof catalog.skills[number]
export type InspectSkill = (skill: Skill) => void
export type Match = { skill: Skill; score: number; matchedReasons: string[] }
export type Route = { bypassed: boolean; bypassReason: string; results: Match[] }

export const presets = [
  ['EN · Frontend', 'How do we ship a Next.js 16 dashboard table without generic AI card bloat?'],
  ['VI · AppSec & MCP', 'Thiết kế API FastAPI xác thực OAuth và chống prompt injection cho MCP server'],
  ['EN · Postgres & Reliability', 'Fix PostgreSQL N+1 slow queries, PgBouncer pooling, and zero-downtime migrations'],
  ['VI · Token & Swarm', 'Tối ưu token cho coding agent khi repo có hơn 300 skills và điều phối subagents'],
  ['EN · Cloud & Observability', 'Harden Kubernetes deployment with OpenTelemetry distributed tracing and Terraform'],
  ['VI/EN · Chatter Bypass', 'Xin chào! Cảm ơn bạn nhiều nhé, looks good to me!'],
]

const translations = new Map(Object.entries({
  'xac thuc': 'auth oauth authentication', 'chong': 'security defense',
  'toi uu': 'optimization performance', 'co so du lieu': 'database sql',
  'truy van': 'query sql database', 'giao dien': 'ui frontend design interface',
  'kiem thu': 'testing test', 'bao mat': 'security', 'trien khai': 'deploy deployment ci cd',
  'dieu phoi': 'orchestration router subagent', 'thiet ke': 'design',
  'bang mau': 'color palette', 'mau sac': 'color', 'kieu chu': 'typography',
  'bo cuc': 'layout', 'kha nang truy cap': 'accessibility wcag', 'tai lieu': 'document documentation',
  'hieu nang': 'performance', 'quan sat': 'observability', 'giam sat': 'monitoring metrics',
  'tai hien loi': 'reproduce error debugging', 'do tre': 'latency', 'dong goi': 'container packaging',
  'dong thoi': 'concurrency', 'bat dong bo': 'async', 'go loi': 'debug debugging',
  'lo hong': 'vulnerability security', 'du lieu': 'data', 'tac nhan': 'agent', 'phan quyen': 'authorization',
}))
const stop = new Set(('a an and are as at by can do for from how i in into is it me my of on or our please ' +
  'that the this to use using we what when with without you your ship cho co cua de hay hon khi la ' +
  'mot nhung phan toi trong va voi ban ve nay sua').split(' '))

export function normalize(text: string): string {
  return text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D')
    .toLowerCase().replace(/\b(next|node|react)\.js\b/g, '$1js').replace(/\bn\+1\b/g, 'nplusone')
    .replace(/[^a-z0-9]+/g, ' ').trim()
}

const singulars: Record<string, string> = {
  postgresql: 'postgres', k8s: 'kubernetes', reactjs: 'react', apis: 'api',
  testing: 'test', deployed: 'deploy', deploying: 'deploy', deployment: 'deploy',
  optimizing: 'optimization', optimize: 'optimization', tracing: 'trace', queries: 'query',
}
function stem(word: string): string {
  if (Object.hasOwn(singulars, word)) return singulars[word]
  if (word.length < 5 || !/^[a-z]+$/.test(word) || /(ss|us|is|js|css|postgres|kubernetes|devops)$/.test(word)) return word
  if (/[^aeiou]ies$/.test(word)) return word.slice(0, -3) + 'y'
  if (/(sses|xes|zes|ches|shes)$/.test(word)) return word.slice(0, -2)
  return word.replace(/s$/, '')
}

function words(value: string) {
  return normalize(value).split(' ').filter(t => t.length > 1 && !stop.has(t)).map(stem)
}

// One group per query concept. A translation is a set of alternatives for
// the atlas, so "cơ sở dữ liệu" does not require every synonym in one entry.
function concepts(text: string): string[][] {
  let rest = ' ' + normalize(text) + ' '
  const groups: string[][] = []
  for (const [phrase, expansion] of translations) {
    if (!rest.includes(' ' + phrase + ' ')) continue
    groups.push(words(expansion))
    rest = rest.replaceAll(' ' + phrase + ' ', ' ')
  }
  return groups.concat(words(rest).map(term => [term]))
}

const indexed = catalog.skills.map(skill => {
  const fields = {
    slug: skill.slug, stack: skill.stacks.join(' '), alias: skill.aliases.join(' '),
    trigger: skill.explicitTriggers ? skill.triggers.join(' ') : '', keyword: skill.searchTokens.join(' '),
    category: skill.category + ' ' + skill.categoryLabel, description: skill.description,
  }
  const search = normalize(Object.values(fields).join(' '))
  return {
    skill, search, terms: new Set(words(search)),
    fields: Object.entries(fields).map(([key, value]) => ({ key, terms: new Set(words(value)) })),
    phrases: skill.explicitTriggers ? skill.triggers.map(trigger => ({ trigger, phrase: words(trigger).join(' ') })) : [],
  }
})

// Reward precise technology names over widely shared words such as "server".
const frequency = new Map<string, number>()
for (const entry of indexed) {
  for (const term of entry.terms) frequency.set(term, (frequency.get(term) ?? 0) + 1)
}

export function searchSkills(query: string): Skill[] {
  const needle = normalize(query)
  if (!needle) return catalog.skills
  const groups = concepts(needle)
  return indexed.filter(({ search, terms }) => search.includes(needle) ||
    (groups.length > 0 && groups.every(group => group.some(t => terms.has(t) || (t.length > 3 && search.includes(t))))))
    .map(entry => entry.skill)
}

const greetings = /\b(hello|hi|hey|good morning|good afternoon|good evening|how are you|thank you|thanks|thx|lgtm|okay|ok|great|nice|awesome|looks good( to me)?|sounds good|well done|got it|bye|xin chao|chao ban|cam on|ban khoe khong|ban the nao|tam biet|rat tot|duoc roi|dong y|tot lam)\b/g
const trivial = /\b(typo|chinh ta|rename variable|doi ten bien|copyright year|just testing|thoi tiet|weather|tell me a joke|mon an|bua toi)\b/
function bypassReason(query: string) {
  const stripped = query.replace(greetings, ' ')
  const remaining = stripped.replace(/\b(ban|nhieu|nhe|a|lot|very|much|so|there|again|all|everyone|hom|nay|rat|da|roi|thank|you|nha|minh|toi)\b/g, ' ').trim()
  if ((!remaining && stripped !== query) || /^(chao|thank you|yes|no|okey|tuyet voi|how s it going)$/.test(query)) {
    return 'A greeting or acknowledgement needs no engineering guide.'
  }
  if (trivial.test(query) && !/\b(api|auth|oauth|sql|react|python|fastapi|security|mcp|database|deploy|terraform|postgres|javascript|typescript|test suite|bao mat|kiem thu)\b/.test(query)) {
    return 'This local edit or everyday question can stay with the main agent.'
  }
  return ''
}

const weights: Record<string, number> = {
  slug: 18, alias: 12, trigger: 7, stack: 15, keyword: 5, category: 3, description: 2,
}
const broad = new Set(['page', 'image', 'plan', 'auth', 'deploy', 'api', 'design', 'ai', 'agent', 'skill', 'security', 'server', 'test', 'production', 'optimization', 'code', 'data', 'ui', 'app'])

export function routeQuery(input: string): Route {
  const query = normalize(input)
  const reason = query ? bypassReason(query) : ''
  if (!query || reason) return { bypassed: !!reason, bypassReason: reason, results: [] }
  const terms = new Set(concepts(query.replace(greetings, ' ')).flat())
  const phrase = ' ' + words(query).join(' ') + ' '
  const ranked: { skill: Skill; points: number; matchedReasons: string[] }[] = []
  for (const { skill, fields, phrases } of indexed) {
    let points = 0
    const matchedReasons: string[] = []
    if (normalize(skill.slug) === query) {
      points += 70
      matchedReasons.push('slug: ' + skill.slug)
    }
    for (const { trigger, phrase: target } of phrases) {
      if (target && phrase.includes(' ' + target + ' ')) {
        points += target.includes(' ') ? 34 : broad.has(target) ? 5 : 12
        matchedReasons.push('trigger: ' + trigger)
      }
    }
    // Only the strongest field gets credit for a repeated term.
    const seen = new Set<string>()
    for (const field of fields) {
      for (const term of terms) {
        if (seen.has(term) || !field.terms.has(term)) continue
        seen.add(term)
        points += weights[field.key] * (broad.has(term) ? 0.5 : 1)
        if ((field.key === 'slug' || field.key === 'stack') && frequency.get(term) === 1) points += 8
        matchedReasons.push(field.key + ': ' + term)
      }
    }
    if (points >= 2) ranked.push({ skill, points, matchedReasons: [...new Set(matchedReasons)] })
  }
  const results = ranked.sort((a, b) => b.points - a.points || a.skill.index - b.skill.index)
    .slice(0, 3).map(({ skill, points, matchedReasons }) =>
      ({ skill, score: Math.round(100 * points / (points + 12)), matchedReasons }))
  return { bypassed: false, bypassReason: '', results }
}

const agents = catalog.subagentGroups.flatMap(group => group.agents)
export function recommendAgent(input: string, primary: Skill) {
  const terms = new Set(concepts(input).flat())
  const has = (...keys: string[]) => keys.some(k => terms.has(k))
  const category = primary.category
  let id = 'backend_implementer'
  if (has('injection', 'sast', 'oauth', 'auth') || (has('diff') && has('security'))) id = 'appsec_diff_reviewer'
  else if (has('security', 'threat', 'owasp') || category === 'security-threat') id = 'security_auditor'
  else if (has('reproduce', 'race', 'deadlock')) id = 'hard_debugger'
  else if (has('readme', 'documentation', 'guide', 'document') || category === 'documents-media') id = 'technical_writer'
  else if (has('accessibility', 'wcag', 'aria')) id = 'a11y_ux_auditor'
  else if (has('postgres', 'database', 'migration', 'sql')) id = 'database_architect'
  else if (has('debug', 'traceback', 'investigate') && !has('playwright')) id = 'deep_recon_tracer'
  else if (has('color', 'typography', 'critique')) id = 'ui_visual_critic'
  else if (has('playwright', 'viewport')) id = 'browser_qa_runner'
  else if (has('test', 'e2e', 'tdd') || category === 'testing-performance') id = 'qa_automation_engineer'
  else if (has('deploy', 'terraform', 'kubernetes', 'docker') || category === 'cloud-infra') id = 'devops_engineer'
  else if (['frontend-mastery', 'design-uiux', 'web-advanced-graphics', 'mobile-crossplatform'].includes(category)) id = 'frontend_architect'
  else if (primary.slug === 'code-review-excellence' || has('subagent', 'architecture', 'orchestration') || ['architecture-domain', 'planning-grilling'].includes(category)) id = 'architecture_challenger'
  else if (has('performance', 'latency', 'trace')) id = 'performance_engineer'
  return agents.find(agent => agent.id === id)!
}

// Double quotes keep the quickstart readable. A single-quoted shell word
// also protects history expansion for prompts containing an exclamation mark.
export function routeCommand(input: string) {
  const text = input.trim()
  const quoted = text.includes('!') ? "'" + text.replaceAll("'", "'\\''") + "'"
    : '"' + text.replace(/["\\$`]/g, '\\$&') + '"'
  return './bin/agents-kit route ' + (text.startsWith('-') ? '-- ' : '') + quoted
}
