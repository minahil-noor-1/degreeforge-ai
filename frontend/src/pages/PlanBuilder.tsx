import {useCallback, useEffect, useMemo, useRef, useState, type DragEvent} from 'react'
import {
  AlertCircle, ArrowDownUp, ArrowRight, BookOpenCheck, Check, CheckCircle2, ChevronDown,
  Clock3, CopyCheck, Download, GitCompareArrows, GripVertical, Info, Layers3, Loader2,
  LockKeyhole, Plus, RotateCcw, Save, ShieldCheck, Sparkles, Trash2, Undo2, WandSparkles,
} from 'lucide-react'
import type {AcademicCatalog, AcademicCourse, AcademicPlan, DraftSummary, EditableComparison, EditableDraft, EditableSemester, PlanningOptions, SavedPlanVersion} from '../types'
import {
  compareEditableDrafts, deleteSavedPlanVersion, fetchBaselinePlan, fetchGeneratedPlan,
  fetchPlanningCatalog, fetchSavedPlanVersions, saveEditableDraft, validateEditableDraft,
} from '../lib/api'

const START = 6
function fromPlan(plan: AcademicPlan): EditableDraft {
  const scenario = {...plan.scenario, unavailable_first_term:[...plan.scenario.unavailable_first_term]}
  return normalize({scenario, semesters: plan.semesters.map(s=>({term:s.term,courses:s.courses.map(c=>c.code)}))})
}
function normalize(draft: EditableDraft): EditableDraft {
  const {start_term,horizon} = draft.scenario
  return {...draft,semesters:Array.from({length:horizon},(_,i)=>{
    const term=start_term+i
    return {term,courses:[...(draft.semesters.find(s=>s.term===term)?.courses||[])]}
  })}
}
function copy(draft: EditableDraft): EditableDraft {
  return {scenario:{...draft.scenario,unavailable_first_term:[...draft.scenario.unavailable_first_term]},semesters:draft.semesters.map(s=>({term:s.term,courses:[...s.courses]}))}
}
function exportCSV(draft: EditableDraft,catalog:AcademicCatalog):void {
  const courseMap=new Map(catalog.courses.map(c=>[c.code,c]))
  const rows=['Semester,Course code,Course name,Credits,Category']
  for(const s of draft.semesters)for(const code of s.courses){
    const course=courseMap.get(code)
    if(!course)continue
    const csv=(v:string|number)=>`"${String(v).replaceAll('"','""')}"`
    rows.push([s.term,code,course.name,course.credits,course.category].map(csv).join(','))
  }
  const blob=new Blob(['\uFEFF'+rows.join('\r\n')],{type:'text/csv;charset=utf-8'})
  const url=URL.createObjectURL(blob)
  const a=document.createElement('a');a.href=url;a.download='degreeforge-validated-plan.csv';a.click();URL.revokeObjectURL(url)
}
function shortError(e:unknown):string{return e instanceof Error?e.message:'Unexpected request failure'}
function labelTerm(term:number|null):string{return term===null?'Unscheduled':`S${term}`}
function matchedViolations(list:string[],term:number):string[]{return list.filter(msg=>msg.startsWith(`Term ${term}:`) || msg.startsWith(`Term ${term-START+1}:`))}

export default function PlanBuilder({onAsk}:{onAsk:(prompt:string)=>void}){
  const [catalog,setCatalog]=useState<AcademicCatalog|null>(null)
  const [baseline,setBaseline]=useState<EditableDraft|null>(null)
  const [draft,setDraft]=useState<EditableDraft|null>(null)
  const [validation,setValidation]=useState<DraftSummary|null>(null)
  const [versions,setVersions]=useState<SavedPlanVersion[]>([])
  const [compareTo,setCompareTo]=useState('__baseline__')
  const [comparison,setComparison]=useState<EditableComparison|null>(null)
  const [saveName,setSaveName]=useState('My academic plan')
  const [loading,setLoading]=useState(true)
  const [busy,setBusy]=useState(false)
  const [checking,setChecking]=useState(false)
  const [error,setError]=useState('')
  const [notice,setNotice]=useState('')
  const [history,setHistory]=useState<EditableDraft[]>([])
  const [showComparison,setShowComparison]=useState(false)
  const [dragged,setDragged]=useState<string|null>(null)
  const validationSerial=useRef(0)

  const loadVersions=useCallback(async()=>{setVersions(await fetchSavedPlanVersions())},[])
  useEffect(()=>{
    let active=true
    Promise.all([fetchPlanningCatalog(),fetchBaselinePlan(),fetchSavedPlanVersions()]).then(([cat,plan,stored])=>{
      if(!active)return
      setCatalog(cat);const initial=fromPlan(plan);setBaseline(initial);setDraft(initial);setVersions(stored);setLoading(false)
    }).catch(e=>{if(active){setError(shortError(e));setLoading(false)}})
    return()=>{active=false}
  },[])
  useEffect(()=>{
    if(!draft)return
    const serial=++validationSerial.current
    setChecking(true)
    const timer=window.setTimeout(()=>{
      validateEditableDraft(draft).then(result=>{if(serial===validationSerial.current){setValidation(result);setChecking(false)}})
        .catch(e=>{if(serial===validationSerial.current){setError(shortError(e));setValidation(null);setChecking(false)}})
    },180)
    return()=>window.clearTimeout(timer)
  },[draft])
  const courses=useMemo(()=>catalog?.courses.filter(c=>c.status!=='completed')||[],[catalog])
  const byCode=useMemo(()=>new Map<string,AcademicCourse>(courses.map(c=>[c.code,c] as const)),[courses])
  const allocated=new Set(draft?.semesters.flatMap(s=>s.courses)||[])
  const unassigned=courses.filter(c=>!allocated.has(c.code))
  const validationErrors=validation?.validation.violations||[]

  const modify=(next:EditableDraft,message='Plan changed. Validation has been requested.')=>{
    if(draft)setHistory(h=>[...h.slice(-9),copy(draft)])
    setDraft(copy(next));setValidation(null);setNotice(message);setError('');setComparison(null)
  }
  const move=(code:string,term:number|null)=>{
    if(!draft||!byCode.has(code))return
    const current=draft.semesters.find(s=>s.courses.includes(code))?.term??null
    if(current===term)return
    const updated=copy(draft)
    updated.semesters.forEach(s=>{s.courses=s.courses.filter(c=>c!==code)})
    if(term!==null){const target=updated.semesters.find(s=>s.term===term);if(!target)return;target.courses.push(code)}
    modify(updated,`${code} moved to ${labelTerm(term)}. Checking the new schedule…`)
  }
  const changeOptions=(changed:Partial<PlanningOptions>)=>{
    if(!draft)return
    const scenario={...draft.scenario,...changed}
    modify(normalize({...draft,scenario}),'Constraints changed; existing allocations have not been regenerated.')
  }
  const autoGenerate=async()=>{
    if(!draft)return
    setBusy(true);setError('')
    try{const next=fromPlan(await fetchGeneratedPlan(draft.scenario));modify(next,'Generated a new plan with the deterministic solver.');}
    catch(e){setError(shortError(e))}finally{setBusy(false)}
  }
  const undo=()=>{
    if(!history.length)return
    setDraft(history[history.length-1]);setValidation(null);setHistory(h=>h.slice(0,-1));setNotice('Restored previous allocation.');setComparison(null)
  }
  const reset=()=>{if(baseline)modify(baseline,'Restored the original validated baseline.')}
  const save=async()=>{
    if(!draft||!saveName.trim())return
    setBusy(true);setError('')
    try{const saved=await saveEditableDraft(saveName.trim(),draft);await loadVersions();setNotice(`Saved “${saved.name}” as ${saved.label.toLowerCase()}.`)}
    catch(e){setError(shortError(e))}finally{setBusy(false)}
  }
  const restore=()=>{
    const version=versions.find(v=>v.id===compareTo)
    if(!version)return
    modify(normalize({scenario:version.scenario,semesters:version.semesters}),`Loaded “${version.name}” into the editor (saved version is unchanged).`)
  }
  const deleteVersion=async()=>{
    const version=versions.find(v=>v.id===compareTo)
    if(!version||!window.confirm(`Delete saved version “${version.name}”? This cannot be undone.`))return
    setBusy(true);setError('')
    try{await deleteSavedPlanVersion(version.id);await loadVersions();setCompareTo('__baseline__');setComparison(null);setNotice('Saved version deleted.')}
    catch(e){setError(shortError(e))}finally{setBusy(false)}
  }
  const compare=async()=>{
    if(!draft||!baseline)return
    const selected=versions.find(v=>v.id===compareTo)
    const before=selected?{scenario:selected.scenario,semesters:selected.semesters}:baseline
    setBusy(true);setError('')
    try{setComparison(await compareEditableDrafts(before,draft));setShowComparison(true)}
    catch(e){setError(shortError(e))}finally{setBusy(false)}
  }
  const receiveDrop=(event:DragEvent<HTMLElement>,term:number|null)=>{
    event.preventDefault()
    const code=event.dataTransfer.getData('text/plain')
    if(code&&byCode.has(code))move(code,term)
    setDragged(null)
  }
  const onDragStart=(event:DragEvent<HTMLDivElement>,code:string)=>{event.dataTransfer.effectAllowed='move';event.dataTransfer.setData('text/plain',code);setDragged(code)}

  if(loading)return <div className="surface-card p9-loading"><Loader2 className="df-spinning"/> Loading the editable academic workspace…</div>
  if(!catalog||!draft||!baseline)return <div className="df-error" role="alert"><AlertCircle/> {error||'Planner unavailable. Check the backend connection.'}</div>
  const options=draft.scenario
  const complete=validation?.validation.complete===true
  const valid=validation?.validation.valid===true
  return <div className="p9-builder">
    <div className="p9-intro">
      <div><span className="df-small-label"><Sparkles size={14}/> INTERACTIVE PLANNING</span><h2>Shape your semester plan.</h2><p>Drag courses between semesters or use the Move menu. Every edit is independently checked against prerequisites, offerings, credit limits and timetable clashes.</p></div>
      <button type="button" className="p9-ai-button" onClick={()=>onAsk('Help me evaluate the risks and constraints of my current academic plan, especially the Data Structures to final-year-project chain.')}><Sparkles size={17}/> Ask Copilot <ArrowRight size={15}/></button>
    </div>

    <div className="p9-toolbar surface-card">
      <div className="p9-controls">
        <label>Maximum credit hours <span><select value={options.credit_limit} onChange={e=>changeOptions({credit_limit:Number(e.target.value)})}>{[18,15,12,9,6,3].map(x=><option value={x} key={x}>{x} credits</option>)}</select><ChevronDown size={14}/></span></label>
        <label>Planning horizon <span><select value={options.horizon} onChange={e=>changeOptions({horizon:Number(e.target.value)})}>{[4,5,6,7,8,9,10].map(x=><option value={x} key={x}>{x} semesters</option>)}</select><ChevronDown size={14}/></span></label>
        <label>First-term exclusion <span><select value={options.unavailable_first_term[0]||''} onChange={e=>changeOptions({unavailable_first_term:e.target.value?[e.target.value]:[]})}><option value="">None</option>{courses.map(c=><option key={c.code} value={c.code}>{c.code}</option>)}</select><ChevronDown size={14}/></span></label>
      </div>
      <div className="p9-toolbar-actions">
        <button type="button" disabled={busy} onClick={()=>void autoGenerate()} className="button-primary"><WandSparkles size={16}/> Auto-plan</button>
        <button type="button" disabled={!history.length||busy} onClick={undo}><Undo2 size={16}/> Undo</button>
        <button type="button" disabled={busy} onClick={reset}><RotateCcw size={16}/> Reset</button>
      </div>
    </div>

    <div className="p9-stats">
      <div><span><Layers3 size={15}/> Courses allocated</span><strong>{allocated.size}<small> / {courses.length}</small></strong><p>{unassigned.length} remain unassigned</p></div>
      <div><span><BookOpenCheck size={15}/> Planned credit hours</span><strong>{courses.filter(c=>allocated.has(c.code)).reduce((s,c)=>s+c.credits,0)}<small> / {catalog.student.credits_remaining}</small></strong><p>Remaining degree curriculum</p></div>
      <div><span><Clock3 size={15}/> Last scheduled term</span><strong>{validation?.metrics.last_scheduled_term?`S${validation.metrics.last_scheduled_term}`:'—'}</strong><p>Not a guaranteed earliest graduation</p></div>
      <div className={valid?(complete?'p9-good':'p9-caution'):'p9-bad'}><span><ShieldCheck size={15}/> Independent validation</span><strong className="p9-status-text">{checking?'Checking…':validation?.label||'Unavailable'}</strong><p>{validationErrors.length} rule violation{validationErrors.length===1?'':'s'}</p></div>
    </div>

    {error&&<div className="df-error" role="alert"><AlertCircle size={16}/>{error}</div>}
    {notice&&<div className="p9-notice" role="status"><Info size={15}/>{notice}</div>}
    <div className="p9-section-heading"><div><span className="df-small-label">SEMESTER CANVAS</span><h3>Build your degree pathway</h3><p>Move cards using drag-and-drop or the accessible course selector. Save drafts even if they are not yet valid.</p></div><span className="p9-synthetic">SYNTHETIC UNIVERSITY DATA</span></div>
    <div className="p9-board" role="group" aria-label="Editable semester allocations">
      {draft.semesters.map((semester:EditableSemester)=>{
        const assigned=semester.courses.map(code=>byCode.get(code)).filter((c):c is AcademicCourse=>Boolean(c))
        const credits=assigned.reduce((s,c)=>s+c.credits,0)
        const errors=matchedViolations(validationErrors,semester.term)
        return <div className={`p9-term ${errors.length?'p9-term-error':''}`} key={semester.term} onDragOver={e=>e.preventDefault()} onDrop={e=>receiveDrop(e,semester.term)}>
          <div className="p9-term-head"><div><span>SEMESTER</span><h4>{semester.term}</h4></div><span className={credits>options.credit_limit?'p9-cap-exceeded':'p9-cap'}>{credits} / {options.credit_limit} CH</span></div>
          <div className="p9-credit-track"><div style={{width:`${Math.min(100,credits/options.credit_limit*100)}%`}}/></div>
          <div className="p9-term-courses">{assigned.map(course=><div className={`p9-course ${dragged===course.code?'p9-dragging':''} ${course.status==='retake'?'p9-retake':''}`} key={course.code} draggable onDragStart={e=>onDragStart(e,course.code)} onDragEnd={()=>setDragged(null)}>
            <div className="p9-course-top"><GripVertical size={15}/><strong>{course.code}</strong><small>{course.credits} CH</small></div><span className="p9-course-name" title={course.name}>{course.name}</span><div className="p9-course-footer"><span>{course.status==='retake'?'RETAKE':course.category}</span><label className="p9-move-label"><span className="sr-only">Move {course.code} to</span><select aria-label={`Move ${course.code} to semester`} value={semester.term} onChange={e=>move(course.code,e.target.value==='unassigned'?null:Number(e.target.value))}><option value={semester.term}>Move to…</option>{draft.semesters.filter(s=>s.term!==semester.term).map(s=><option key={s.term} value={s.term}>Semester {s.term}</option>)}<option value="unassigned">Unassigned</option></select></label></div>
          </div>)}{!assigned.length&&<div className="p9-term-empty"><Plus size={18}/> Drop a course here</div>}</div>
          {errors.length>0&&<div className="p9-term-warning"><AlertCircle size={13}/>{errors.length} issue{errors.length===1?'':'s'}</div>}
        </div>
      })}
    </div>

    <div className="p9-bottom-grid">
      <section className="surface-card p9-unassigned" onDragOver={e=>e.preventDefault()} onDrop={e=>receiveDrop(e,null)}>
        <div className="p9-card-title"><div><h3>Unassigned courses</h3><p>Courses outside your semester plan.</p></div><span className="p9-count">{unassigned.length}</span></div>
        {unassigned.length===0?<div className="p9-empty-good"><CheckCircle2 size={18}/> Every pending course has been allocated.</div>:<div className="p9-pool">{unassigned.map(c=><div key={c.code} className="p9-pool-item" draggable onDragStart={e=>onDragStart(e,c.code)} onDragEnd={()=>setDragged(null)}><div><strong>{c.code}</strong><span>{c.name} · {c.credits} CH</span></div><select aria-label={`Assign ${c.code}`} value="unassigned" onChange={e=>move(c.code,Number(e.target.value))}><option value="unassigned">Assign to…</option>{draft.semesters.map(s=><option key={s.term} value={s.term}>Semester {s.term}</option>)}</select></div>)}</div>}
      </section>
      <section className="surface-card p9-audit">
        <div className="p9-card-title"><div><h3>Rules & conflicts</h3><p>Generated by the server-side academic validator.</p></div><span className={valid?'p9-audit-ok':'p9-audit-alert'}>{valid?<Check size={14}/>:<AlertCircle size={14}/>} {validationErrors.length} issues</span></div>
        {checking?<div className="p9-audit-loading"><Loader2 className="df-spinning" size={17}/> Checking changes…</div>:validationErrors.length?<div className="p9-issue-list">{validationErrors.map((v,i)=><div key={`${v}-${i}`}><AlertCircle size={14}/>{v}</div>)}</div>:<div className="p9-empty-good"><ShieldCheck size={19}/> No detected rule conflicts.{!complete?' Add the missing courses to complete the degree plan.':''}</div>}
        <div className="p9-audit-footer"><LockKeyhole size={14}/> A plan is exportable only when complete and valid.</div>
      </section>
    </div>

    <section className="surface-card p9-versions">
      <div className="p9-card-title"><div><span className="df-small-label">LOCAL PLAN LIBRARY</span><h3>Save versions and compare alternatives</h3><p>Snapshots are stored in SQLite on this computer. Saving does not modify the official or synthetic curriculum.</p></div><CopyCheck size={25}/></div>
      <div className="p9-save-bar"><label><span>Version name</span><input value={saveName} maxLength={80} onChange={e=>setSaveName(e.target.value)} placeholder="e.g. Part-time work plan"/></label><button type="button" onClick={()=>void save()} disabled={busy||saveName.trim().length<2}><Save size={16}/> Save snapshot</button></div>
      <div className="p9-library-bar"><label><span>Compare against</span><select value={compareTo} onChange={e=>{setCompareTo(e.target.value);setComparison(null)}}><option value="__baseline__">Original validated baseline</option>{versions.map(v=><option key={v.id} value={v.id}>{v.name} · {new Date(v.created_at).toLocaleDateString()} · {v.label}</option>)}</select></label><button type="button" disabled={busy||compareTo==='__baseline__'} onClick={restore}><ArrowDownUp size={15}/> Load</button><button type="button" disabled={busy||compareTo==='__baseline__'} className="p9-delete" onClick={()=>void deleteVersion()}><Trash2 size={15}/> Delete</button><button type="button" className="p9-compare-button" disabled={busy} onClick={()=>void compare()}><GitCompareArrows size={15}/> Compare</button><button type="button" disabled={!complete||checking} onClick={()=>exportCSV(draft,catalog)}><Download size={15}/> CSV</button></div>
      <p className="p9-library-help"><Info size={13}/> Restoring a saved plan loads a working copy. Saved snapshots stay unchanged until you explicitly create a new one.</p>
      {showComparison&&comparison&&<div className="p9-comparison"><div className="p9-comparison-top"><h4>Comparison results</h4><span>{comparison.changed_courses.length} changed allocations</span></div><div className="p9-comparison-summary"><span>Earlier: <strong>{comparison.baseline.label}</strong></span><span>Current: <strong>{comparison.candidate.label}</strong></span></div>{!comparison.comparison_is_valid&&<p className="p9-warning-note"><AlertCircle size={14}/> At least one draft has rule violations; differences do not represent a verified feasible alternative.</p>}{comparison.changed_courses.length?<div className="p9-changes"><div className="p9-change-head"><span>Course</span><span>Earlier</span><span>Current</span></div>{comparison.changed_courses.map(c=><div key={c.code}><span><strong>{c.code}</strong><small>{c.name}</small></span><span>{labelTerm(c.before_term)}</span><span>{labelTerm(c.after_term)}</span></div>)}</div>:<div className="p9-empty-good"><CheckCircle2 size={17}/> The semester allocations are identical.</div>}</div>}
    </section>
    <div className="p9-bottom-disclaimer"><ShieldCheck size={16}/> This studio uses synthetic course regulations and independently validated allocations. It does not guarantee the globally fastest graduation date or schedule real faculty sections.</div>
  </div>
}
