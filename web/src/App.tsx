import { useState } from 'react'
import ResearchAgentHeaderFootnote from './components/ResearchAgentHeaderFootnote'
import { Playground } from './components/Playground'
import { Atlas, SkillDrawer } from './components/Atlas'
import { Packs, Subagents, Quickstart, Footer } from './components/Reference'
import type { Skill } from './lib/router'

export default function App() {
  const [selected, setSelected] = useState<Skill | null>(null)
  return (
    <>
      <ResearchAgentHeaderFootnote />
      <div className="showcase">
        <nav className="contents" aria-label="Showcase sections">
          <div className="page-width">
            <a href="#hero" className="wordmark" aria-label="Agents-Kit, back to top">agents-kit<sup>5</sup></a>
            <a href="#playground">Router</a>
            <a href="#catalog">Skills</a>
            <a href="#packs">Packs</a>
            <a href="#subagents">Agents</a>
            <a href="#quickstart">CLI <span aria-hidden="true">↘</span></a>
          </div>
        </nav>
        <div className="page-width">
          <Playground inspect={setSelected} />
          <Atlas inspect={setSelected} />
          <Packs inspect={setSelected} />
          <Subagents />
          <Quickstart />
          <Footer />
        </div>
        {selected && <SkillDrawer skill={selected} dismiss={() => setSelected(null)} />}
      </div>
    </>
  )
}
