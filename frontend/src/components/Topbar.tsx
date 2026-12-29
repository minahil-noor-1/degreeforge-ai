import { useEffect, useRef, useState } from 'react'
import {
  Activity, BookOpenText, BrainCircuit, CheckCircle2, ChevronDown, ChevronRight, CircleUserRound,
  Database, FlaskConical, HelpCircle, Menu, Monitor, Moon, Network, Settings2, Sparkles, Sun, WifiOff, X,
} from 'lucide-react'
import type { PageId } from '../types'
import {THEME_OPTIONS,type ThemePreference} from '../lib/theme'

const names: Record<PageId, string> = {
  overview:'Overview', studio:'Planning Studio', insights:'Insights & Reports', planner:'Planning Studio', dependencies:'Planning Studio',
  agents:'Agent Inspector', knowledge:'Knowledge Sources', copilot:'AI Copilot', memory:'Profiles & Memory', evaluation:'Developer Verification', settings:'Model Settings',
}
const utilities: {page:PageId;title:string;detail:string;icon:typeof Database}[] = [
  {page:'memory',title:'Profiles & Memory',detail:'Saved preferences and sessions',icon:Database},
  {page:'knowledge',title:'Knowledge Sources',detail:'Policy documents and semantic search',icon:BookOpenText},
  {page:'settings',title:'Model Settings',detail:'Groq, OpenRouter and Ollama',icon:Settings2},
  {page:'agents',title:'Agent Inspector',detail:'Tool calls and workflow traces',icon:Network},
  {page:'evaluation',title:'Developer Verification',detail:'Live integration tests and evidence',icon:FlaskConical},
]
interface Props {page:PageId;backendOnline:boolean;onMenu:()=>void;onGoCopilot:()=>void;onNavigate:(page:PageId)=>void;onHelp:()=>void;theme:ThemePreference;onTheme:(theme:ThemePreference)=>void}
export default function Topbar({page,backendOnline,onMenu,onGoCopilot,onNavigate,onHelp,theme,onTheme}:Props){
  const [accountOpen,setAccountOpen]=useState(false)
  const [themeOpen,setThemeOpen]=useState(false)
  const themeDropdown=useRef<HTMLDivElement>(null)
  const dropdown=useRef<HTMLDivElement>(null)
  useEffect(()=>{
    if(!accountOpen)return
    const outside=(event:PointerEvent)=>{if(dropdown.current && !dropdown.current.contains(event.target as Node))setAccountOpen(false)}
    const escape=(event:KeyboardEvent)=>{if(event.key==='Escape')setAccountOpen(false)}
    document.addEventListener('pointerdown',outside);document.addEventListener('keydown',escape)
    return()=>{document.removeEventListener('pointerdown',outside);document.removeEventListener('keydown',escape)}
  },[accountOpen])
  useEffect(()=>{
    if(!themeOpen)return
    const outside=(event:PointerEvent)=>{if(themeDropdown.current&&!themeDropdown.current.contains(event.target as Node))setThemeOpen(false)}
    const escape=(event:KeyboardEvent)=>{if(event.key==='Escape')setThemeOpen(false)}
    document.addEventListener('pointerdown',outside);document.addEventListener('keydown',escape)
    return()=>{document.removeEventListener('pointerdown',outside);document.removeEventListener('keydown',escape)}
  },[themeOpen])
  const ThemeIcon=theme==='dark'?Moon:theme==='light'?Sun:Monitor
  return <header className="topbar v8-topbar">
    <div className="topbar-left">
      <button className="icon-button hamburger" aria-label="Open navigation" onClick={onMenu}><Menu size={20}/></button>
      <span className="breadcrumb-origin">Workspace</span><ChevronRight size={14} className="breadcrumb-chevron"/><strong>{names[page]}</strong>
    </div>
    <div className="topbar-right v8-top-actions">
      <div className={`connection-pill ${backendOnline?'is-online':'is-offline'}`} title={backendOnline?'FastAPI responded to a health check':'Connection not confirmed'}>
        {backendOnline?<CheckCircle2 size={14}/>:<WifiOff size={14}/>}<span className="v8-connection-text">{backendOnline?'System online':'API offline'}</span>
      </div>
      <span className="v8-developer">Developed by <strong>Minahil Noor</strong></span>
      <button className="df-top-icon" type="button" aria-label="Help with this page" title="Help with this page · F1" onClick={onHelp}><HelpCircle size={19}/></button>
      <div className="df-theme-wrap" ref={themeDropdown}>
        <button className="df-top-icon" type="button" aria-label="Change appearance" title="Appearance: light, dark or system" aria-haspopup="menu" aria-expanded={themeOpen} onClick={()=>{setThemeOpen(v=>!v);setAccountOpen(false)}}><ThemeIcon size={19}/></button>
        {themeOpen&&<div className="df-theme-menu" role="menu" aria-label="Appearance preference"><div className="df-theme-title">APPEARANCE</div>{THEME_OPTIONS.map(option=>{
          const Icon=option.value==='light'?Sun:option.value==='dark'?Moon:Monitor
          return <button key={option.value} type="button" role="menuitemradio" aria-checked={theme===option.value} onClick={()=>{onTheme(option.value);setThemeOpen(false)}}><Icon size={17}/><span><strong>{option.label}</strong><small>{option.description}</small></span>{theme===option.value&&<CheckCircle2 size={16} className="df-theme-selected"/>}</button>
        })}</div>}
      </div>
      <button className="topbar-action v8-ask-button" onClick={onGoCopilot} type="button"><Sparkles size={17}/><span>Ask AI</span><kbd>Ctrl K</kbd></button>
      <div className="v8-account-wrap" ref={dropdown}>
        <button className={`v8-account-trigger ${accountOpen?'is-open':''}`} aria-expanded={accountOpen} aria-haspopup="menu" aria-controls="degreeforge-account-menu" aria-label="Open workspace and settings menu" onClick={()=>setAccountOpen(v=>!v)} type="button">
          <CircleUserRound size={19}/><ChevronDown size={13}/>
        </button>
        {accountOpen&&<div id="degreeforge-account-menu" className="v8-account-menu" role="menu" aria-label="Workspace and developer utilities">
          <div className="v8-account-heading"><span className="v8-account-icon"><BrainCircuit size={19}/></span><div><strong>Local workspace</strong><small>Synthetic data · no authentication</small></div><button aria-label="Close workspace menu" onClick={()=>setAccountOpen(false)}><X size={15}/></button></div>
          <div className="v8-account-menu-label">WORKSPACE</div>
          {utilities.slice(0,3).map(({page:destination,title,detail,icon:Icon})=><button key={destination} className={`v8-account-item ${page===destination?'is-current':''}`} role="menuitem" onClick={()=>{onNavigate(destination);setAccountOpen(false)}} type="button"><Icon size={18}/><span><strong>{title}</strong><small>{detail}</small></span><ChevronRight size={14}/></button>)}
          <details className="df-advanced-tools">
            <summary><Network size={16}/> Advanced / Diagnostics <ChevronDown size={14}/></summary>
            <div className="df-advanced-list">{utilities.slice(3).map(({page:destination,title,detail,icon:Icon})=><button key={destination} className={`v8-account-item ${page===destination?'is-current':''}`} role="menuitem" onClick={()=>{onNavigate(destination);setAccountOpen(false)}} type="button"><Icon size={18}/><span><strong>{title}</strong><small>{detail}</small></span><ChevronRight size={14}/></button>)}</div>
          </details>
          <div className="v8-account-bottom"><Activity size={14}/> Local workspace · no account required</div>
        </div>}
      </div>
    </div>
  </header>
}
