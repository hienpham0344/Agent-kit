import { useLayoutEffect, useRef, useState } from 'react'
import { routeCommand, searchSkills, type InspectSkill, type Skill } from '../lib/router'
import { categories, Command, Heading, metrics, PackBadges, packs, repoUrl } from './Shared'

function Filters({ label, selected, choose, options }: {
  label: string; selected: string; choose: (id: string) => void
  options: { id: string; label: string; count?: number }[]
}) {
  return (
    <div className="filters" role="group" aria-label={label}>
      <span className="eyebrow">{label}</span>
      <div>
        {options.map(option => (
          <button key={option.id} type="button" aria-pressed={option.id === selected} onClick={() => choose(option.id)}>
            {option.label}{option.count !== undefined && <span> ({option.count})</span>}
          </button>
        ))}
      </div>
    </div>
  )
}

function Tags({ values }: { values: string[] }) {
  return <span className="tags">{values.map(value => <span key={value}>{value}</span>)}</span>
}

export function Atlas({ inspect }: { inspect: InspectSkill }) {
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('')
  const [pack, setPack] = useState('')
  const search = useRef<HTMLInputElement>(null)
  const filtered = searchSkills(query).filter(skill =>
    (!category || skill.category === category) &&
    (!pack || (pack === 'standalone' ? !skill.packs.length : skill.packs.includes(pack))))
  const reset = () => {
    setQuery('')
    setCategory('')
    setPack('')
    search.current?.focus()
  }

  return (
    <section className="chapter" id="catalog" aria-label="Skill atlas">
      <Heading number="02" label="Skill atlas" title={<>All {metrics.activeSkills} <em>skills.</em></>}>
        Search the verified catalog or narrow it by category and pack. Open a row for triggers, commands and the original guide.
      </Heading>
      <div className="search-line">
        <svg width="21" height="21" viewBox="0 0 24 24" stroke="currentColor" fill="none" strokeWidth="1.6" aria-hidden="true">
          <circle cx="10" cy="10" r="7" /><path d="m15 15 6 6" />
        </svg>
        <input ref={search} aria-label="Search verified skills" type="text" value={query}
          placeholder="Search 155 verified skills by slug, trigger, stack, or Vietnamese/English keyword..."
          onChange={event => setQuery(event.target.value)} />
        <button className="clear" type="button" disabled={!query} onClick={() => { setQuery(''); search.current?.focus() }}>Clear</button>
      </div>
      <Filters label="Category" selected={category} choose={setCategory}
        options={[{ id: '', label: 'All', count: metrics.activeSkills }, ...categories]} />
      <Filters label="Domain pack" selected={pack} choose={setPack} options={[
        { id: '', label: 'All Packs' },
        ...packs.map(p => ({ id: p.slug, label: p.title, count: p.skillCount })),
        { id: 'standalone', label: 'Standalone', count: metrics.activeSkills - metrics.packedSkillsCount },
      ]} />
      <div className="summary">
        <p role="status">Showing <b>{filtered.length} of {metrics.activeSkills}</b> verified skills · {metrics.quarantinedStubs} stubs quarantined in <code>_incubator</code></p>
        {(query || category || pack) && <button className="reset" type="button" onClick={reset}>Reset</button>}
        <a href="#packs">Skip to packs ↓</a>
      </div>
      {filtered.length ? (
        <ol className="skill-ledger">
          {filtered.map(skill => (
            <li key={skill.slug}>
              <button className="skill-row" type="button" onClick={() => inspect(skill)} aria-haspopup="dialog">
                <span className="stamp">[{skill.code}]</span>
                <span className="skill-name">
                  <strong>{skill.slug}</strong>
                  <span className="meta">{skill.categoryLabel} <PackBadges slugs={skill.packs} /></span>
                </span>
                <span className="skill-desc">
                  {skill.description}
                  {skill.stacks.length > 0 && <Tags values={skill.stacks} />}
                </span>
                <span className="arrow" aria-hidden="true">↗</span>
              </button>
            </li>
          ))}
        </ol>
      ) : (
        <div className="no-matches">
          <h3>No skill matches these filters.</h3>
          <button type="button" onClick={reset}>Show all {metrics.activeSkills} skills ↺</button>
        </div>
      )}
    </section>
  )
}

export function SkillDrawer({ skill, dismiss }: { skill: Skill; dismiss: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  useLayoutEffect(() => {
    const before = document.activeElement
    const panel = dialog.current!
    panel.showModal()
    return () => {
      panel.close()
      if (before instanceof HTMLElement) before.focus({ preventScroll: true })
    }
  }, [])

  const included = packs.filter(pack => skill.packs.includes(pack.slug))
  return (
    <dialog ref={dialog} className="skill-dialog" role="dialog" aria-modal="true" aria-labelledby="skill-title"
      onCancel={event => { event.preventDefault(); dismiss() }}
      onClick={event => { if (event.target === event.currentTarget) dismiss() }}>
      <div className="sheet">
        <header>
          <span className="eyebrow">[{skill.code}] · {skill.categoryLabel}</span>
          <button type="button" onClick={dismiss} aria-label="Close skill footnote">Close ×</button>
        </header>
        <h2 id="skill-title">{skill.slug}</h2>
        <p>{skill.description}</p>
        <a className="source-link" href={repoUrl + '/blob/main/' + skill.path} target="_blank" rel="noreferrer">Read SKILL.md on GitHub ↗</a>
        <h3>{skill.explicitTriggers ? 'Activation triggers' : 'Suggested routing phrase'}</h3>
        <ul>{skill.triggers.map(trigger => <li key={trigger}>{trigger}</li>)}</ul>
        <Command command={routeCommand(skill.triggers[0])} />
        <h3>Aliases</h3>
        {skill.aliases.length ? <Tags values={skill.aliases} /> : <p>Use the skill slug.</p>}
        <h3>Stacks</h3>
        {skill.stacks.length ? <Tags values={skill.stacks} /> : <p>No stack tags listed.</p>}
        <h3>Domain packs</h3>
        {included.length ? included.map(pack => (
          <div key={pack.slug}>
            <p><PackBadges slugs={[pack.slug]} /> Build the packs, then link {pack.title} from the kit directory.</p>
            <Command command={pack.installCmd} />
            <Command command={pack.symlinkCmd} />
          </div>
        )) : <>
          <p>Standalone guide. Route it on demand from the kit checkout or set PROJECT to your app directory to preview an installation.</p>
          <Command command={'./bin/agents-kit install "${PROJECT:?}" --preset auto --host antigravity --backup --dry-run'} />
        </>}
      </div>
    </dialog>
  )
}
