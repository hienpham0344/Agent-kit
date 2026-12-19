import { useEffect, useRef, useState, type ReactNode } from 'react'
import catalog from '../data/catalog.json'

export const { metrics, repoUrl, skills, categories, packs, subagentGroups } = catalog
export const bySlug = new Map(skills.map(skill => [skill.slug, skill]))
export const packName = (slug: string) => slug.replace(/^agents-kit-/, '')

export function Heading({ number, label, title, children }: {
  number: string; label: string; title: ReactNode; children: ReactNode
}) {
  return (
    <header className="section-head">
      <div className="folio"><span>[{number}]</span> {label}</div>
      <h2>{title}</h2>
      <p>{children}</p>
    </header>
  )
}

export function CopyButton({ command, label = 'Copy' }: { command: string; label?: string }) {
  const [status, setStatus] = useState('')
  const timer = useRef<number>()
  const requestId = useRef(0)
  useEffect(() => {
    setStatus('')
    return () => {
      requestId.current++
      window.clearTimeout(timer.current)
    }
  }, [command])

  async function copy() {
    const id = ++requestId.current
    try {
      await navigator.clipboard.writeText(command)
      if (id !== requestId.current) return
      setStatus('Copied ✓')
      window.clearTimeout(timer.current)
      timer.current = window.setTimeout(() => setStatus(''), 1800)
    } catch {
      if (id === requestId.current) setStatus('Select & copy')
    }
  }
  return (
    <span className="copy-wrap">
      <button type="button" className="copy" onClick={copy} disabled={!command} aria-live="polite">
        {!status && <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" aria-hidden="true">
          <rect x="5" y="5" width="9" height="10" rx="1.4" /><path d="M3 11H2V1h9v2" />
        </svg>}
        {status || label}
      </button>
      {status === 'Select & copy' && <textarea aria-label="Copy this command manually" readOnly
        autoFocus onFocus={event => event.currentTarget.select()} value={command} />}
    </span>
  )
}

export function Command({ command }: { command: string }) {
  return (
    <div className="command">
      <code>{command}</code>
      <CopyButton command={command} />
    </div>
  )
}

export function PackBadges({ slugs }: { slugs: string[] }) {
  return slugs.length
    ? slugs.map(slug => <span className="pack-stamp" key={slug}>{packName(slug)}</span>)
    : <span className="standalone">Standalone</span>
}
