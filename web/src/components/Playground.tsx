import { useMemo, useRef, useState } from 'react'
import { presets, recommendAgent, routeCommand, routeQuery, type InspectSkill, type Match } from '../lib/router'
import { Command, CopyButton, Heading, metrics, PackBadges } from './Shared'

function TokenLedger({ bypassed }: { bypassed: boolean }) {
  const { rawDump, compactIndex, routedCli, savingsPercent } = metrics.tokens
  const rows = [
    { label: 'Raw 339-Skill Dump', value: rawDump, percent: '100%' },
    { label: 'Compact Router Index', value: compactIndex, percent: '1.51%' },
    { label: 'Routed CLI Output', value: bypassed ? 0 : routedCli, percent: bypassed ? '0%' : '0.014%' },
  ]
  return (
    <div className="ledger">
      <div className="ledger-title">
        <h3 className="eyebrow">Token budget</h3>
        <strong>{bypassed ? '100.00%' : savingsPercent} saved</strong>
      </div>
      <dl>
        {rows.map(({ label, value, percent }) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value.toLocaleString('en-US')} tokens <span>{percent}</span></dd>
            <dd className="track" aria-hidden="true">{value > 0 && <i style={{ width: (100 * value / rawDump) + '%' }} />}</dd>
          </div>
        ))}
      </dl>
      <p className="fine-print">Reference estimates. The <a href="#proof">v5.0 benchmark</a> measures 155 active guides, two selected guides and a filtered excerpt. The 184 drafts stay offline.</p>
    </div>
  )
}

function Clipping({ match, number, active, inspect }: {
  match: Match; number: number; active: boolean; inspect: InspectSkill
}) {
  const { skill, score, matchedReasons } = match
  return (
    <article className={'clipping' + (active ? ' cited' : '')} id={'citation-' + number}>
      <div className="clip-meta">
        <b>[{number}]</b> {skill.categoryLabel}
        <span className="score">{score}/100</span>
      </div>
      <h4>{skill.slug}</h4>
      <div><PackBadges slugs={skill.packs} /></div>
      <p>{skill.description}</p>
      <ul className="reasons" aria-label="Match reasons">
        {matchedReasons.map(reason => <li key={reason}><mark>{reason}</mark></li>)}
      </ul>
      <button type="button" aria-haspopup="dialog" className="inspect" onClick={() => inspect(skill)}>Inspect SKILL.md footnote →</button>
    </article>
  )
}

// Compose short actions from the selected guides, independent of prompt language.
const actions: Record<string, string> = {
  'dashboard-tables-charts-architecture': 'Structure the dashboard around a dense, sortable table',
  'nextjs-app-router-deep-dive': 'Set the server and client boundaries in Next.js',
  'vercel-react-best-practices': 'Check React rendering costs',
  'mcp-streamable-http-oauth-security': 'Scope OAuth tokens to the MCP server',
  'external-content-sanitizer': 'Screen tool output for prompt injection',
  'fastapi-async-sqlalchemy2-production': 'Validate requests at the FastAPI boundary',
  'drizzle-orm-postgres-performance': 'Inspect joins and PgBouncer connection settings',
  'neon-postgres-branching': 'Rehearse changes on an isolated database branch',
  'database-design': 'Plan indexes and a compatible schema migration',
  'context-engineering-and-subagents': 'Give each agent a focused context window',
  'subagent-driven-development': 'Split independent work into separate tasks',
  'token-optimization-tricks': 'Load only the relevant file excerpts',
  'observability-and-instrumentation': 'Trace requests with OpenTelemetry',
  'terraform-modular-iac': 'Validate Terraform modules and lock remote state',
  'cloud-and-production-deploy': 'Check the production deployment plan',
}

function RoutingDesk({ results, query, inspect }: { results: Match[]; query: string; inspect: InspectSkill }) {
  const [pinned, setPinned] = useState<number | null>(null)
  const [hovered, setHovered] = useState<number | null>(null)
  const role = recommendAgent(query, results[0].skill)
  const active = hovered ?? pinned
  return (
    <>
      <div className="desk-head">
        <div className="brief-text">
          <h3 className="eyebrow">Routing brief</h3>
          <p>
            {results.map(({ skill }, index) => (
              <span key={skill.slug}>
                {index > 0 && ' '}
                {actions[skill.slug] ?? (['Start with ', 'Check ', 'Review '][index] + skill.slug.replaceAll('-', ' '))}
                <sup>
                  <button type="button" aria-label={'Highlight ' + skill.slug} aria-controls={'citation-' + (index + 1)}
                    aria-pressed={pinned === index} onMouseEnter={() => setHovered(index)} onMouseLeave={() => setHovered(null)}
                    onFocus={() => setHovered(index)} onBlur={() => setHovered(null)}
                    onClick={() => {
                      setPinned(index === pinned ? null : index)
                      const clipping = document.getElementById('citation-' + (index + 1))
                      if (clipping && clipping.getBoundingClientRect().bottom > window.innerHeight) {
                        clipping.scrollIntoView({ block: 'center' })
                      }
                    }}>
                    [{index + 1}]
                  </button>
                </sup>.
              </span>
            ))}
          </p>
          <a className="role-ref" href={'#' + role.id}>
            <span>Dual-Brain v3.0</span> {role.role} ↘
          </a>
        </div>
        <TokenLedger bypassed={false} />
      </div>
      <div className="clippings">
        {results.map((match, i) => <Clipping key={match.skill.slug} match={match} number={i + 1} active={active === i} inspect={inspect} />)}
      </div>
    </>
  )
}

export function Playground({ inspect }: { inspect: InspectSkill }) {
  const [query, setQuery] = useState(presets[0][1])
  const input = useRef<HTMLTextAreaElement>(null)
  const { results, bypassed, bypassReason } = useMemo(() => routeQuery(query), [query])
  const command = query.trim() ? routeCommand(query) : ''
  return (
    <section id="playground" aria-label="Live Anti-Token Router" className="chapter">
      <Heading number="01" label="Live Anti-Token Router" title={<>Route a <em>task.</em></>}>
        Describe your task in English or Vietnamese. See which guides match and why. This preview runs in your browser.
      </Heading>
      <div className="workbench">
        <div className="query-line">
          <span className="prompt-glyph" aria-hidden="true">↳</span>
          <textarea ref={input} rows={2} value={query} aria-label="Task prompt to route" placeholder="Describe an engineering task…"
            onChange={event => setQuery(event.target.value)} />
          <button className="clear" type="button" disabled={!query} onClick={() => { setQuery(''); input.current?.focus() }}>Clear</button>
          <CopyButton command={command} label="Copy CLI" />
        </div>
        <div className="presets" role="group" aria-label="Bilingual example prompts">
          {presets.map(([label, prompt]) => (
            <button key={label} title={prompt} aria-pressed={query === prompt} type="button" onClick={() => setQuery(prompt)}>
              {label}
            </button>
          ))}
        </div>
        <div role="status" className="sr-only">{bypassed ? bypassReason : results.length + ' matching guides. ' + results.map(r => r.skill.slug).join(', ')}</div>
        {results.length > 0
          ? <RoutingDesk key={query} results={results} query={query} inspect={inspect} />
          : <div className="desk-head">
              <div className="no-route">
                {bypassed
                  ? <>
                      <h3>Chatter Bypass Gate Triggered <small>({metrics.chatterBypass} Benchmark)</small></h3>
                      <p>{bypassReason}</p>
                      <strong>0 skills mounted · 0 prompt tokens consumed</strong>
                    </>
                  : <><h3>{command ? 'No matching guide.' : 'Ready for a task.'}</h3>
                      <p>Try a framework, a failure mode or one of the six prompts above.</p></>}
              </div>
              <TokenLedger bypassed={bypassed} />
            </div>}
        {command && <Command command={command} />}
      </div>
    </section>
  )
}
