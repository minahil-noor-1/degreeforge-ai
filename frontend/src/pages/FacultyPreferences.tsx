import {useEffect,useMemo,useState} from 'react'
import {AlertCircle,BookOpen,CalendarDays,CheckCircle2,Clock3,Loader2,RotateCcw,Save,ShieldAlert,SlidersHorizontal,Users} from 'lucide-react'
import type {FacultyCatalog,FacultyTeacher,FacultyValidation,FacultyPreferences as Preferences} from '../types'
import {resetFacultyPreferences,saveFacultyPreferences} from '../lib/api'

interface Props {catalog:FacultyCatalog; validation:FacultyValidation|null; onSaved:()=>Promise<void>}
const clone=(teacher:FacultyTeacher):Preferences=>({
  preferred_days:[...teacher.preferred_days],preferred_slots:[...teacher.preferred_slots],
  preferred_courses:[...teacher.preferred_courses],unavailable:[...teacher.unavailable],
  max_weekly_sessions:teacher.max_weekly_sessions,
})
const toggle=(items:string[],value:string)=>items.includes(value)?items.filter(x=>x!==value):[...items,value]
const say=(e:unknown)=>e instanceof Error?e.message:'Unable to save preferences'

export default function FacultyPreferences({catalog,validation,onSaved}:Props){
  const [selected,setSelected]=useState(catalog.teachers[0]?.id||'')
  const [prefs,setPrefs]=useState<Preferences|null>(null)
  const [revision,setRevision]=useState(catalog.preference_revision)
  const [busy,setBusy]=useState(false)
  const [dirty,setDirty]=useState(false)
  const [error,setError]=useState('')
  const [notice,setNotice]=useState('')
  const [search,setSearch]=useState('')
  const teacher=useMemo(()=>catalog.teachers.find(t=>t.id===selected),[catalog,selected])
  const staff=useMemo(()=>catalog.teachers.filter(t=>`${t.name} ${t.specialization} ${t.id}`.toLowerCase().includes(search.toLowerCase())),[catalog,search])
  const load=validation?.teacher_workloads.find(w=>w.teacher_id===selected)
  useEffect(()=>{setRevision(catalog.preference_revision)},[catalog.preference_revision])
  useEffect(()=>{if(teacher){setPrefs(clone(teacher));setDirty(false);setError('')}},[selected,teacher])
  const choose=(id:string)=>{
    if(dirty&&!window.confirm('Discard unsaved preferences for this instructor?'))return
    setSelected(id);setNotice('')
  }
  const update=(partial:Partial<Preferences>)=>{if(prefs){setPrefs({...prefs,...partial});setDirty(true);setNotice('')}}
  const save=async()=>{
    if(!prefs||!teacher)return
    setBusy(true);setError('')
    try{
      const result=await saveFacultyPreferences(teacher.id,prefs,revision)
      setRevision(result.revision);await onSaved();setDirty(false)
      setNotice(`Preferences saved for ${teacher.name}. Existing timetable allocations will be revalidated; use Rebuild Schedule to apply new preferences.`)
    }catch(e){setError(say(e))}finally{setBusy(false)}
  }
  const reset=async()=>{
    if(!teacher||!window.confirm(`Reset ${teacher.name}'s preferences to synthetic catalog defaults?`))return
    setBusy(true);setError('')
    try{
      const result=await resetFacultyPreferences(teacher.id,revision)
      setRevision(result.revision);await onSaved();setDirty(false)
      setNotice(`Restored default preferences for ${teacher.name}.`)
    }catch(e){setError(say(e))}finally{setBusy(false)}
  }
  if(!teacher||!prefs)return <div className="surface-card p10-preference-empty">Select an instructor to edit preferences.</div>
  return <div className="p10-preferences-layout">
    <aside className="surface-card p10-faculty-list">
      <div className="p10-pref-panel-heading"><div><span className="df-small-label">FACULTY DIRECTORY</span><h3>{catalog.teachers.length} instructors</h3></div><Users size={19}/></div>
      <label className="sr-only" htmlFor="p10-teacher-search">Find instructor</label>
      <input id="p10-teacher-search" value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search name or specialty…"/>
      <div className="p10-faculty-list-scroll">
        {staff.map(t=>{const w=validation?.teacher_workloads.find(x=>x.teacher_id===t.id)
          return <button type="button" key={t.id} onClick={()=>choose(t.id)} aria-pressed={selected===t.id} className={selected===t.id?'active':''}>
            <span className="p10-faculty-avatar">{t.name.split(' ').slice(-2).map(n=>n[0]).join('')}</span>
            <span><strong>{t.name}</strong><small>{t.specialization}</small><small>{w?.scheduled??0}/{t.max_weekly_sessions} teaching hours/week</small></span>
          </button>
        })}
      </div>
    </aside>
    <div className="p10-pref-editor-stack">
      <section className="surface-card p10-pref-editor">
        <div className="p10-pref-panel-heading"><div><span className="df-small-label">FACULTY PREFERENCES</span><h3>{teacher.name}</h3><p>{teacher.specialization} · {teacher.id}</p></div><SlidersHorizontal size={20}/></div>
        <div className="p10-pref-summary">
          <span><Clock3 size={15}/> Current load <strong>{load?.scheduled??0} h/week</strong></span>
          <span><CheckCircle2 size={15}/> Preferred matches <strong>{load?.preference_percentage??'—'}%</strong></span>
          <span><BookOpen size={15}/> Qualified subjects <strong>{teacher.qualified_courses.length}</strong></span>
        </div>
        <div className="p10-pref-rules"><div><CheckCircle2 size={16}/><span><strong>Soft preferences</strong> guide automatic scheduling. A nonpreferred time or subject does not make a timetable invalid.</span></div><div><ShieldAlert size={16}/><span><strong>Hard unavailability and teaching-load limits</strong> are enforced. Changing them can make an existing schedule invalid.</span></div></div>
        <div className="p10-pref-block"><div className="p10-pref-title"><CalendarDays size={17}/><div><h4>Preferred teaching days</h4><p>Leave none selected for no day preference.</p></div></div><div className="p10-toggle-row">{catalog.days.map(day=><button type="button" aria-pressed={prefs.preferred_days.includes(day)} className={prefs.preferred_days.includes(day)?'selected':''} key={day} onClick={()=>update({preferred_days:toggle(prefs.preferred_days,day)})}>{day}</button>)}</div></div>
        <div className="p10-pref-block"><div className="p10-pref-title"><Clock3 size={17}/><div><h4>Preferred hours</h4><p>Soft preferred start times, in 60-minute blocks.</p></div></div><div className="p10-toggle-row">{catalog.slots.map(slot=><button type="button" aria-pressed={prefs.preferred_slots.includes(slot)} className={prefs.preferred_slots.includes(slot)?'selected':''} key={slot} onClick={()=>update({preferred_slots:toggle(prefs.preferred_slots,slot)})}>{slot}</button>)}</div></div>
        <div className="p10-pref-block"><div className="p10-pref-title"><BookOpen size={17}/><div><h4>Preferred subjects</h4><p>Choose from qualified subjects only. Preferences do not create new qualifications.</p></div></div><div className="p10-subject-choices">{teacher.qualified_courses.map(code=>{const course=catalog.sections.find(s=>s.course_code===code);return <label key={code} className={prefs.preferred_courses.includes(code)?'selected':''}><input type="checkbox" checked={prefs.preferred_courses.includes(code)} onChange={()=>update({preferred_courses:toggle(prefs.preferred_courses,code)})}/><span><strong>{code}</strong>{course?.course_name&&<small>{course.course_name}</small>}</span></label>})}</div></div>
        <div className="p10-pref-block"><div className="p10-pref-title"><Users size={17}/><div><h4>Maximum weekly teaching hours</h4><p>One scheduled meeting equals one teaching hour.</p></div></div><div className="p10-pref-load"><input type="range" min={1} max={20} value={prefs.max_weekly_sessions} onChange={e=>update({max_weekly_sessions:Number(e.target.value)})} aria-label="Maximum weekly teaching hours"/><strong>{prefs.max_weekly_sessions} h/week</strong></div></div>
        <div className="p10-pref-block"><div className="p10-pref-title"><ShieldAlert size={17}/><div><h4>Blocked availability — hard restriction</h4><p>Click a cell to mark a day and time unavailable. Darkened cells are blocked.</p></div></div><div className="p10-preference-grid-wrap"><div className="p10-preference-grid"><span>Time</span>{catalog.days.map(day=><strong key={day}>{day}</strong>)}{catalog.slots.map(slot=><div key={slot} className="p10-preference-grid-row"><span>{slot}</span>{catalog.days.map(day=>{const key=`${day}:${slot}`,blocked=prefs.unavailable.includes(key);return <button key={day} type="button" className={blocked?'blocked':''} aria-label={`${day} ${slot}: ${blocked?'unavailable':'available'}`} aria-pressed={blocked} onClick={()=>update({unavailable:toggle(prefs.unavailable,key)})}>{blocked?'×':'✓'}</button>})}</div>)}</div></div></div>
        {error&&<div className="df-error" role="alert"><AlertCircle size={16}/>{error}</div>}
        {notice&&<div className="p9-notice" role="status"><CheckCircle2 size={15}/>{notice}</div>}
        <div className="p10-pref-actions"><button type="button" className="button-primary" disabled={!dirty||busy} onClick={()=>void save()}>{busy?<Loader2 className="df-spinning" size={15}/>:<Save size={15}/>} Save preferences {dirty?'•':''}</button><button type="button" disabled={busy} onClick={()=>void reset()}><RotateCcw size={15}/> Restore defaults</button></div>
      </section>
    </div>
  </div>
}
