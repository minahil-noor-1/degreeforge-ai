import { ArrowDownRight, ArrowRight, ArrowUpRight, BookOpen, CalendarDays, Check, ChevronRight, CircleHelp, Clock3, GraduationCap, Layers3, Sparkles, TrendingUp } from 'lucide-react'
import type { Dashboard } from '../types'
import { PageHeading, PreviewTag, SectionHeading, TextArrow } from '../components/Shared'

interface Props { data: Dashboard; verified: boolean; onPlanner: () => void; onCopilot: () => void }

function MomentumChart({ data }: { data: Dashboard['momentum'] }) {
  const x = [52, 174, 296, 418]
  const y = data.map(item => 180 - (item.gpa - 2.2) * 115)
  const points = data.map((_, i) => `${x[i]},${y[i]}`).join(' ')
  const area = `52,206 ${points} 418,206`
  return <div className="chart-wrap">
    <svg viewBox="0 0 470 240" role="img" aria-label="Synthetic term CGPA chart" preserveAspectRatio="none">
      <defs><linearGradient id="chartFill" x1="0" y1="0" x2="0" y2="1"><stop stopColor="#8e84ff" stopOpacity=".31"/><stop offset="1" stopColor="#8e84ff" stopOpacity="0"/></linearGradient></defs>
      {[34,91,148,205].map(n => <line key={n} x1="42" x2="450" y1={n} y2={n} stroke="#26324b" strokeDasharray="4 7"/>) }
      <polygon points={area} fill="url(#chartFill)" />
      <polyline points={points} fill="none" stroke="#8d8aff" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" />
      {data.map((item,i) => <g key={item.term}><circle cx={x[i]} cy={y[i]} r="6" fill="#a1a0ff" stroke="#151e36" strokeWidth="4"/><text x={x[i]} y={230} textAnchor="middle" fill="#8895b3" fontSize="13">{item.term}</text></g>)}
    </svg>
    <div className="chart-axis"><span>4.00</span><span>3.00</span><span>2.00</span></div>
  </div>
}

export default function Overview({ data, verified, onPlanner, onCopilot }: Props) {
  const s = data.student
  const remaining = s.credits_required - s.credits_earned
  const progress = Math.round(s.credits_earned / s.credits_required * 100)
  const latest=data.momentum.at(-1)
  const previous=data.momentum.at(-2)
  const change=latest&&previous?latest.gpa-previous.gpa:null
  const trend=change===null?'Not available':change>0?'Improving':change<0?'Declining':'Unchanged'
  const changeLabel=change===null?'—':`${change>0?'+':''}${change.toFixed(2)}`
  return <div className="page-stack">
    <PageHeading kicker="YOUR ACADEMIC COMMAND CENTER" title={<span>Make every semester <span className="gradient-type">count.</span></span>} subtitle="One intelligent workspace for academic decisions, course planning, and the path ahead." action={<PreviewTag>{verified ? 'Validated synthetic baseline' : 'Offline example · API not verified'}</PreviewTag>}/>
    <div className="hero-panel">
      <div className="hero-content">
        <div className="hero-kicker"><span className="pulse-gem"/> YOUR DEGREE AT A GLANCE</div>
        <h2>Know where you stand.<br/><em>Plan what comes next.</em></h2>
        <p>Live academic data, course dependencies and validated semester plans in one workspace.</p>
        <div className="hero-actions"><button className="button-primary" onClick={onPlanner}>Explore degree plan <ArrowUpRight size={17}/></button><button className="button-ghost" onClick={onCopilot}>Ask Copilot <ArrowRight size={16}/></button></div>
      </div>
      <div className="hero-visual" aria-label="Synthetic student degree progress">
        <div className="hero-orb-glow"/><div className="progress-orb">
          <svg className="orb-svg" viewBox="0 0 240 240"><circle cx="120" cy="120" r="90" fill="none" stroke="#263756" strokeWidth="12"/><circle cx="120" cy="120" r="90" fill="none" stroke="#8F8BFF" strokeWidth="12" strokeDasharray={`${progress / 100 * 565.5} 565.5`} strokeLinecap="round" transform="rotate(-90 120 120)"/></svg>
          <div className="orb-center"><span>{progress}<sup>%</sup></span><small>DEGREE PROGRESS</small></div>
        </div>
        <span className="orb-label orb-label-top"><Sparkles size={15}/> Current academic progress</span>
        <span className="orb-label orb-label-bottom"><Check size={14}/> {s.credits_earned} credits completed</span>
      </div>
    </div>
    <div className="stat-grid">
      <div className="stat-card"><div className="stat-top"><span>Credits earned</span><span className="stat-icon violet"><GraduationCap size={18}/></span></div><strong>{s.credits_earned}<small> / {s.credits_required}</small></strong><div className="stat-footer"><span className="tiny-positive"><TrendingUp size={13}/> Curriculum tracked</span><span>Synthetic</span></div></div>
      <div className="stat-card"><div className="stat-top"><span>Credits remaining</span><span className="stat-icon blue"><Layers3 size={18}/></span></div><strong>{remaining}<small> credits</small></strong><div className="stat-footer"><span>Verified planning inputs</span><ArrowDownRight size={16}/></div></div>
      <div className="stat-card"><div className="stat-top"><span>Current CGPA</span><span className="stat-icon mint"><TrendingUp size={18}/></span></div><strong>{s.cgpa.toFixed(2)}<small> / 4.00</small></strong><div className="stat-footer"><span className="tiny-positive"><TrendingUp size={13}/> {changeLabel}</span><span>{previous?`Versus ${previous.term}`:'Demo record'}</span></div></div>
      <div className="stat-card"><div className="stat-top"><span>Courses to complete</span><span className="stat-icon amber"><BookOpen size={18}/></span></div><strong>{s.courses_remaining}<small> total</small></strong><div className="stat-footer"><span>Synthetic catalog</span><CircleHelp size={15}/></div></div>
    </div>
    <div className="overview-bottom-grid">
      <div className="surface-card performance-card"><SectionHeading eyebrow="PROGRESS AT A GLANCE" title="Academic momentum" action={<span className="chart-badge"><TrendingUp size={13}/> {trend}</span>}/><p className="surface-subtitle">Cumulative GPA values from the selected synthetic profile.</p><MomentumChart data={data.momentum}/><div className="performance-footer"><div><span className="legend-dot"/> Cumulative GPA</div><span>{data.momentum.length} recorded terms · demo dataset</span></div></div>
      <div className="surface-card roadmap-card"><SectionHeading eyebrow="WHAT'S NEXT" title="Your roadmap" action={<TextArrow onClick={onPlanner}>View planner</TextArrow>}/><p className="surface-subtitle">A {verified ? "rule-validated baseline" : "cached offline example"} covering the remaining {remaining} credits.</p>
        <div className="roadmap-list">{data.roadmap.map((item,index) => <div className="roadmap-item" key={item.semester}><div className={`roadmap-number ${index===0?'roadmap-number-active':''}`}>{index+s.semester}</div><div className="roadmap-item-info"><strong>{item.semester}</strong><span>{item.courses.length} courses · {item.credits} credit hours</span></div><span className="roadmap-credit">{item.credits} CH</span><ChevronRight size={16}/></div>)}</div>
        <div className="roadmap-note"><Clock3 size={16}/><span>{verified ? "This synthetic baseline was independently checked against prerequisite, offering, credit and timetable rules." : "The backend is not yet confirmed; this cached preview does not prove live validation."}</span></div>
      </div>
    </div>
    <div className="bottom-callout"><span><CalendarDays size={17}/> <strong>Rule-checked academic planning</strong> — All records and policies are synthetic; planning is heuristic, not certified optimal.</span><button onClick={onPlanner}>Open scenario lab <ArrowUpRight size={15}/></button></div>
  </div>
}
