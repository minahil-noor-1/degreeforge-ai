import {useCallback,useEffect,useMemo,useRef,useState} from 'react'
import FacultyPreferences from './FacultyPreferences'
import {AlertCircle,ArrowRight,BookOpen,CalendarClock,CheckCircle2,ChevronDown,Download,HelpCircle,GitCompareArrows,GraduationCap,Info,Layers3,Loader2,Minimize2,Maximize2,Plus,Printer,RefreshCcw,RotateCcw,Save,Search,ShieldCheck,Sparkles,Trash2,Users, WandSparkles} from 'lucide-react'
import type {FacultyAssignment,FacultyCatalog,FacultySchedulingContext,FacultyValidation,FacultyVersion} from '../types'
import {autoFacultySchedule,deleteFacultyVersion,fetchFacultyCatalog,fetchFacultyVersions,fetchFacultyWorkspace,printFacultyPdf,saveFacultyVersion,saveFacultyWorkspace,suggestFacultyMeeting,validateFaculty} from '../lib/api'

const DRAFT_KEY = 'degreeforge_faculty_session_draft'
const rowKey=(a:Pick<FacultyAssignment,'section_id'|'occurrence'>)=>`${a.section_id}::${a.occurrence}`
const sayError=(error:unknown)=>error instanceof Error?error.message:'Request failed'
function csvExport(rows:FacultyAssignment[],data:FacultyCatalog){
  const sections=new Map(data.sections.map(s=>[s.id,s]));const teachers=new Map(data.teachers.map(t=>[t.id,t.name]));const rooms=new Map(data.rooms.map(r=>[r.id,r.name]))
  const teachingLoad=new Map(data.teachers.map(t=>[t.id,{scheduled:rows.filter(a=>a.teacher_id===t.id).length,max:t.max_weekly_sessions}]))
  const quote=(value:string|number)=>`"${String(value).replaceAll('"','""')}"`
  const output=[['Day','Time','Course code','Short course name','Section','Cohort','Meeting','Teacher','Room','Enrolled students','Contact hours per meeting','Teacher weekly load (hours)','Teacher maximum weekly load (hours)'].join(',')]
  for(const a of rows){const s=sections.get(a.section_id);if(!s)continue;output.push([a.day,a.slot,s.course_code,s.short_name,s.id,s.cohort,a.occurrence,teachers.get(a.teacher_id)||a.teacher_id,rooms.get(a.room_id)||a.room_id,s.students,1,teachingLoad.get(a.teacher_id)?.scheduled??0,teachingLoad.get(a.teacher_id)?.max??0].map(quote).join(','))}
  const url=URL.createObjectURL(new Blob(['\ufeff'+output.join('\r\n')],{type:'text/csv;charset=utf-8'}));const link=document.createElement('a');link.href=url;link.download='DegreeForge_Validated_Teaching_Schedule.csv';link.click();window.setTimeout(()=>URL.revokeObjectURL(url),1000)
}

export default function FacultySchedule({onAsk,onHelp}:{onAsk:(prompt:string,context?:FacultySchedulingContext)=>void;onHelp:()=>void}){
  const [data,setData]=useState<FacultyCatalog|null>(null)
  const [assignments,setAssignments]=useState<FacultyAssignment[]>([])
  const [validation,setValidation]=useState<FacultyValidation|null>(null)
  const [revision,setRevision]=useState(0)
  const [versions,setVersions]=useState<FacultyVersion[]>([])
  const [versionChoice,setVersionChoice]=useState('')
  const [versionName,setVersionName]=useState('Teaching schedule draft')
  const [panel,setPanel]=useState<'timetable'|'preferences'>('timetable')
  const [compactGrid,setCompactGrid]=useState(()=>{try{return localStorage.getItem('degreeforge_compact_timetable')==='true'}catch{return false}})
  const toggleGrid=()=>setCompactGrid(current=>{try{localStorage.setItem('degreeforge_compact_timetable',String(!current))}catch{/* optional */}return !current})
  const [subjectSearch,setSubjectSearch]=useState('')
  const [sectionChoice,setSectionChoice]=useState('all')
  const [cohortChoice,setCohortChoice]=useState('all')
  const [registerStatus,setRegisterStatus]=useState<'unassigned'|'assigned'|'all'>('unassigned')
  const [registerLimit,setRegisterLimit]=useState(16)
  const [printScope,setPrintScope]=useState<'teacher'|'cohort'|'room'>('cohort')
  const [printResource,setPrintResource]=useState('all')
  const [printBusy,setPrintBusy]=useState(false)
  const [filterType,setFilterType]=useState('cohort')
  const [filterId,setFilterId]=useState('all')
  const [selected,setSelected]=useState('')
  const [form,setForm]=useState<FacultyAssignment|null>(null)
  const [suggestions,setSuggestions]=useState<FacultyAssignment[]>([])
  const [loading,setLoading]=useState(true)
  const [busy,setBusy]=useState(false)
  const [checking,setChecking]=useState(false)
  const [dirty,setDirty]=useState(false)
  const [notice,setNotice]=useState('')
  const [error,setError]=useState('')
  const validationSerial=useRef(0)

  const refreshVersions=useCallback(async()=>setVersions(await fetchFacultyVersions()),[])
  const load=useCallback(async(discardDraft=false)=>{
    setLoading(true);setError('')
    try{
      const [catalog,workspace,stored]=await Promise.all([fetchFacultyCatalog(),fetchFacultyWorkspace(),fetchFacultyVersions()])
      let recovered:FacultyAssignment[]|null=null
      if(discardDraft){sessionStorage.removeItem(DRAFT_KEY)}
      else {try{
        const cached=sessionStorage.getItem(DRAFT_KEY)
        if(cached){const parsed=JSON.parse(cached) as {revision:number;assignments:FacultyAssignment[]}
          if(parsed.revision===workspace.revision&&Array.isArray(parsed.assignments))recovered=parsed.assignments
          else sessionStorage.removeItem(DRAFT_KEY)
        }
      }catch{sessionStorage.removeItem(DRAFT_KEY)}}
      setData(catalog);setAssignments(recovered??workspace.assignments);setRevision(workspace.revision);setValidation(workspace.validation);setVersions(stored)
      setDirty(Boolean(recovered));const firstMissing=catalog.sections.flatMap(s=>Array.from({length:s.weekly_sessions},(_,i)=>({section_id:s.id,occurrence:i+1}))).find(m=>!(recovered??workspace.assignments).some(a=>rowKey(a)===rowKey(m)));setSelected(firstMissing?rowKey(firstMissing):`${catalog.sections[0].id}::1`);setFilterId(catalog.sections[0].cohort)
      setNotice(recovered?'Recovered unsaved session draft. Validate and save when ready.':workspace.validation.missing.length>0&&!workspace.is_seed?`Expanded teaching catalog: ${workspace.validation.missing.length} meeting(s) not yet assigned in your saved schedule. Use Fill open slots to extend it.`:workspace.is_seed?'Loaded starter assignments. Fill open slots to schedule all 96 weekly meetings.':'Loaded saved local faculty workspace.')
    }catch(e){setError(sayError(e))}finally{setLoading(false)}
  },[])
  useEffect(()=>{void load()},[load])
  useEffect(()=>{
    if(!data)return
    if(dirty)sessionStorage.setItem(DRAFT_KEY,JSON.stringify({revision,assignments}))
    else sessionStorage.removeItem(DRAFT_KEY)
  },[assignments,dirty,revision,data])
  useEffect(()=>{
    if(!data)return
    const serial=++validationSerial.current;setChecking(true)
    const handle=window.setTimeout(()=>validateFaculty(assignments).then(result=>{if(serial===validationSerial.current){setValidation(result);setChecking(false)}}).catch(e=>{if(serial===validationSerial.current){setError(sayError(e));setValidation(null);setChecking(false)}}),150)
    return()=>window.clearTimeout(handle)
  },[assignments,data])
  useEffect(()=>{
    const warn=(event:BeforeUnloadEvent)=>{if(dirty){event.preventDefault();event.returnValue=''}}
    window.addEventListener('beforeunload',warn);return()=>window.removeEventListener('beforeunload',warn)
  },[dirty])
  const sectionMap=useMemo(()=>new Map(data?.sections.map(s=>[s.id,s])||[]),[data])
  const teacherMap=useMemo(()=>new Map(data?.teachers.map(t=>[t.id,t])||[]),[data])
  const roomMap=useMemo(()=>new Map(data?.rooms.map(r=>[r.id,r])||[]),[data])
  const current=useMemo(()=>assignments.find(a=>rowKey(a)===selected),[assignments,selected])
  useEffect(()=>{
    if(!data||!selected)return
    const [sid,num]=selected.split('::'),section=sectionMap.get(sid)
    if(!section)return
    const previous=assignments.find(a=>rowKey(a)===selected)
    const teacher= data.teachers.find(t=>t.qualified_courses.includes(section.course_code))
    const room=data.rooms.find(r=>r.room_type===section.room_type&&r.capacity>=section.students)
    setForm(previous?{...previous}:{section_id:sid,occurrence:Number(num),teacher_id:teacher?.id||'',room_id:room?.id||'',day:data.days[0],slot:data.slots[0]})
    setSuggestions([])
  },[selected,data,sectionMap,assignments])
  const choose=(sid:string,occurrence:number)=>{setSelected(`${sid}::${occurrence}`);setSuggestions([])}
  const chooseRegister=(sid:string,occurrence:number)=>{choose(sid,occurrence);setFilterType('cohort');setFilterId(sectionMap.get(sid)?.cohort||'all')}
  const edit=(next:FacultyAssignment[])=>{setAssignments(next);setDirty(true);setError('');setSuggestions([])}
  const apply=(a:FacultyAssignment)=>{edit([...assignments.filter(x=>rowKey(x)!==rowKey(a)),a]);setSelected(rowKey(a));setNotice(`${a.section_id} meeting ${a.occurrence} updated. Validating draft…`)}
  const remove=()=>{if(!form)return;edit(assignments.filter(x=>rowKey(x)!==rowKey(form)));setNotice(`Removed ${form.section_id} meeting ${form.occurrence} from the draft.`)}
  const fill=async(preserve:boolean)=>{
    if(!preserve&&!window.confirm('Replace the current draft with a regenerated schedule? Your unsaved edits will be replaced.'))return
    setBusy(true);setError('')
    try{const result=await autoFacultySchedule(assignments,preserve);edit(result.assignments);setValidation(result.validation);setNotice(result.validation.complete?'Generated a complete, conflict-free weekly timetable. Save to persist it.':'Generated a partial timetable; inspect any unassigned meetings.')}catch(e){setError(sayError(e))}finally{setBusy(false)}
  }
  const suggest=async()=>{
    if(!form)return
    setBusy(true);setError('')
    try{const result=await suggestFacultyMeeting(assignments,form.section_id,form.occurrence);setSuggestions(result.suggestions);if(!result.suggestions.length)setNotice('No valid alternatives found under the current constraints.')}catch(e){setError(sayError(e))}finally{setBusy(false)}
  }
  const save=async()=>{
    setBusy(true);setError('')
    try{const result=await saveFacultyWorkspace(assignments,revision);setRevision(result.revision);setDirty(false);setNotice(`Workspace saved locally (revision ${result.revision}).`)}catch(e){setError(sayError(e))}finally{setBusy(false)}
  }
  const saveVersion=async()=>{
    if(versionName.trim().length<2)return
    setBusy(true);setError('')
    try{const result=await saveFacultyVersion(versionName,assignments);await refreshVersions();setVersionChoice(result.id);setNotice(`Saved immutable snapshot “${result.name}”.`)}catch(e){setError(sayError(e))}finally{setBusy(false)}
  }
  const restore=()=>{const target=versions.find(v=>v.id===versionChoice);if(!target)return;edit(target.assignments.map(a=>({...a})));setNotice(`Loaded “${target.name}” into the editor. Save workspace separately to persist.`)}
  const printSchedule=async(disposition:'view'|'download')=>{
    // Open a blank tab synchronously for pop-up blocker compatibility.
    const tab=disposition==='view'?window.open('', '_blank'):null
    setPrintBusy(true);setError('')
    try{
      const pdf=await printFacultyPdf(assignments,printScope,printResource)
      const url=URL.createObjectURL(pdf)
      const label=`DegreeForge_${printScope}_${printResource}_timetable.pdf`
      if(disposition==='view'){
        if(tab)tab.location.href=url
        else {const link=document.createElement('a');link.href=url;link.download=label;link.click();setNotice('The browser blocked the print preview; downloaded the PDF instead.')}
      } else {const link=document.createElement('a');link.href=url;link.download=label;link.click()}
      window.setTimeout(()=>URL.revokeObjectURL(url),120000)
      if(!validation?.complete)setNotice('The printed PDF is labelled as an incomplete or invalid draft where applicable.')
    }catch(e){tab?.close();setError(sayError(e))}finally{setPrintBusy(false)}
  }
  const removeVersion=async()=>{
    const target=versions.find(v=>v.id===versionChoice);if(!target||!window.confirm(`Delete snapshot “${target.name}”?`))return
    setBusy(true)
    try{await deleteFacultyVersion(target.id);await refreshVersions();setVersionChoice('');setNotice('Snapshot deleted.')}catch(e){setError(sayError(e))}finally{setBusy(false)}
  }
  if(loading)return <div className="surface-card df-loading"><Loader2 className="df-spinning" size={20}/> Loading faculty scheduling workspace…</div>
  if(!data)return <div className="df-error" role="alert"><AlertCircle size={18}/>{error||'Scheduling data unavailable.'}<button onClick={()=>void load(true)}>Retry</button></div>

  const scope=data.sections.filter(s=>filterType==='cohort'?(filterId==='all'||s.cohort===filterId):true).map(s=>s.id)
  const shown=assignments.filter(a=>filterType==='cohort'?scope.includes(a.section_id):filterId==='all'||(filterType==='teacher'?a.teacher_id===filterId:a.room_id===filterId))
  const pools=filterType==='cohort'?[...new Set(data.sections.map(s=>s.cohort))].map(id=>({id,name:id})):filterType==='teacher'?data.teachers.map(t=>({id:t.id,name:t.name})):data.rooms.map(r=>({id:r.id,name:r.name}))
  const printableResources=printScope==='teacher'?data.teachers.map(t=>({id:t.id,name:t.name})):printScope==='room'?data.rooms.map(r=>({id:r.id,name:r.name})):[...new Set(data.sections.map(s=>s.cohort))].sort().map(id=>({id,name:id}))
  const allSubjects=[...new Map(data.sections.map(s=>[s.course_code,{code:s.course_code,name:s.course_name}])).values()].sort((a,b)=>a.code.localeCompare(b.code))
  const subjectNeedle=subjectSearch.toLowerCase().split(' · ')[0].trim()
  const filteredSections=data.sections.filter(s=>(!subjectNeedle||`${s.course_code} ${s.course_name} ${s.short_name}`.toLowerCase().includes(subjectNeedle))&&(cohortChoice==='all'||s.cohort===cohortChoice))
  const sectionChoices=filteredSections.map(s=>({id:s.id,label:`${s.id} · ${s.short_name} · ${s.cohort}`}))
  const availableSections=filteredSections.filter(s=>sectionChoice==='all'||s.id===sectionChoice)
  const allocatedKeys=new Set(assignments.map(rowKey))
  const registerEntries=availableSections.flatMap(s=>Array.from({length:s.weekly_sessions},(_,i)=>({section:s,occurrence:i+1,key:`${s.id}::${i+1}`})))
    .filter(m=>registerStatus==='all'||(registerStatus==='assigned'?allocatedKeys.has(m.key):!allocatedKeys.has(m.key)))
  const visibleRegister=registerEntries.slice(0,registerLimit)
  const active=sectionMap.get(form?.section_id||'')
  const reloadPreferences=async()=>{const catalog=await fetchFacultyCatalog();setData(catalog);setNotice('Faculty preferences updated. Schedule revalidated against current availability.')}
  const teacherLoad=new Map(validation?.teacher_workloads.map(w=>[w.teacher_id,w])||[])
  return <div className="p10-scheduler">
    <header className="p10-head">
      <div><span className="df-small-label"><GraduationCap size={14}/> ACADEMIC OPERATIONS</span><h2>Teaching & timetable studio.</h2><p>Assign instructors, allocate rooms and resolve clashes. All rules use a synthetic academic term, not official university records.</p></div>
      <button className="df-page-help" type="button" onClick={onHelp}><HelpCircle size={16}/> Guide</button>
      <button className="p9-ai-button" onClick={()=>onAsk('Audit the current teaching timetable, identify conflicts and unassigned meetings, and suggest valid alternatives for the selected meeting without applying changes.',{assignments,selected_section_id:form?.section_id,selected_occurrence:form?.occurrence}) }><Sparkles size={16}/> Ask Copilot <ArrowRight size={14}/></button>
    </header>
    <div className="p10-subnav" role="tablist" aria-label="Teaching operations views">
      <button role="tab" type="button" aria-selected={panel==='timetable'} className={panel==='timetable'?'active':''} onClick={()=>setPanel('timetable')}><CalendarClock size={17}/> Timetable <small>Meetings, sections, rooms and clashes</small></button>
      <button role="tab" type="button" aria-selected={panel==='preferences'} className={panel==='preferences'?'active':''} onClick={()=>setPanel('preferences')}><Users size={17}/> Faculty Preferences <small>Days, hours, subjects and availability</small></button>
    </div>
    {panel==='preferences'?<FacultyPreferences catalog={data} validation={validation} onSaved={reloadPreferences}/>:<>
    <div className="p10-kpis">
      <article><span><Layers3 size={15}/> Course sections</span><strong>{data.sections.length}</strong><small>{new Set(data.sections.map(s=>s.cohort)).size} student cohorts</small></article>
      <article><span><CalendarClock size={15}/> Weekly meetings</span><strong>{validation?.metrics.scheduled_meetings??'—'}<small> / {validation?.metrics.required_meetings??'—'}</small></strong><small>{validation?.metrics.unassigned_meetings??'—'} remaining to schedule</small></article>
      <article><span><Users size={15}/> Instructors assigned</span><strong>{validation?.metrics.active_teachers??'—'}<small> / {data.teachers.length}</small></strong><small>{validation?.metrics.weekly_teaching_hours??0} assigned contact hours/week</small></article>
      <article><span><CheckCircle2 size={15}/> Preference match</span><strong>{validation?.metrics.preference_match_percentage??'—'}<small>%</small></strong><small>Preferred subjects, days & hours · soft criteria</small></article>
      <article className={validation?.valid?'p10-kpi-good':'p10-kpi-issue'}><span><ShieldCheck size={15}/> Constraint audit</span><strong>{checking?'Checking…':validation?.metrics.conflict_count??'—'}</strong><small>{validation?.complete?'Complete, validated schedule':validation?.valid?'No clashes · incomplete draft':'Rule violations detected'}</small></article>
    </div>
    <div className="p10-actionbar surface-card">
      <div className="p10-actiongroup"><button className="button-primary" disabled={busy||checking} onClick={()=>void fill(true)}><WandSparkles size={15}/> Fill open slots</button><button disabled={busy} onClick={()=>void fill(false)}><RefreshCcw size={15}/> Rebuild schedule</button><button disabled={busy||!dirty} onClick={()=>void save()}><Save size={15}/> Save workspace {dirty?'•':''}</button></div>
      <div className="p10-actiongroup"><button disabled={!validation?.complete||dirty||checking} onClick={()=>csvExport(assignments,data)} title="Export only a saved, complete and validated schedule"><Download size={15}/> Export CSV</button><button disabled={busy||!dirty} onClick={()=>void load(true)}><RotateCcw size={15}/> Reload saved</button></div>
    </div>
    <section className="surface-card p12-printbar" aria-label="Print filtered timetable">
      <div className="p12-print-caption"><Printer size={18}/><div><strong>Print teaching timetable</strong><small>Teacher, cohort, or room · actual working draft · 60-minute meetings</small></div></div>
      <label>Group by<select aria-label="Print schedule by" value={printScope} onChange={e=>{setPrintScope(e.target.value as 'teacher'|'cohort'|'room');setPrintResource('all')}}><option value="teacher">Teacher</option><option value="cohort">Cohort</option><option value="room">Room</option></select></label>
      <label>Select resource<select aria-label="Print resource" value={printResource} onChange={e=>setPrintResource(e.target.value)}><option value="all">All — one timetable per resource</option>{printableResources.map(resource=><option value={resource.id} key={resource.id}>{resource.name}</option>)}</select></label>
      <button type="button" disabled={printBusy} onClick={()=>void printSchedule('view')}><Printer size={15}/>{printBusy?'Preparing…':'Print / Preview'}</button>
      <button type="button" disabled={printBusy} onClick={()=>void printSchedule('download')}><Download size={15}/> PDF</button>
    </section>
    {error&&<div className="df-error" role="alert"><AlertCircle size={16}/>{error}</div>}
    {notice&&<div className="p9-notice" role="status"><Info size={15}/>{notice}</div>}
    <details className="p10-pref-note df-scheduler-hint"><summary><CheckCircle2 size={15}/> How scheduling preferences affect the result</summary><p>Unavailable times, qualifications, capacity and workload limits are mandatory. Preferred subjects, days and hours affect ranking but can be missed. <button type="button" onClick={()=>setPanel('preferences')}>Manage faculty preferences</button></p></details>
    <div className="p10-layout">
      <section className="surface-card p10-timetable">
        <div className="p10-sectionhead"><div><span className="df-small-label">WEEKLY GRID</span><h3>Visual timetable</h3><p>Choose a meeting to edit its instructor, room or time.</p></div><div className="p10-filters"><button type="button" className="df-grid-density" aria-pressed={compactGrid} title="Toggle compact timetable cards" onClick={toggleGrid}>{compactGrid?<Maximize2 size={15}/>:<Minimize2 size={15}/>} {compactGrid?'Comfortable':'Compact'}</button><label><span className="sr-only">Filter by resource</span><select aria-label="Filter type" value={filterType} onChange={e=>{setFilterType(e.target.value);setFilterId('all')}}><option value="cohort">Cohort</option><option value="teacher">Instructor</option><option value="room">Room</option></select></label><label><span className="sr-only">Choose resource</span><select aria-label="Filter value" value={filterId} onChange={e=>setFilterId(e.target.value)}><option value="all">All resources</option>{pools.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label></div></div>
        <div className={`p10-grid-scroll ${compactGrid?'df-compact-grid':''}`}><div className="p10-grid" role="table" aria-label="Weekly teaching timetable">
          <div className="p10-corner" role="columnheader">Time</div>{data.days.map(day=><div role="columnheader" key={day} className="p10-day">{day}</div>)}
          {data.slots.map(slot=><div className="p10-grid-row" key={slot} role="row"><div className="p10-time" role="rowheader">{slot}</div>{data.days.map(day=>{
            const events=shown.filter(a=>a.day===day&&a.slot===slot)
            return <div key={day} className={`p10-cell ${events.length?'p10-occupied':''}`} role="cell">{events.map(a=>{const section=sectionMap.get(a.section_id);const invalid=validation?.violations.some(v=>v.section_id===a.section_id&&v.occurrence===a.occurrence)
              const instructor=teacherMap.get(a.teacher_id),workload=teacherLoad.get(a.teacher_id)
              return <button type="button" key={rowKey(a)} onClick={()=>choose(a.section_id,a.occurrence)} className={`p10-event ${selected===rowKey(a)?'active':''} ${invalid?'invalid':''}`} title={`${section?.course_name||a.section_id} · ${section?.label||a.section_id} · ${instructor?.name||a.teacher_id} · ${roomMap.get(a.room_id)?.name||a.room_id}`}>
                <span className="p10-event-title">{section?.short_name||section?.course_name||a.section_id}</span>
                <span className="p10-event-meta"><strong>{section?.course_code||a.section_id}</strong><em>{section?.label||a.section_id} · {a.room_id}</em></span>
                <span className="p10-event-teacher">{instructor?.name||a.teacher_id}</span>
                <span className="p10-event-load">Load {workload?.scheduled??0}/{workload?.maximum??instructor?.max_weekly_sessions??0} h/wk</span>
              </button>
            })}</div>
          })}</div>)}
        </div></div><p className="p10-grid-hint"><Info size={13}/> Multiple cards in a cell are possible across different cohorts; the auditor flags actual instructor, room or cohort overlaps.</p>
      </section>
      <aside className="p10-side">
        <section className="surface-card p10-editor"><div className="p10-sectionhead"><div><span className="df-small-label">MEETING EDITOR</span><h3>Assign a teaching session</h3></div><CalendarClock size={20}/></div>
          <label className="p10-field">Course section<select aria-label="Course section" value={form?.section_id||''} onChange={e=>choose(e.target.value,1)}>{data.sections.map(s=><option value={s.id} key={s.id}>{s.id} · {s.course_name}</option>)}</select></label>
          <label className="p10-field">Weekly meeting<select aria-label="Meeting number" value={form?.occurrence||1} onChange={e=>choose(form?.section_id||data.sections[0].id,Number(e.target.value))}>{Array.from({length:active?.weekly_sessions||1},(_,i)=><option key={i+1} value={i+1}>Meeting {i+1}</option>)}</select></label>
          {active&&<div className="p10-section-info"><span><Users size={13}/> {active.students} students</span><span><BookOpen size={13}/> {active.room_type} room</span><span>{active.cohort}</span></div>}
          {form&&<div className="p10-fields">
            <label className="p10-field">Instructor<select value={form.teacher_id} onChange={e=>setForm({...form,teacher_id:e.target.value})}>{data.teachers.map(t=><option key={t.id} value={t.id}>{t.name}{active&&!t.qualified_courses.includes(active.course_code)?' · unqualified':''}</option>)}</select></label>
            <label className="p10-field">Classroom<select value={form.room_id} onChange={e=>setForm({...form,room_id:e.target.value})}>{data.rooms.map(r=><option key={r.id} value={r.id}>{r.id} · {r.capacity} seats · {r.room_type}</option>)}</select></label>
            <div className="p10-fieldrow"><label className="p10-field">Day<select value={form.day} onChange={e=>setForm({...form,day:e.target.value})}>{data.days.map(day=><option key={day}>{day}</option>)}</select></label><label className="p10-field">Time<select value={form.slot} onChange={e=>setForm({...form,slot:e.target.value})}>{data.slots.map(slot=><option key={slot}>{slot}</option>)}</select></label></div>
            <div className="p10-editor-actions"><button className="button-primary" disabled={busy} onClick={()=>apply(form)}><CheckCircle2 size={15}/>{current?'Update meeting':'Assign meeting'}</button><button onClick={remove} disabled={!current||busy}><Trash2 size={14}/> Remove</button></div>
            <button className="p10-suggest-btn" disabled={busy} onClick={()=>void suggest()}><WandSparkles size={14}/> Find valid alternatives <ChevronDown size={13}/></button>
            {!!suggestions.length&&<div className="p10-suggestions">{suggestions.map((s,i)=><button key={i} onClick={()=>apply(s)}><strong>{s.day} {s.slot}</strong><span>{teacherMap.get(s.teacher_id)?.name} · {s.room_id}</span><Plus size={14}/></button>)}</div>}
          </div>}
        </section>
        <section className="surface-card p10-audit"><div className="p10-sectionhead"><div><span className="df-small-label">CONSTRAINT ENGINE</span><h3>Conflicts & coverage</h3></div><span className={validation?.valid?'p10-good':'p10-bad'}>{validation?.violations.length??'—'} issues</span></div>
          {checking?<p><Loader2 className="df-spinning" size={14}/> Checking…</p>:validation?.violations.length?<div className="p10-violations" role="list">{validation.violations.slice(0,10).map((v,i)=><button type="button" role="listitem" key={i} onClick={()=>v.section_id&&choose(v.section_id,v.occurrence||1)}><AlertCircle size={15}/><span>{v.message}</span></button>)}</div>:<div className="p10-clean"><ShieldCheck size={17}/> No rule violations. {validation?.missing.length?'Finish assigning remaining meetings.':'All meetings allocated.'}</div>}
          <div className="p10-workload"><h4>Instructor load (hours/week)</h4>{validation?.teacher_workloads.map(w=><div key={w.teacher_id}><div><span>{w.name}</span><strong>{w.scheduled}/{w.maximum} h</strong></div><div className="p10-meter"><i style={{width:`${Math.min(100,w.percentage)}%`}} className={w.percentage>100?'over':''}/></div></div>)}</div>
        </section>
      </aside>
    </div>
    <section className="surface-card p10-meetings p12-assignment-register">
      <div className="p10-sectionhead"><div><span className="df-small-label">ASSIGNMENT REGISTER</span><h3>Unassigned work queue</h3><p>Only unscheduled meetings appear by default. Filter by subject, cohort and section; switch the status view to inspect assigned items.</p></div><span className="p9-count">{validation?.missing.length??0} unassigned</span></div>
      <div className="p12-register-filters">
        <label><Search size={14}/> Subject (code or name)
          <input list="p12-subject-options" aria-label="Search subject code or name" value={subjectSearch} onChange={e=>{setSubjectSearch(e.target.value);setSectionChoice('all');setRegisterLimit(16)}} placeholder="Type CS201 or Data Structures…" autoComplete="off"/>
          <datalist id="p12-subject-options">{allSubjects.map(item=><option key={item.code} value={`${item.code} · ${item.name}`}/>)}</datalist>
        </label>
        <label>Cohort<select aria-label="Filter register cohort" value={cohortChoice} onChange={e=>{setCohortChoice(e.target.value);setSectionChoice('all');setRegisterLimit(16)}}><option value="all">All cohorts</option>{[...new Set(data.sections.map(s=>s.cohort))].sort().map(value=><option key={value} value={value}>{value}</option>)}</select></label>
        <label>Section<select aria-label="Filter register section" value={sectionChoice} onChange={e=>{setSectionChoice(e.target.value);setRegisterLimit(16)}}><option value="all">All matching sections</option>{sectionChoices.map(option=><option key={option.id} value={option.id}>{option.label}</option>)}</select></label>
        <label>Status<select aria-label="Filter register assignment status" value={registerStatus} onChange={e=>{setRegisterStatus(e.target.value as 'unassigned'|'assigned'|'all');setRegisterLimit(16)}}><option value="unassigned">Unassigned only</option><option value="assigned">Assigned only</option><option value="all">All meetings</option></select></label>
      </div>
      <div className="p12-register-resultbar"><strong>{registerEntries.length} matching meetings</strong><span>Showing {Math.min(visibleRegister.length,registerEntries.length)} · {data.sections.length} sections in catalog</span></div>
      {visibleRegister.length?<div className="p10-register p12-register-list">{visibleRegister.map(item=>{const row=assignments.find(a=>rowKey(a)===item.key);return <button type="button" key={item.key} onClick={()=>chooseRegister(item.section.id,item.occurrence)} className={selected===item.key?'p12-selected':''}>
        <span><strong>{item.section.short_name} · {item.section.course_code}</strong><small>{item.section.label} · {item.section.cohort} · meeting {item.occurrence}/{item.section.weekly_sessions}</small>{row&&<small>{teacherMap.get(row.teacher_id)?.name||row.teacher_id} · {row.room_id} · {row.day} {row.slot}</small>}</span>
        <span>{item.section.students} students</span><span className={row?'p10-filled':'p10-pending'}>{row?'Assigned':'Needs assignment'}</span><ArrowRight size={15}/>
      </button>})}</div>:<div className="p12-register-empty"><CheckCircle2 size={21}/><div><strong>No matching {registerStatus==='unassigned'?'unassigned ':''}meetings</strong><p>{registerStatus==='unassigned'?'This part of the schedule is fully assigned, or the filters are too restrictive.':'Adjust the course, cohort, section, or status filters.'}</p></div></div>}
      {registerEntries.length>visibleRegister.length&&<button className="p12-register-more" type="button" onClick={()=>setRegisterLimit(x=>x+16)}>Show 16 more meetings ({registerEntries.length-visibleRegister.length} remaining)</button>}
    </section>
    <section className="surface-card p10-versions"><div className="p10-sectionhead"><div><span className="df-small-label">SAVED LOCAL VERSIONS</span><h3>Schedule snapshots</h3><p>Snapshots are immutable; loading one only changes your working draft until you save.</p></div><GitCompareArrows size={22}/></div><div className="p10-versionbar"><label>Snapshot name<input value={versionName} maxLength={80} onChange={e=>setVersionName(e.target.value)} /></label><button onClick={()=>void saveVersion()} disabled={busy||versionName.trim().length<2}><Save size={15}/> Save snapshot</button><label>Saved versions<select value={versionChoice} onChange={e=>setVersionChoice(e.target.value)}><option value="">Select version…</option>{versions.map(v=><option key={v.id} value={v.id}>{v.name} · {v.validation.complete?'Complete':v.validation.valid?'Draft':'Has conflicts'}</option>)}</select></label><button disabled={!versionChoice} onClick={restore}>Load</button><button disabled={!versionChoice||busy} onClick={()=>void removeVersion()}><Trash2 size={14}/> Delete</button></div></section>
    <div className="p9-bottom-disclaimer"><ShieldCheck size={16}/> Valid, complete schedules can be exported after saving. Faculty identities and timetable constraints are fictional; assisted scheduling finds feasible allocations, not a guaranteed optimal timetable. {dirty?'Unsaved edits are present.':''}</div>
  </>}
  </div>
}
