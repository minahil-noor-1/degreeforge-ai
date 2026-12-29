import { useEffect, useMemo, useState } from 'react'
import { AlertCircle, ArrowRight, BookOpen, CheckCircle2, GitBranch, Layers3, LockKeyhole, Network, RefreshCw, Search, ShieldCheck, Waypoints } from 'lucide-react'
import { fetchDependencyGraph } from '../lib/api'
import type { DependencyGraph, DependencyNode } from '../types'
import { PageHeading } from '../components/Shared'

type ViewMode = 'focus' | 'pending'

function collect(seed: string, graph: Map<string, string[]>): Set<string> {
  const seen = new Set<string>()
  const visit = (code: string) => {
    for (const next of graph.get(code) ?? []) {
      if (!seen.has(next)) { seen.add(next); visit(next) }
    }
  }
  visit(seed)
  return seen
}

function buildVisible(catalog: DependencyGraph, selected: string, mode: ViewMode): DependencyNode[] {
  const nodes = new Map(catalog.nodes.map(n => [n.code, n]))
  const downstream = new Map(catalog.nodes.map(n => [n.code, n.unlocks]))
  const upstream = new Map(catalog.nodes.map(n => [n.code, n.prerequisites]))
  let keep: Set<string>
  if (mode === 'pending') {
    keep = new Set(catalog.nodes.filter(n => n.status !== 'completed').map(n => n.code))
    for (const code of [...keep]) for (const requirement of upstream.get(code) ?? []) keep.add(requirement)
  } else {
    keep = new Set([selected, ...collect(selected, upstream), ...collect(selected, downstream)])
  }
  return [...keep].map(code => nodes.get(code)).filter((n): n is DependencyNode => Boolean(n))
}

function GraphCanvas({ graph, nodes, selected, onSelect }: {
  graph: DependencyGraph; nodes: DependencyNode[]; selected: string; onSelect: (code:string)=>void
}) {
  const ranks = [...new Set(nodes.map(n=>n.depth))].sort((a,b)=>a-b)
  const layers = ranks.map(depth=>nodes.filter(n=>n.depth===depth).sort((a,b)=> a.code.localeCompare(b.code)))
  const width = Math.max(720, layers.length * 248 + 36)
  const height = Math.max(330, Math.max(...layers.map(l=>l.length), 1)*88+52)
  const positions = new Map<string, {x:number;y:number}>()
  layers.forEach((layer, i) => {
    const total = layer.length*88-16
    const initial = (height-total)/2
    layer.forEach((n,j)=>positions.set(n.code,{x:24+i*248,y:initial+j*88}))
  })
  const visible = new Set(nodes.map(n=>n.code))
  return <div className="df-graph-scroll" role="region" tabIndex={0} aria-label="Interactive prerequisite network; horizontally scroll to explore">
    <svg className="df-graph-svg" width={width} height={height} viewBox={`0 0 ${width} ${height}`} aria-label="Prerequisite dependency graph">
      <defs><marker id="df-graph-arrow" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0 L7 3.5 L0 7 Z" fill="#687d9f"/></marker></defs>
      {graph.edges.filter(e=>visible.has(e.source)&&visible.has(e.target)).map((edge)=>{
        const a=positions.get(edge.source)!,b=positions.get(edge.target)!
        const startX=a.x+192, endX=b.x
        const startY=a.y+32, endY=b.y+32
        return <path key={`${edge.source}-${edge.target}`} className={edge.source===selected||edge.target===selected?'df-edge-active':'df-edge'} d={`M${startX},${startY} C${startX+28},${startY} ${endX-28},${endY} ${endX},${endY}`} markerEnd="url(#df-graph-arrow)" fill="none" strokeWidth="1.7"/>
      })}
      {nodes.map((n)=>{
        const p=positions.get(n.code)!
        const highlight=n.code===selected
        return <g key={n.code} tabIndex={0} role="button" aria-label={`Select ${n.code}, ${n.name}`} aria-pressed={highlight}
          onClick={()=>onSelect(n.code)} onKeyDown={e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();onSelect(n.code)}}}
          className={`df-graph-node df-graph-node-${n.status} ${highlight?'df-graph-selected':''}`} style={{cursor:'pointer'}}>
          <title>{`${n.code}: ${n.name}. ${n.status}. ${n.downstream_pending_count} downstream courses not completed.`}</title>
          <rect x={p.x} y={p.y} rx={13} width={192} height={66}/>
          <rect x={p.x+10} y={p.y+13} rx={4} width={5} height={40} className="df-graph-strip"/>
          <text x={p.x+25} y={p.y+23} className="df-graph-code">{n.code}</text>
          <text x={p.x+25} y={p.y+41} className="df-graph-name">{n.name.length>25?`${n.name.slice(0,23)}…`:n.name}</text>
          <text x={p.x+25} y={p.y+55} className="df-graph-meta">{n.credits} CH · {n.status === 'retake' ? 'RETAKE' : n.status.toUpperCase()}</text>
        </g>
      })}
    </svg>
  </div>
}

export default function Dependencies({ onPlanner }: { onPlanner:()=>void }) {
  const [graph,setGraph] = useState<DependencyGraph|null>(null)
  const [error,setError] = useState('')
  const [selected,setSelected] = useState('CS201')
  const [search,setSearch] = useState('')
  const [mode,setMode] = useState<ViewMode>('focus')
  const [busy,setBusy] = useState(true)
  const load=()=>{setBusy(true);setError('');fetchDependencyGraph().then(g=>{setGraph(g);if(!g.nodes.some(n=>n.code===selected))setSelected(g.nodes[0]?.code ?? '')}).catch(e=>setError(e.message)).finally(()=>setBusy(false))}
  useEffect(()=>{let active=true;fetchDependencyGraph().then(g=>{if(active){setGraph(g);setSelected(g.nodes.find(n=>n.code==='CS201')?.code ?? g.nodes[0]?.code ?? '')}}).catch(e=>{if(active)setError(e.message)}).finally(()=>{if(active)setBusy(false)});return()=>{active=false}},[])
  const active=graph?.nodes.find(n=>n.code===selected)
  const shown=useMemo(()=>graph?buildVisible(graph,selected,mode):[],[graph,selected,mode])
  const matches=graph?.nodes.filter(n=>`${n.code} ${n.name}`.toLowerCase().includes(search.toLowerCase())).slice(0,10) ?? []
  return <div className="page-stack">
    <PageHeading kicker="INTERACTIVE PREREQUISITE INTELLIGENCE" title={<>Explore every <span className="gradient-type">dependency.</span></>}
      subtitle="Trace the courses that block progression and discover which prerequisites unlock your degree pathway." />
    <div className="df-synthetic-notice"><ShieldCheck size={18}/><span><strong>Synthetic academic graph.</strong> Arrows indicate formal prerequisite relationships—not course eligibility or guaranteed graduation dates. All data comes from the validated local curriculum.</span></div>
    {error&&<div className="df-error" role="alert"><AlertCircle size={17}/>{error}<button onClick={load}>Retry</button></div>}
    {busy&&!graph&&<div className="surface-card df-loading"><RefreshCw className="df-spinning"/> Fetching prerequisite network…</div>}
    {graph&&<>
      <div className="df-graph-metrics">
        <div><span><Layers3 size={15}/> Courses</span><strong>{graph.metrics.total_courses}</strong></div>
        <div><span><GitBranch size={15}/> Prerequisite links</span><strong>{graph.metrics.total_dependencies}</strong></div>
        <div><span><CheckCircle2 size={15}/> Completed</span><strong>{graph.metrics.completed_courses}</strong></div>
        <div><span><LockKeyhole size={15}/> Retakes</span><strong>{graph.metrics.retakes}</strong></div>
      </div>
      <div className="df-graph-layout">
        <section className="surface-card df-graph-main">
          <div className="df-graph-controls">
            <div><span className="df-small-label">COURSE DEPENDENCY MAP</span><h2>Curriculum network</h2><p>Choose a course to reveal its full upstream and downstream chain.</p></div>
            <div className="df-graph-toggle" role="group" aria-label="Graph scope">
              <button className={mode==='focus'?'active':''} onClick={()=>setMode('focus')}>Focused chain</button>
              <button className={mode==='pending'?'active':''} onClick={()=>setMode('pending')}>Pending network</button>
            </div>
          </div>
          <div className="df-graph-legend"><span><i className="done"/> Completed</span><span><i className="retake"/> Retake required</span><span><i className="todo"/> Remaining</span><span><ArrowRight size={14}/> Prerequisite → dependent</span></div>
          <GraphCanvas graph={graph} nodes={shown} selected={selected} onSelect={code=>{setSelected(code);setSearch('')}}/>
          <p className="df-graph-caption"><Network size={14}/> Showing {shown.length} of {graph.metrics.total_courses} courses. Select any node to refocus. Scroll horizontally or vertically for large networks.</p>
        </section>
        <aside className="surface-card df-graph-inspector">
          <div className="df-small-label">COURSE INSPECTOR</div>
          <label className="df-graph-search"><Search size={15}/><input aria-label="Search courses" value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search course / code…" /></label>
          {search&&<div className="df-graph-results">{matches.map(n=><button key={n.code} onClick={()=>{setSelected(n.code);setSearch('');setMode('focus')}}>{n.code}<span>{n.name}</span></button>)}{matches.length===0&&<span>No matching course.</span>}</div>}
          {active&&<>
            <div className="df-graph-selected-head"><span className={`df-graph-course-status ${active.status}`}>{active.status.toUpperCase()}</span><h2>{active.code}</h2><strong>{active.name}</strong><p>{active.credits} credit hours · {active.offering==='every'?'Every term':`${active.offering[0].toUpperCase()}${active.offering.slice(1)} terms`}</p></div>
            <div className="df-graph-info"><span>Direct prerequisites</span>{active.prerequisites.length?active.prerequisites.map(code=><button key={code} onClick={()=>{setSelected(code);setMode('focus')}}><BookOpen size={14}/>{code}<ArrowRight size={13}/></button>):<p>No prerequisites</p>}</div>
            <div className="df-graph-info"><span>Directly unlocks</span>{active.unlocks.length?active.unlocks.map(code=><button key={code} onClick={()=>{setSelected(code);setMode('focus')}}><Waypoints size={14}/>{code}<ArrowRight size={13}/></button>):<p>No direct dependents</p>}</div>
            <div className="df-graph-impact"><strong>{active.downstream_pending_count}</strong><span>not-yet-completed downstream courses depend on this course, directly or indirectly.</span></div>
            <button className="button-primary df-graph-action" onClick={onPlanner}>Evaluate semester eligibility <ArrowRight size={16}/></button>
            <p className="df-graph-caption">A dependency is a structural relationship. Eligibility additionally depends on completed credits, semester offerings, timetable and policies.</p>
          </>}
        </aside>
      </div>
    </>}
  </div>
}
