import {useEffect,useRef} from 'react'
import {BookOpenCheck,HelpCircle,Info,Lightbulb,ShieldCheck,X} from 'lucide-react'

export type HelpTopic = 'overview'|'studio'|'builder'|'scenario'|'map'|'faculty'|'preferences'|'insights'|'academic-report'|'faculty-report'|'rooms-report'|'agents'|'knowledge'|'memory'|'settings'|'evaluation'
type HelpContent={title:string;summary:string;steps:string[];rules:string[];tip:string}

/** Every entry describes functionality that exists in the shipped project. */
export const HELP_CONTENT: Record<HelpTopic,HelpContent> = {
 overview:{title:'Overview',summary:'Your starting point for the synthetic student profile and academic progress.',steps:['Review completed credits and remaining courses.','Open Planning Studio to build or revise a semester plan.','Use Ask AI for explanations, not for unchecked course allocations.'],rules:['Progress is based on a synthetic demonstration record.','Course allocation validity is calculated by the Python planning engine.'],tip:'Begin with Planning Studio → Plan Builder to create a schedule you can validate and save.'},
 studio:{title:'Planning Studio',summary:'Student plans, what-if scenarios, course dependencies and teaching timetables share one workspace.',steps:['Choose the appropriate view using the four studio tabs.','Use Plan Builder to edit; Scenario Lab to automatically replan.','Use Teaching Schedule to assign instructors, rooms and meeting times.'],rules:['Student course allocations and faculty timetable meetings use separate validation engines.','A generated feasible plan is not necessarily globally optimal.'],tip:'To reduce screen clutter, work in one tab at a time; returning to a tab preserves its local editing state.'},
 builder:{title:'Plan Builder',summary:'Arrange remaining courses into semesters, validate constraints, and save named snapshots.',steps:['Move a course using drag-and-drop or its destination selector.','Inspect validation issues; undo or revise invalid moves.','Save a named snapshot and compare it against the current draft.'],rules:['Prerequisites, offerings, credit limits and conflicts are checked server-side.','Only complete and validated plans can be exported as validated schedules.'],tip:'Try moving CS201 after CS302 to see how prerequisite validation prevents an invalid pathway.'},
 scenario:{title:'Scenario Lab',summary:'Compare the original degree plan with one recalculated under changed constraints.',steps:['Select the semester credit-hour limit.','Optionally exclude a course from the first planning term.','Run the comparison to inspect shifted courses and graduation effects.'],rules:['The schedule is feasible under the modeled constraints, but global optimality is not certified.','Saving a manually customized plan is done in Plan Builder.'],tip:'A smaller credit limit does not always delay graduation: prerequisite order can be the tighter constraint.'},
 map:{title:'Course Dependencies',summary:'Explore which courses are unlocked or blocked by prerequisites.',steps:['Search for a course by code or title.','Select a node to inspect upstream and downstream dependencies.','Return to Plan Builder to act on what you learned.'],rules:['The graph comes from the synthetic curriculum, not official institutional rules.'],tip:'Inspect CS201 → CS302 → SE401 → SE402 to see a cascading delay.'},
 faculty:{title:'Teaching Schedule',summary:'Allocate teaching meetings by section, instructor, room, day and time.',steps:['Choose Timetable to view meetings, or Faculty Preferences to set instructor requirements.','Use the Assignment Register to find unassigned meetings and filter by subject, cohort or section.','Fill open slots, validate, save, then print by instructor, cohort or room.'],rules:['Availability, qualifications, capacity, workload and time overlaps are hard constraints.','Preferred times/days/subjects are soft objectives, not absolute prohibitions.','Drafts with conflicts must not be described as approved timetables.'],tip:'The Assignment Register starts with unassigned meetings to keep a 96-meeting schedule manageable.'},
 preferences:{title:'Faculty Preferences',summary:'Set instructor priorities separately from the timetable itself.',steps:['Choose a teacher from the directory.','Select preferred subjects, days and teaching hours.','Mark unavailable slots and configure maximum weekly load; save preferences.'],rules:['Blocked slots and workload limits are enforced.','Preferred slots are ranked, not guaranteed.','Preferences influence a regenerated schedule; existing assignments are not silently rewritten.'],tip:'After updating preferences, return to Timetable and rebuild or fill remaining slots.'},
 insights:{title:'Insights & Reports',summary:'Visualize academic progress, workload, teacher preferences and room utilization from saved data.',steps:['Select the academic plan and faculty timetable sources.','Switch between Academic, Faculty and Rooms analytics.','Export PDF or the CSV table you need.'],rules:['Incomplete or conflicting sources are labelled honestly in reports.','Charts describe the selected data; no historical trend is assumed without source data.'],tip:'For meaningful faculty utilization metrics, generate and save a complete timetable first.'},
 'academic-report':{title:'Academic report',summary:'Monitor credits earned, pending categories and semester workload.',steps:['Select the desired plan version.','Review credit load and degree completion charts.','Use Planning Studio to change any allocation.'],rules:['The saved source determines the displayed results.'],tip:'Compare a 12-credit plan with the baseline to identify real course shifts.'},
 'faculty-report':{title:'Faculty & preference report',summary:'Inspect teaching loads and soft preference satisfaction.',steps:['Select your saved faculty timetable source.','Compare allocated hours with instructor load limits.','Inspect preference misses and return to Faculty Preferences when necessary.'],rules:['Preference misses are not hard-rule conflicts.','A teacher may miss several preference dimensions in one meeting.'],tip:'Avoid equating a conflict-free timetable with a preference-optimal timetable.'},
 'rooms-report':{title:'Rooms & conflicts',summary:'Inspect classroom availability, occupied slots and detected scheduling issues.',steps:['Select a timetable version.','Review the room/day occupancy heatmap.','Inspect conflicts and resolve them in the timetable editor.'],rules:['Overlapping bookings count only once toward occupancy.','Unavailable room slots are excluded from available capacity.'],tip:'Use the room filter in Teaching Schedule to inspect overloaded spaces.'},
 agents:{title:'Agent Inspector',summary:'Inspect the Supervisor routing decisions and actual tool execution.',steps:['Choose a workflow and its tools.','Run it with or without LLM assistance.','Review execution events and result provenance.'],rules:['Fallback routing is labelled; it is not presented as an LLM decision.','An MCP claim requires a successful protocol invocation.'],tip:'Run one workflow without an LLM first to isolate tool and scheduling behavior.'},
 knowledge:{title:'Knowledge Sources',summary:'Search local synthetic policy documents with embeddings and citations.',steps:['Build or refresh the Chroma index.','Search a question and inspect cited passages.','Upload your own authorized TXT, Markdown, or text-based PDF documents.'],rules:['RAG sources and persistent user memory are distinct stores.','Uploaded policies are not automatically authoritative university regulations.'],tip:'Ask about the CS201 retake chain, then inspect the cited source lines.'},
 memory:{title:'Profiles & Memory',summary:'Manage saved preferences and separate chat sessions on this computer.',steps:['Create or select a local memory profile.','Save a credit-load preference or study goal.','Open a new session and ask the agent to recall that preference.'],rules:['Only the LangGraph conversation mode uses this session memory.','Profiles are local data, not secure authenticated accounts.'],tip:'Keep real student personal information out of this synthetic demonstration.'},
 settings:{title:'Model Settings',summary:'Configure which LLM provider DegreeForge calls.',steps:['Choose Groq, OpenRouter or Ollama.','Check backend readiness and configured model availability.','Use the Copilot to test an actual answer.'],rules:['API keys remain in the backend .env file.','Free-tier quotas, model availability and inference latency may change.'],tip:'Use Groq for cloud access and Ollama when offline execution matters.'},
 evaluation:{title:'Developer Verification',summary:'Run explicit system checks and generate truthful runtime evidence.',steps:['Select LangGraph, Chroma and MCP checks.','Enable live LLM testing only when needed.','Review individual failures and export the evidence report.'],rules:['Skipped checks are not passes.','A mocked unit test is not evidence of a live MCP or provider request.'],tip:'This is a technical demonstration utility, not a daily planning requirement.'},
}
interface Props{topic:HelpTopic;open:boolean;onClose:()=>void}
export default function HelpPanel({topic,open,onClose}:Props){
 const panel=useRef<HTMLElement>(null)
 const previous=useRef<HTMLElement|null>(null)
 useEffect(()=>{
  if(!open)return
  previous.current=document.activeElement as HTMLElement
  const old=document.body.style.overflow
  document.body.style.overflow='hidden'
  const frame=requestAnimationFrame(()=>panel.current?.querySelector<HTMLButtonElement>('button')?.focus())
  const key=(event:KeyboardEvent)=>{
   if(event.key==='Escape'){event.preventDefault();onClose()}
   if(event.key==='Tab'&&panel.current){
    const focusables=[...panel.current.querySelectorAll<HTMLElement>('button:not(:disabled),a[href],input:not(:disabled)')]
    if(!focusables.length)return
    const first=focusables[0],last=focusables[focusables.length-1]
    if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus()}
    else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus()}
   }
  }
  document.addEventListener('keydown',key)
  return()=>{cancelAnimationFrame(frame);document.body.style.overflow=old;document.removeEventListener('keydown',key);previous.current?.focus()}
 },[open])
 if(!open)return null
 const content=HELP_CONTENT[topic]
 return <div className="df-help-layer">
  <button className="df-help-backdrop" type="button" aria-label="Close help" onClick={onClose}/>
  <aside className="df-help-panel" ref={panel} role="dialog" aria-modal="true" aria-labelledby="df-help-title">
   <div className="df-help-top"><div className="df-help-icon"><HelpCircle size={22}/></div><div><small>CONTEXTUAL GUIDE</small><h2 id="df-help-title">{content.title}</h2></div><button aria-label="Close help" className="df-help-close" onClick={onClose}><X size={21}/></button></div>
   <p className="df-help-summary">{content.summary}</p>
   <section className="df-help-section"><h3><BookOpenCheck size={17}/> How to use it</h3><ol>{content.steps.map(s=><li key={s}>{s}</li>)}</ol></section>
   <section className="df-help-section"><h3><ShieldCheck size={17}/> Rules & limitations</h3><ul>{content.rules.map(r=><li key={r}>{r}</li>)}</ul></section>
   <div className="df-help-tip"><Lightbulb size={18}/><p><strong>Useful tip</strong>{content.tip}</p></div>
   <div className="df-help-foot"><Info size={15}/> Help is built into this local app. Nothing is sent to an external service.</div>
  </aside>
 </div>
}
