import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { Activity, AlertTriangle, ArrowRight, BarChart3, CalendarRange, CheckCircle2, Clock3, FileDown, GraduationCap, HelpCircle, Info, Layers, RefreshCw, ShieldCheck, Sparkles, Users, Warehouse } from 'lucide-react'
import type { OperationsReport, ReportTeacher, SavedPlanVersion, FacultyVersion } from '../types'
import { downloadOperationsReport, fetchFacultyVersions, fetchOperationsReport, fetchSavedPlanVersions } from '../lib/api'

type Props={onStudio:()=>void;onAsk:(prompt:string)=>void;onHelp:(topic?:'insights'|'academic-report'|'faculty-report'|'rooms-report')=>void}
type Area='academic'|'faculty'|'facilities'
type SourceSelection={academic_version?:string;faculty_version?:string}
const ACCENTS=['#A79BFA','#60BADC','#56CDB3','#EDBB83','#C28DDC','#92A5EB']
const percent=(v:number|null)=>v===null?'Not set':`${v.toFixed(1)}%`
const clamp=(n:number)=>Math.min(100,Math.max(0,n))

function Bar({value,max,color='#9D91FA',showLabel=true}:{value:number;max:number;color?:string;showLabel?:boolean}){
  return <div className="p11-track" role="img" aria-label={`${value} of ${max}`}>
    <div className="p11-fill" style={{width:`${clamp(max?100*value/max:0)}%`,background:color}}/>
    {showLabel&&<small>{value}/{max}</small>}
  </div>
}
function Metric({label,value,detail,icon}:{label:string;value:string|number;detail:string;icon:ReactNode}){
  return <div className="surface-card p11-metric"><span className="p11-metric-icon">{icon}</span><div><small>{label}</small><strong>{value}</strong><span>{detail}</span></div></div>
}
function SemesterChart({report}:{report:OperationsReport}){
  const terms=report.academic.term_loads
  const max=Math.max(1,...terms.map(t=>t.credits))
  return <div className="p11-semester-chart" role="img" aria-label={`Credit loads by semester: ${terms.map(t=>`Semester ${t.term}, ${t.credits} credits`).join('; ')}`}>
    {terms.map(t=><div key={t.term} className="p11-term"><strong>{t.credits}</strong><div className="p11-term-track"><div className="p11-term-bar" style={{height:`${clamp(100*t.credits/max)}%`}}/></div><small>S{t.term}</small></div>)}
  </div>
}
function FacultyTable({teachers}:{teachers:ReportTeacher[]}){
  const [sort,setSort]=useState<'hours'|'load'|'preference'>('hours')
  const ordered=useMemo(()=>[...teachers].sort((a,b)=>sort==='hours'?b.hours-a.hours:sort==='load'?b.utilization_percentage-a.utilization_percentage:(b.has_explicit_preferences?b.preference_match_percentage??-1:-1)-(a.has_explicit_preferences?a.preference_match_percentage??-1:-1)),[teachers,sort])
  return <div className="p11-table-section">
    <div className="p11-table-tools"><span className="p11-overline">INSTRUCTOR DETAILS</span><label>Order by <select aria-label="Sort instructor workload" value={sort} onChange={e=>setSort(e.target.value as typeof sort)}><option value="hours">Teaching hours</option><option value="load">Load utilization</option><option value="preference">Preference match</option></select></label></div>
    <div className="p11-table-scroll"><table className="p11-table"><thead><tr><th>Instructor</th><th>Hours / capacity</th><th>Utilization</th><th>Preference match</th><th>Misses (subject/day/time)</th></tr></thead><tbody>{ordered.map(t=><tr key={t.id}><td><strong>{t.name}</strong><small>{t.specialization}</small></td><td>{t.hours} / {t.capacity} h</td><td><div className="p11-cellbar"><Bar value={t.hours} max={t.capacity} showLabel={false}/><strong>{percent(t.utilization_percentage)}</strong></div></td><td>{!t.has_explicit_preferences?'Not configured':t.hours?percent(t.preference_match_percentage):'No assigned meetings'}</td><td>{t.subject_misses} / {t.day_misses} / {t.time_misses}</td></tr>)}</tbody></table></div>
  </div>
}
function Heatmap({report}:{report:OperationsReport}){
  const cells=report.faculty.heatmap
  const days=[...new Set(cells.map(c=>c.day))]
  const slots=[...new Set(cells.map(c=>c.slot))]
  const map=new Map(cells.map(c=>[`${c.day}:${c.slot}`,c]))
  return <div className="p11-heatwrap"><div className="p11-heatmap" role="table" aria-label="Weekly room utilization by day and timeslot">
    <div role="columnheader" className="p11-heat-label">Time</div>
    {days.map(day=><div className="p11-heat-day" role="columnheader" key={day}>{day}</div>)}
    {slots.map(slot=><div role="row" className="p11-heatrow" key={slot}>
      <div role="rowheader" className="p11-heat-label">{slot}</div>
      {days.map(day=>{const c=map.get(`${day}:${slot}`);const pct=c?.utilization_percentage??null;return <div role="cell" key={day} className="p11-heat-cell" style={{background:pct===null?'#182238':`rgba(139,126,237,${.10+.78*pct/100})`}} tabIndex={0} aria-label={`${day} ${slot}: ${c?.occupied_rooms??0} of ${c?.available_rooms??0} available rooms occupied`} title={`${day} ${slot}: ${c?.occupied_rooms??0}/${c?.available_rooms??0} available rooms (${pct===null?'Not available':pct+'%'})`}>{c?.available_rooms?`${Math.round(pct??0)}%`:'—'}</div>})}
    </div>)}
  </div></div>
}
function AcademicView({report,onStudio}:{report:OperationsReport;onStudio:()=>void}){
  const a=report.academic
  const max=Math.max(1,...a.categories.map(c=>c.credits))
  return <div className="p11-view">
    <div className="p11-metrics">
      <Metric label="Degree completion" value={`${a.progress_percentage}%`} detail={`${a.credits_earned} of ${a.credits_required} credits`} icon={<GraduationCap size={21}/>}/>
      <Metric label="Credits remaining" value={a.credits_remaining} detail={`${a.courses_remaining} unfinished courses`} icon={<Layers size={21}/>}/>
      <Metric label="Proposed final term" value={a.last_scheduled_term===null?'—':`S${a.last_scheduled_term}`} detail={a.complete?'Complete academic plan':'Draft — check missing courses'} icon={<CalendarRange size={21}/>}/>
      <Metric label="Retakes" value={a.courses_to_retake} detail="Recorded failed courses to repeat" icon={<Activity size={21}/>}/>
    </div>
    <div className="p11-two-col">
      <section className="surface-card p11-panel"><div className="p11-panel-head"><div><span className="p11-overline">TERM PROGRESSION</span><h2>Credit workload</h2><p>Per-semester credits in the selected plan</p></div><BarChart3 size={20}/></div><SemesterChart report={report}/></section>
      <section className="surface-card p11-panel"><div className="p11-panel-head"><div><span className="p11-overline">COURSE DISTRIBUTION</span><h2>Remaining by category</h2><p>Unfinished credits from the academic catalog</p></div><GraduationCap size={20}/></div><div className="p11-cat-list">{a.categories.map((c,i)=><div className="p11-cat" key={c.category}><div><strong>{c.category.replaceAll('_',' ')}</strong><small>{c.credits} credits · {c.courses} courses</small></div><Bar value={c.credits} max={max} color={ACCENTS[i%ACCENTS.length]} showLabel={false}/></div>)}</div></section>
    </div>
    <section className="surface-card p11-panel"><div className="p11-panel-head"><div><span className="p11-overline">PLAN INTEGRITY</span><h2>Selected academic source</h2><p>{a.source.name} · {a.status}</p></div><button className="v8-outline-btn" onClick={onStudio}>Open plan builder <ArrowRight size={15}/></button></div>{a.violations.length>0?<div className="p11-issue-list">{a.violations.slice(0,8).map((v,i)=><p key={i}><AlertTriangle size={15}/>{v}</p>)}</div>:<div className="p11-positive"><CheckCircle2 size={17}/> No academic rule violations detected{a.complete?' and all pending courses allocated.':'; the draft remains incomplete.'}</div>}</section>
  </div>
}
function FacultyView({report}:{report:OperationsReport}){
  const f=report.faculty
  const covered=f.scheduled_meetings,required=f.required_meetings
  const misses=f.teachers.filter(t=>t.has_explicit_preferences).reduce((x,t)=>({subjects:x.subjects+t.subject_misses,days:x.days+t.day_misses,hours:x.hours+t.time_misses}),{subjects:0,days:0,hours:0})
  const totalMiss=Math.max(1,misses.subjects+misses.days+misses.hours)
  return <div className="p11-view">
    <div className="p11-metrics">
      <Metric label="Scheduled meetings" value={`${covered}/${required}`} detail={`${f.unassigned_meetings} meetings unassigned`} icon={<CalendarRange size={21}/>}/>
      <Metric label="Contact hours" value={f.weekly_contact_hours} detail="One-hour teaching meetings per week" icon={<Clock3 size={21}/>}/>
      <Metric label="Preference match" value={percent(f.preference_match_percentage)} detail={`${f.preference_evaluated_meetings} meetings with explicit preferences`} icon={<Sparkles size={21}/>}/>
      <Metric label="Hard violations" value={f.hard_violations} detail={f.complete?'Complete and valid':f.valid?'No clashes, incomplete':'Conflicts must be resolved'} icon={<ShieldCheck size={21}/>}/>
    </div>
    <div className="p11-two-col">
      <section className="surface-card p11-panel"><div className="p11-panel-head"><div><span className="p11-overline">TEACHING ALLOCATION</span><h2>Faculty workload</h2><p>Assigned hours compared with each instructor's maximum</p></div><Users size={20}/></div><div className="p11-faculty-bars">{f.teachers.slice(0,9).map(t=><div key={t.id} className="p11-faculty-line"><span title={t.name}>{t.name}</span><Bar value={t.hours} max={t.capacity} showLabel={false}/><strong>{t.hours}h</strong></div>)}</div><small className="p11-note">Showing nine instructors; the full table appears below.</small></section>
      <section className="surface-card p11-panel"><div className="p11-panel-head"><div><span className="p11-overline">PREFERENCE FIT</span><h2>Why preferences are missed</h2><p>Soft preferences do not invalidate a feasible timetable</p></div><Activity size={20}/></div>{misses.subjects+misses.days+misses.hours>0?<div className="p11-miss"><div className="p11-miss-stack" role="img" aria-label="Unmet preferences grouped by subjects, days, and times">{[{v:misses.subjects,c:ACCENTS[0]},{v:misses.days,c:ACCENTS[1]},{v:misses.hours,c:ACCENTS[3]}].map((v,i)=><span key={i} style={{width:`${100*v.v/totalMiss}%`,background:v.c}}/>)}</div>{[['Subjects',misses.subjects],['Days',misses.days],['Hours',misses.hours]].map(([name,count],i)=><div key={name} className="p11-miss-line"><i style={{background:[ACCENTS[0],ACCENTS[1],ACCENTS[3]][i]}}/>{name}<strong>{count} missed</strong></div>)}</div>:<div className="p11-empty-chart"><CheckCircle2 size={28}/><span>{f.preference_evaluated_meetings===0?'No explicitly configured preferences have assigned meetings.':'No preference misses in the selected assignments.'}</span></div>}<small className="p11-note">An assignment can miss multiple preference dimensions.</small></section>
    </div>
    <section className="surface-card p11-panel"><FacultyTable teachers={f.teachers}/></section>
  </div>
}
function FacilityView({report}:{report:OperationsReport}){
  const f=report.faculty
  const max=Math.max(1,...f.daily_meetings.map(x=>x.meetings))
  return <div className="p11-view">
    <div className="p11-metrics">
      <Metric label="Room utilization" value={percent(f.room_utilization_percentage)} detail={`${f.occupied_room_slots} of ${f.total_room_slots} available room-slots`} icon={<Warehouse size={21}/>}/>
      <Metric label="Rooms" value={f.room_count} detail="Lecture and lab rooms" icon={<Layers size={21}/>}/>
      <Metric label="Weekly meetings" value={f.weekly_contact_hours} detail="Across all rooms and days" icon={<CalendarRange size={21}/>}/>
      <Metric label="Scheduling conflicts" value={f.hard_violations} detail={f.valid?'None in selected allocation':'Resolve before publishing'} icon={<AlertTriangle size={21}/>}/>
    </div>
    <div className="p11-two-col">
      <section className="surface-card p11-panel"><div className="p11-panel-head"><div><span className="p11-overline">FACILITY PRESSURE</span><h2>Room usage heatmap</h2><p>Occupied share of available rooms at each hour</p></div><Warehouse size={20}/></div><Heatmap report={report}/><small className="p11-note">Darker cells are busier. Unavailable rooms are excluded from the denominator; overlaps are counted once.</small></section>
      <section className="surface-card p11-panel"><div className="p11-panel-head"><div><span className="p11-overline">ACTIVITY PATTERNS</span><h2>Meetings by weekday</h2><p>Scheduled one-hour teaching meetings</p></div><BarChart3 size={20}/></div><div className="p11-day-bars">{f.daily_meetings.map((d,i)=><div key={d.day}><span>{d.day}</span><Bar value={d.meetings} max={max} color={ACCENTS[i%ACCENTS.length]} showLabel={false}/><strong>{d.meetings}</strong></div>)}</div></section>
    </div>
    <section className="surface-card p11-panel"><div className="p11-panel-head"><div><span className="p11-overline">RESOURCE DETAIL</span><h2>Rooms and restrictions</h2></div><Info size={19}/></div><div className="p11-room-grid">{[...f.rooms].sort((a,b)=>(b.utilization_percentage??0)-(a.utilization_percentage??0)).map(r=><div key={r.id} className="p11-room-card"><div><strong>{r.name}</strong><small>{r.type} · {r.capacity} seats</small></div><span>{percent(r.utilization_percentage)}</span><Bar value={r.occupied_slots} max={r.available_slots} showLabel={false}/><small>{r.occupied_slots}/{r.available_slots} available slots used</small></div>)}</div></section>
    <section className="surface-card p11-panel"><div className="p11-panel-head"><div><span className="p11-overline">RULE AUDIT</span><h2>Conflict summary</h2><p>Validation issues from the currently selected schedule</p></div></div>{f.conflict_types.length?<><div className="p11-conflict-chips">{f.conflict_types.map(c=><span key={c.type}><AlertTriangle size={13}/>{c.type.replaceAll('_',' ')} <strong>{c.count}</strong></span>)}</div><div className="p11-issue-list">{f.conflicts.slice(0,7).map((v,i)=><p key={i}><AlertTriangle size={14}/>{v.message}</p>)}</div></>:<div className="p11-positive"><CheckCircle2 size={17}/> No hard-rule violations detected{f.complete?' across the complete timetable.':', but unscheduled meetings remain.'}</div>}</section>
  </div>
}
export default function Insights({onStudio,onAsk,onHelp}:Props){
  const [area,setArea]=useState<Area>('academic')
  const [academicVersion,setAcademicVersion]=useState('')
  const [facultyVersion,setFacultyVersion]=useState('')
  const [planVersions,setPlanVersions]=useState<SavedPlanVersion[]>([])
  const [facultyVersions,setFacultyVersions]=useState<FacultyVersion[]>([])
  const [data,setData]=useState<OperationsReport|null>(null)
  const [loading,setLoading]=useState(true)
  const [exporting,setExporting]=useState(false)
  const [error,setError]=useState('')
  const [nonce,setNonce]=useState(0)
  const selection:SourceSelection={...(academicVersion?{academic_version:academicVersion}:{}),...(facultyVersion?{faculty_version:facultyVersion}:{})}
  useEffect(()=>{let active=true
    Promise.allSettled([fetchSavedPlanVersions(),fetchFacultyVersions()]).then(results=>{
      if(!active)return
      if(results[0].status==='fulfilled')setPlanVersions(results[0].value)
      if(results[1].status==='fulfilled')setFacultyVersions(results[1].value)
    })
    return()=>{active=false}
  },[nonce])
  useEffect(()=>{let active=true;setLoading(true);setError('')
    fetchOperationsReport(selection).then(value=>{if(active)setData(value)}).catch((e:unknown)=>{if(active){setData(null);setError(e instanceof Error?e.message:String(e))}}).finally(()=>{if(active)setLoading(false)})
    return()=>{active=false}
  },[academicVersion,facultyVersion,nonce])
  const doExport=async(kind:'pdf'|'faculty'|'student'|'rooms'|'conflicts')=>{
    setExporting(true);setError('')
    try{await downloadOperationsReport(kind==='pdf'?'pdf':'csv',selection,kind==='pdf'?'faculty':kind)}
    catch(e){setError(e instanceof Error?e.message:String(e))}
    finally{setExporting(false)}
  }
  return <div className="page-stack p11-reports">
    <header className="p11-hero"><div><span className="v8-overline">DECISIONS, BACKED BY DATA</span><h1>Academic intelligence <span className="gradient-type">at a glance.</span></h1><p>Explore degree progress, teaching load, faculty preferences and classroom capacity in one reporting workspace.</p></div><div className="p11-hero-actions"><button type="button" className="df-page-help" onClick={()=>onHelp(area==='academic'?'academic-report':area==='faculty'?'faculty-report':'rooms-report')} title="Help with the selected report"><HelpCircle size={16}/> Guide</button><button className="v8-outline-btn" onClick={()=>setNonce(n=>n+1)} disabled={loading}><RefreshCw size={16}/> Refresh</button><button className="v8-strong-btn" disabled={!data||exporting||loading} onClick={()=>void doExport('pdf')}><FileDown size={17}/> Export PDF</button></div></header>
    <div className="surface-card p11-controls"><div className="p11-source-selectors"><label>Academic source<select aria-label="Academic report source" value={academicVersion} onChange={e=>setAcademicVersion(e.target.value)}><option value="">Computed baseline</option>{planVersions.map(v=><option value={v.id} key={v.id}>{v.name}</option>)}</select></label><label>Faculty source<select aria-label="Faculty report source" value={facultyVersion} onChange={e=>setFacultyVersion(e.target.value)}><option value="">Current workspace</option>{facultyVersions.map(v=><option value={v.id} key={v.id}>{v.name}</option>)}</select></label><div className="p11-downloads"><label htmlFor="p11-download-kind">Export table</label><select id="p11-download-kind" aria-label="Select table to export" onChange={e=>{if(e.target.value){void doExport(e.target.value as 'faculty'|'student'|'rooms'|'conflicts');e.target.value=''}}} disabled={!data||loading||exporting} defaultValue=""><option value="">Select CSV…</option><option value="student">Degree courses</option><option value="faculty">Faculty workload</option><option value="rooms">Room utilization</option><option value="conflicts">Scheduling conflicts</option></select></div></div><div className="p11-source-foot"><Info size={15}/>{data?`${data.academic.source.name} · ${data.faculty.source.name}. Values recalculate from selected sources.`:'Select a saved source to inspect a specific snapshot.'}</div></div>
    <div className="p11-tabs" role="tablist" aria-label="Report categories"><button role="tab" aria-selected={area==='academic'} className={area==='academic'?'active':''} onClick={()=>setArea('academic')}><GraduationCap size={18}/> Academic Progress</button><button role="tab" aria-selected={area==='faculty'} className={area==='faculty'?'active':''} onClick={()=>setArea('faculty')}><Users size={18}/> Faculty & Preferences</button><button role="tab" aria-selected={area==='facilities'} className={area==='facilities'?'active':''} onClick={()=>setArea('facilities')}><Warehouse size={18}/> Rooms & Conflicts</button></div>
    {error&&<div className="df-error" role="alert"><AlertTriangle size={17}/>{error}</div>}
    {loading?<div className="surface-card p11-loading"><RefreshCw size={19} className="df-spinning"/> Calculating source-backed report…</div>:!data?<div className="surface-card p11-loading">Report unavailable. Verify the backend and selected saved versions.</div>:<>
      <div className={`p11-validation-state ${data.integrity.can_label_fully_validated?'p11-verified':'p11-draft'}`}><span>{data.integrity.can_label_fully_validated?<ShieldCheck size={18}/>:<AlertTriangle size={18}/>}<strong>{data.integrity.can_label_fully_validated?'Both sources complete and validated':'Report includes an incomplete or invalid source'}</strong></span><small>Academic: {data.academic.status} · Faculty: {data.faculty.status}</small></div>
      <div role="tabpanel" className="p11-tab-panel" aria-label={`${area} analytics`}>{area==='academic'?<AcademicView report={data} onStudio={onStudio}/>:area==='faculty'?<FacultyView report={data}/>:<FacilityView report={data}/>}</div>
      <div className="p11-footer"><div><Info size={17}/><span>Synthetic demonstration data. All metrics come from the selected backend source; no historical trends are fabricated. Generated {new Date(data.generated_at_utc).toLocaleString()}.</span></div><button onClick={()=>onAsk('Explain the difference between hard scheduling conflicts and soft faculty teaching preferences, and how they affect report interpretation. Do not invent report figures.')}><Sparkles size={16}/> Ask AI about the metrics <ArrowRight size={15}/></button></div>
    </>}
  </div>
}
