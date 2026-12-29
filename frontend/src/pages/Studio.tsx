import {useState, type KeyboardEvent} from 'react'
import type {FacultySchedulingContext} from '../types'
import type {HelpTopic} from '../components/HelpPanel'
import {ArrowRight, BookOpenCheck, CalendarRange, GitBranch, HelpCircle, Layers3, Sparkles, Users} from 'lucide-react'
import Planner from './Planner'
import PlanBuilder from './PlanBuilder'
import Dependencies from './Dependencies'
import FacultySchedule from './FacultySchedule'

type StudioView = 'builder'|'scenario'|'map'|'faculty'
const VIEWS:StudioView[]=['builder','scenario','map','faculty']
interface Props {onAsk:(prompt:string,context?:FacultySchedulingContext)=>void;onHelp:(topic?:HelpTopic)=>void; initialView?:'plan'|'map'}
export default function Studio({onAsk,onHelp,initialView='plan'}:Props){
  const [view,setView]=useState<StudioView>(()=>{
    const existing=localStorage.getItem('degreeforge_studio_view')
    if(existing==='map'||existing==='scenario'||existing==='builder'||existing==='faculty')return existing
    if(existing==='plan')return 'scenario'
    return initialView==='map'?'map':'builder'
  })
  const choose=(next:StudioView)=>{setView(next);localStorage.setItem('degreeforge_studio_view',next)}
  const tabKey=(event:KeyboardEvent<HTMLDivElement>)=>{
    if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return
    event.preventDefault()
    const index=VIEWS.indexOf(view)
    const next=event.key==='Home'?VIEWS[0]:event.key==='End'?VIEWS[VIEWS.length-1]:VIEWS[(index+(event.key==='ArrowLeft'?-1:1)+VIEWS.length)%VIEWS.length]
    choose(next)
    event.currentTarget.querySelectorAll<HTMLButtonElement>('[role=tab]')[VIEWS.indexOf(next)]?.focus()
  }
  return <div className="v8-studio page-stack">
    <div className="v8-module-banner">
      <div className="v8-module-icon"><CalendarRange size={24}/></div>
      <div><span className="v8-overline">PLANNING STUDIO</span><h1>Manage academic plans</h1><p>Degree pathways, course requirements and teaching schedules.</p></div>
      <button className="df-page-help" type="button" onClick={()=>onHelp(({builder:'builder',scenario:'scenario',map:'map',faculty:'faculty'} as Record<StudioView,HelpTopic>)[view])} aria-label="Help with this planning view" title="What does this view do?"><HelpCircle size={17}/> Guide</button>
      <button type="button" onClick={()=>onAsk(view==='map'?'Explain the prerequisite chain from CS201 to the final-year project with citations.':view==='faculty'?'Explain good teaching timetable practices and common clash types. Do not pretend to access the current timetable.':'Help me understand the academic constraints and risks in my degree pathway.')} className="v8-context-ask"><Sparkles size={16}/> Ask AI <ArrowRight size={15}/></button>
    </div>
    <div className="v8-studio-tabs p9-studio-tabs" role="tablist" aria-label="Planning Studio views" onKeyDown={tabKey}>
      <button type="button" role="tab" id="studio-tab-builder" aria-controls="studio-panel-builder" aria-selected={view==='builder'} className={view==='builder'?'active':''} onClick={()=>choose('builder')}><Layers3 size={17}/> Plan builder <span>Move, validate, save</span></button>
      <button type="button" role="tab" id="studio-tab-scenario" aria-controls="studio-panel-scenario" aria-selected={view==='scenario'} className={view==='scenario'?'active':''} onClick={()=>choose('scenario')}><CalendarRange size={17}/> Scenario lab <span>Automatic replanning</span></button>
      <button type="button" role="tab" id="studio-tab-map" aria-controls="studio-panel-map" aria-selected={view==='map'} className={view==='map'?'active':''} onClick={()=>choose('map')}><GitBranch size={17}/> Dependencies <span>Course relationships</span></button>
      <button type="button" role="tab" id="studio-tab-faculty" aria-controls="studio-panel-faculty" aria-selected={view==='faculty'} className={view==='faculty'?'active':''} onClick={()=>choose('faculty')}><Users size={17}/> Teaching schedule <span>Faculty & rooms</span></button>
    </div>
    <div className="v8-studio-content" id={`studio-panel-${view}`} role="tabpanel" aria-labelledby={`studio-tab-${view}`}>
      {view==='builder'?<PlanBuilder onAsk={onAsk}/>:view==='scenario'?<Planner/>:view==='faculty'?<FacultySchedule onAsk={onAsk} onHelp={()=>onHelp('faculty')}/>:<Dependencies onPlanner={()=>choose('builder')}/>}
    </div>
    <div className="v8-source-note"><BookOpenCheck size={15}/> DegreeForge uses a synthetic university curriculum. Student plans and faculty timetables use separate Python rule engines, not guessed LLM allocations.</div>
  </div>
}
