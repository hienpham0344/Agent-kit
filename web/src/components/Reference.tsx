import type { InspectSkill } from '../lib/router'
import { bySlug, Command, Heading, metrics, packs, repoUrl, subagentGroups } from './Shared'

const number = (index: number) => String(index + 1).padStart(2, '0')

export function Packs({ inspect }: { inspect: InspectSkill }) {
  return (
    <section id="packs" className="chapter" aria-label="Domain packs">
      <Heading number="03" label="Modular domain packs" title={<>Seven <em>packs.</em></>}>
        {metrics.packedSkillsCount} distinct skills. Build the packs once, then link the ones your project needs into Antigravity.
      </Heading>
      <div className="volumes">
        {packs.map((pack, i) => (
          <details key={pack.slug} open={i === 0}>
            <summary>
              <span className="stamp">[{number(i)}]</span>
              <h3>{pack.title}</h3>
              <span className="tagline">{pack.tagline}</span>
              <span className="count">{pack.skillCount} skills</span>
              <span className="toggle" aria-hidden="true" />
            </summary>
            <div className="volume">
              <p>{pack.description}</p>
              <div className="members">
                {pack.skills.map(slug => {
                  const skill = bySlug.get(slug)!
                  return <button type="button" aria-haspopup="dialog" key={slug} onClick={() => inspect(skill)}>
                    <span>[{skill.code}]</span> {slug}
                  </button>
                })}
              </div>
              <Command command={pack.installCmd} />
              <Command command={pack.symlinkCmd} />
            </div>
          </details>
        ))}
      </div>
    </section>
  )
}

export function Subagents() {
  return (
    <section id="subagents" className="chapter" aria-label="Dual-Brain subagents">
      <Heading number="04" label="Dual-Brain v3.0" title={<>{metrics.subagentsCount} <em>subagents.</em></>}>
        Gemini coordinates the work and leads UI and browser checks. Codex handles deep recon, architecture, scoped implementation and two-pass review.
      </Heading>
      <div className="planes">
        {subagentGroups.map(group => (
          <div key={group.id}>
            <header>
              <span className="eyebrow">{group.agents.length} profiles</span>
              <h3>{group.title}</h3>
              <p>{group.id === 'codex_offload_profiles' ? 'gpt-6.3-astra · 272k context'
                : group.id === 'gemini_native_roles' ? 'Thin coordinator · UI & browser lead' : 'One domain · On demand'}</p>
            </header>
            {group.agents.map(agent => (
              <details key={agent.id} id={agent.id} className="profile">
                <summary>
                  <strong>{agent.role}</strong><span className="toggle" aria-hidden="true" />
                  <span>{agent.description}</span>
                </summary>
                <div>
                  <p>{agent.whenToUse}</p>
                  <p className="profile-meta">{agent.model} · {agent.mode} · {agent.effort === 'inherit' ? 'Default effort' : agent.effort + ' effort'}</p>
                  <code>{agent.sampleInvoke}</code>
                </div>
              </details>
            ))}
          </div>
        ))}
      </div>
    </section>
  )
}

const steps = [
  ['Clone the kit', 'git clone ' + repoUrl + '.git && cd Agent-kit'],
  ['Route a task', './bin/agents-kit route "React Hook Form Zod validation" --top 2'],
  ['Build the packs', packs[0].installCmd],
  ['Link Core on Linux', packs[0].symlinkCmd],
  ['Run the benchmark', 'python3 tests/benchmark_routing.py'],
]
const proof = [
  ['Active skills', metrics.activeSkills], ['Quarantined', metrics.quarantinedStubs],
  ['Top-1', metrics.top1Accuracy], ['Top-3', metrics.top3Accuracy], ['Agent', metrics.agentAccuracy],
  ['Bypass', metrics.chatterBypass], ['CLI commands', metrics.cliSubcommandsCount],
]
const sources = [
  ['GitHub', ''], ['README.md', '/blob/main/README.md'], ['BOOTSTRAP.md', '/blob/main/BOOTSTRAP.md'],
  ['catalog/skills.json', '/blob/main/catalog/skills.json'], ['tests/benchmark_routing.py', '/blob/main/tests/benchmark_routing.py'],
]

export function Quickstart() {
  return (
    <section id="quickstart" className="chapter" aria-label="CLI quickstart">
      <Heading number="05" label="CLI quickstart" title={<>Run it <em>locally.</em></>}>
        Use Python 3.11 or newer. Run each command in the same shell. Linking a pack is optional and leaves an existing destination intact.
      </Heading>
      <ol className="steps">
        {steps.map(([label, command], i) => (
          <li key={label}>
            <h3><span className="stamp">[{number(i)}]</span>{label}</h3>
            <Command command={command} />
          </li>
        ))}
      </ol>
      <div id="proof">
        <h3 className="eyebrow">v5.0 benchmark proof · <a href={repoUrl + '/blob/main/README.md#token-estimates'} target="_blank" rel="noreferrer">Reference run ↗</a></h3>
        <dl className="proof-strip">
          {proof.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
        </dl>
      </div>
    </section>
  )
}

export function Footer() {
  return (
    <footer>
      <a className="wordmark" href="#hero">agents-kit<sup>5</sup></a>
      <nav aria-label="Repository links">
        {sources.map(([label, path]) => <a key={label} href={repoUrl + path} target="_blank" rel="noreferrer">{label} ↗</a>)}
      </nav>
      <a href="#hero">Back to top ↑</a>
    </footer>
  )
}
