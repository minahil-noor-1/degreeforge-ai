import {
  AlertCircle, BadgeCheck, BookCheck, CalendarRange,
  CheckCircle2, ChevronDown, Clock3, GitCompareArrows, Info,
  LockKeyhole, Play, RefreshCw, RotateCcw, Search, ShieldCheck, SlidersHorizontal,
  Sparkles, TriangleAlert, Waypoints,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import type { AcademicCatalog, AcademicPlan, AcademicTerm, CourseEligibility, PlanComparison, PlanningOptions } from '../types'
import { fetchPlanComparison, fetchPlanningCatalog } from '../lib/api'
import { PageHeading, PreviewTag } from '../components/Shared'

const DEFAULT: PlanningOptions = { credit_limit: 12, start_term: 6, horizon: 8, unavailable_first_term: [] }

function prettyOffering(rule: string): string {
  if (rule === 'every') return 'Every semester'
  return rule === 'even' ? 'Even-numbered semesters' : 'Odd-numbered semesters'
}

function PlanColumn({ plan, title, subtitle, variant }: { plan: AcademicPlan; title: string; subtitle: string; variant: 'base' | 'revised' }) {
  return <section className={`df-plan-column ${variant}`}>
    <div className="df-plan-title">
      <div><span className="df-small-label">{subtitle}</span><h3>{title}</h3></div>
      <span className={`df-plan-badge ${plan.status === 'complete' ? 'good' : 'caution'}`}>
        {plan.status === 'complete' ? <CheckCircle2 size={13}/> : <TriangleAlert size={13}/>}
        {plan.status === 'complete' ? 'Complete' : plan.status === 'partial' ? 'Partial plan' : 'Blocked'}
      </span>
    </div>
    <div className="df-term-summary"><span><Clock3 size={15}/> {plan.metrics.terms_used} terms</span><span>{plan.metrics.scheduled_credits} CH allocated</span><span>{plan.metrics.last_term === null ? '—' : `Finishes in S${plan.metrics.last_term}`}</span></div>
    <div className="df-plan-terms">
      {plan.semesters.map((term: AcademicTerm) => <div className="df-term" key={term.term}>
        <div className="df-term-heading"><div className="df-term-number">{term.term}</div><div><strong>{term.semester}</strong><span>{term.courses.length} courses</span></div><b>{term.credits}<small> / {plan.scenario.credit_limit} CH</small></b></div>
        <div className="df-term-track"><div style={{width: `${term.credits/plan.scenario.credit_limit*100}%`}}/></div>
        <div className="df-course-list">
          {term.courses.map(c => <div className="df-planned-course" key={c.code}>
            <span className={`df-course-dot ${c.status === 'retake' ? 'retake' : c.category === 'project' ? 'project' : ''}`}/>
            <div><strong>{c.name}</strong><small>{c.code} · {c.credits} CH{c.status === 'retake' ? ' · RETAKE' : ''}</small></div>
          </div>)}
          {term.idle && <p className="df-idle">No eligible offered courses in this semester.</p>}
        </div>
      </div>)}
    </div>
    {plan.unscheduled.length > 0 && <div className="df-unscheduled"><strong><TriangleAlert size={16}/> Not allocated ({plan.unscheduled.length})</strong>
      {plan.unscheduled.slice(0, 8).map(c => <p key={c.code}><b>{c.code}</b> — {c.reason}</p>)}
      {plan.unscheduled.length > 8 && <p>Additional courses omitted; increase the planning horizon.</p>}
    </div>}
    <div className="df-validation"><ShieldCheck size={16}/>{plan.validation.valid ? 'All allocated courses passed independent rule validation' : 'Schedule failed validation'}</div>
  </section>
}

export default function Planner() {
  const [catalog, setCatalog] = useState<AcademicCatalog | null>(null)
  const [result, setResult] = useState<PlanComparison | null>(null)
  const [options, setOptions] = useState<PlanningOptions>(DEFAULT)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState('')
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState<'all' | 'eligible' | 'blocked'>('all')
  const [expanded, setExpanded] = useState<string | null>('CS201')

  const run = useCallback(async (next: PlanningOptions) => {
    setRunning(true)
    setError('')
    try {
      const comparison = await fetchPlanComparison(next)
      setResult(comparison)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Planning request failed.')
      setResult(null)
    } finally {
      setRunning(false)
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    Promise.all([fetchPlanningCatalog(), fetchPlanComparison(DEFAULT)])
      .then(([data, compare]) => { if (!cancelled) { setCatalog(data); setResult(compare) } })
      .catch(e => { if (!cancelled) setError(e instanceof Error ? e.message : 'Backend unavailable.') })
    return () => { cancelled = true }
  }, [])

  const eligible = useMemo(() => result?.eligibility.filter(c => {
    const matches = `${c.name} ${c.code}`.toLowerCase().includes(query.toLowerCase())
    return matches && (filter === 'all' || (filter === 'eligible' ? c.eligible : !c.eligible))
  }) ?? [], [result, query, filter])

  function preset(limit: number, unavailable: string[] = []) {
    const next = { ...options, credit_limit: limit, unavailable_first_term: unavailable }
    setOptions(next)
    void run(next)
  }

  return <div className="page-stack df-studio">
    <PageHeading kicker="DETERMINISTIC ACADEMIC PLANNING" title={<>Decisions backed by <span className="gradient-type">real constraints.</span></>} subtitle="Test semester workloads, course offerings and prerequisite bottlenecks. Every generated plan is checked against the synthetic rule set." action={<PreviewTag>Rule-checked planning</PreviewTag>}/>

    <div className="df-synthetic-notice"><Info size={18}/><span><strong>Demonstration environment:</strong> This is a fully synthetic BS Software Engineering curriculum, not UCP's official policies or a real student record. Search is heuristic: schedules are validated as feasible, but mathematically shortest graduation is not guaranteed.</span></div>

    <div className="surface-card df-workbench">
      <div className="df-workbench-heading"><div className="df-workbench-symbol"><SlidersHorizontal size={20}/></div><div><span className="df-small-label">WHAT-IF SCENARIO LAB</span><h2>Replanning controls</h2><p>Change one or more constraints, then recalculate the full degree pathway.</p></div></div>
      <div className="df-controls-grid">
        <label className="df-field"><span>Maximum credits per term</span><div className="df-select-wrap"><select value={options.credit_limit} onChange={e=>setOptions({...options,credit_limit:Number(e.target.value)})}>{[18,15,12,9,6,3].map(v=><option key={v} value={v}>{v} credit hours</option>)}</select><ChevronDown size={15}/></div></label>
        <label className="df-field"><span>Course unavailable in first term</span><div className="df-select-wrap"><select value={options.unavailable_first_term[0] ?? ''} onChange={e=>setOptions({...options,unavailable_first_term:e.target.value?[e.target.value]:[]})}><option value="">No additional restriction</option>{catalog?.courses.filter(c=>c.status!=='completed').map(c=><option value={c.code} key={c.code}>{c.code} — {c.name}</option>)}</select><ChevronDown size={15}/></div></label>
        <label className="df-field"><span>Planning horizon</span><div className="df-select-wrap"><select value={options.horizon} onChange={e=>setOptions({...options,horizon:Number(e.target.value)})}>{[4,5,6,7,8,9,10].map(v=><option key={v} value={v}>{v} semesters</option>)}</select><ChevronDown size={15}/></div></label>
      </div>
      <div className="df-control-footer"><div className="df-presets"><span>TRY:</span><button disabled={running} onClick={()=>preset(12,[])}>12-credit load</button><button disabled={running} onClick={()=>preset(12,['CS201'])}>Prerequisite disruption</button><button disabled={running} onClick={()=>preset(18,[])}><RotateCcw size={13}/> Reset</button></div><button disabled={running || !catalog} className="button-primary df-run" onClick={()=>void run(options)}>{running?<RefreshCw className="df-spinning" size={17}/>:<Play size={17}/>} {running?'Recalculating…':'Recalculate plan'}</button></div>
    </div>

    {error && <div role="alert" className="df-error"><AlertCircle size={19}/><span>{error}</span><button onClick={()=>void run(options)}>Retry</button></div>}
    {!result && !error && <div className="surface-card df-loading"><RefreshCw className="df-spinning" size={24}/> Loading planning engine…</div>}
    {result && <>
      <div className="df-kpi-row">
        <div className="df-kpi"><span><BookCheck size={16}/> Remaining curriculum</span><strong>{catalog?.student.credits_remaining ?? 48}<small> credits</small></strong><p>{catalog?.courses.filter(c=>c.status!=='completed').length ?? 18} courses to schedule</p></div>
        <div className="df-kpi"><span><CalendarRange size={16}/> Baseline completion</span><strong>{result.baseline.status === 'complete' ? `S${result.baseline.metrics.last_term}` : 'Partial'}</strong><p>18 credits / term · no added restriction</p></div>
        <div className="df-kpi"><span><Waypoints size={16}/> Scenario completion</span><strong>{result.scenario.status === 'complete' ? `S${result.scenario.metrics.last_term}` : 'Partial'}</strong><p>{result.scenario.scenario.credit_limit} credits / term</p></div>
        <div className="df-kpi"><span><GitCompareArrows size={16}/> Schedule changes</span><strong>{result.comparison.changed_courses.length}<small> courses</small></strong><p>{result.comparison.both_complete ? `${result.comparison.last_term_difference === 0 ? 'No change in last semester' : `${result.comparison.last_term_difference! > 0 ? '+' : ''}${result.comparison.last_term_difference} semester shift`}` : 'At least one plan is incomplete'}</p></div>
      </div>

      <div className="df-comparison-intro"><div><span className="df-small-label">SIDE-BY-SIDE COMPARISON</span><h2>Original versus revised plan</h2><p>Both schedules come from the Python solver and pass the same independent course-rule checker.</p></div><span className="df-verified"><BadgeCheck size={16}/> Constraint-verified output</span></div>
      <div className="df-compare-grid"><PlanColumn plan={result.baseline} title="Baseline plan" subtitle="STANDARD 18-CH LIMIT" variant="base"/><PlanColumn plan={result.scenario} title="Replanned scenario" subtitle="YOUR SELECTED CONSTRAINTS" variant="revised"/></div>

      <div className="surface-card df-impact">
        <div className="df-impact-heading"><div><span className="df-small-label">WHY DID THE PLAN CHANGE?</span><h2>Impact analysis</h2></div><span className="df-impact-count">{result.comparison.changed_courses.length} changed course allocations</span></div>
        <div className="df-impact-insight"><Sparkles size={18}/><p>{result.comparison.both_complete ? (result.comparison.last_term_difference===0 ? 'The scenario changes course allocations but does not extend the final semester. Prerequisites and offering dates already constrain the baseline.' : `The revised schedule finishes ${Math.abs(result.comparison.last_term_difference ?? 0)} semester(s) ${result.comparison.last_term_difference! > 0 ? 'later' : 'earlier'} than the baseline. Review the course shifts below to identify the bottlenecks.`) : 'At least one scenario cannot schedule every course within its selected horizon. Remaining courses and reasons are listed beneath the corresponding schedule.'}</p></div>
        {result.comparison.changed_courses.length ? <div className="df-change-table"><div className="df-change-row df-table-head"><span>COURSE</span><span>BEFORE</span><span>AFTER</span><span>SHIFT</span></div>{result.comparison.changed_courses.map(item=><div className="df-change-row" key={item.code}><span><b>{item.code}</b><small>{item.name}</small></span><span>{item.baseline_term===null ? 'Unscheduled' : `S${item.baseline_term}`}</span><span>{item.scenario_term===null ? 'Unscheduled' : `S${item.scenario_term}`}</span><span className={item.shift!==null&&item.shift>0?'df-shift-later':'df-shift-neutral'}>{item.shift===null?'—':item.shift>0?`+${item.shift}`:item.shift}</span></div>)}</div> : <div className="df-empty-change"><CheckCircle2 size={19}/> No course allocations changed under these settings.</div>}
      </div>

      <div className="surface-card df-eligibility">
        <div className="df-eligibility-heading"><div><span className="df-small-label">EXPLAINABLE COURSE RULES</span><h2>Semester {result.scenario.scenario.start_term} eligibility inspector</h2><p>Prerequisites must be completed in an earlier term. Offerings and any temporary exclusions are enforced separately.</p></div><div className="df-eligibility-totals"><span className="df-eligible-chip"><CheckCircle2 size={13}/>{result.eligibility.filter(c=>c.eligible).length} eligible</span><span className="df-blocked-chip"><LockKeyhole size={13}/>{result.eligibility.filter(c=>!c.eligible).length} blocked</span></div></div>
        <div className="df-eligibility-toolbar"><div className="df-search"><Search size={16}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Find a course or code…" aria-label="Find a course"/></div><div className="df-eligibility-filters">{(['all','eligible','blocked'] as const).map(value=><button key={value} className={filter===value?'active':''} onClick={()=>setFilter(value)}>{value[0].toUpperCase()+value.slice(1)}</button>)}</div></div>
        <div className="df-eligibility-list">{eligible.map((course: CourseEligibility) => <div className="df-eligibility-item" key={course.code}>
          <button className="df-eligibility-trigger" onClick={()=>setExpanded(expanded===course.code?null:course.code)} aria-expanded={expanded===course.code}><span className={`df-eligibility-icon ${course.eligible?'allowed':'denied'}`}>{course.eligible?<CheckCircle2 size={17}/>:<LockKeyhole size={17}/>}</span><div><strong>{course.name}{course.status==='retake'&&<span className="df-retake-pill">RETAKE</span>}</strong><small>{course.code} · {course.credits} credits</small></div><span className={`df-rule-state ${course.eligible?'allowed':'denied'}`}>{course.eligible?'ELIGIBLE':'BLOCKED'}</span><ChevronDown className={expanded===course.code?'df-open':''} size={17}/></button>
          {expanded===course.code&&<div className="df-eligibility-detail"><p>{course.reasons.join('. ')}</p><div><span>Prerequisites: <strong>{catalog?.courses.find(c=>c.code===course.code)?.prerequisites.join(', ')||'None'}</strong></span><span>Offering: <strong>{prettyOffering(catalog?.courses.find(c=>c.code===course.code)?.offering||'every')}</strong></span>{course.unlocks.length>0&&<span>Unlocks: <strong>{course.unlocks.join(', ')}</strong></span>}</div></div>}
        </div>)}{eligible.length===0&&<div className="df-empty-change">No courses match the selected filter.</div>}</div>
      </div>

      <div className="df-footer-clarity"><ShieldCheck size={17}/><span><strong>Validation scope:</strong> The Python checker independently verifies prerequisite order, one-time enrollment, offerings, supplied timetable blocks and credit limits. The planning engine does not certify real-world graduation dates, official university policy, or a globally optimal schedule. Agents, RAG and MCP auditing are available in other screens; cross-session memory is available in Memory Studio when an explicit profile is selected.</span></div>
    </>}
  </div>
}
