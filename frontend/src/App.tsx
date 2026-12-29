import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Sparkles, X } from 'lucide-react'
import Sidebar from './components/Sidebar'
import Topbar from './components/Topbar'
import HelpPanel, {type HelpTopic} from './components/HelpPanel'
import {applyTheme,readThemePreference,resolveTheme,type ThemePreference} from './lib/theme'
import Overview from './pages/Overview'
import Studio from './pages/Studio'
import Insights from './pages/Insights'
import Agents from './pages/Agents'
import Knowledge from './pages/Knowledge'
import Copilot from './pages/Copilot'
import Settings from './pages/Settings'
import Memory from './pages/Memory'
import Evaluation from './pages/Evaluation'
import { fallbackDashboard } from './data/fallback'
import { fetchDashboard, fetchProviders, healthCheck } from './lib/api'
import type { Dashboard, FacultySchedulingContext, PageId, ProviderId, ProvidersResponse } from './types'

function App() {
  const [page, setPage] = useState<PageId>('overview')
  const [helpOpen,setHelpOpen]=useState(false)
  const [helpTopic,setHelpTopic]=useState<HelpTopic>('overview')
  const [theme,setTheme]=useState<ThemePreference>(readThemePreference)
  const openHelp=(topic?:HelpTopic)=>{setHelpTopic(topic||({overview:'overview',studio:'studio',insights:'insights',agents:'agents',knowledge:'knowledge',evaluation:'evaluation',memory:'memory',settings:'settings',planner:'studio',dependencies:'map',copilot:'studio'} as Record<PageId,HelpTopic>)[page]);setHelpOpen(true);setCopilotOpen(false)}
  useEffect(()=>{
    const sync=()=>applyTheme(resolveTheme(theme))
    sync()
    try{localStorage.setItem('degreeforge_theme',theme)}catch{/* Persistence is optional */}
    const media=window.matchMedia?.('(prefers-color-scheme: light)')
    if(theme==='system')media?.addEventListener('change',sync)
    return()=>{if(theme==='system')media?.removeEventListener('change',sync)}
  },[theme])
  const [memoryProfileId,setMemoryProfileId] = useState<string|null>(()=>localStorage.getItem('degreeforge_memory_profile'))
  const [memorySessionId,setMemorySessionId] = useState<string|null>(()=>localStorage.getItem('degreeforge_memory_session'))
  const onProfile = (id:string|null) => {setMemoryProfileId(id);if(id)localStorage.setItem('degreeforge_memory_profile',id);else localStorage.removeItem('degreeforge_memory_profile')}
  const onSession = (id:string|null) => {setMemorySessionId(id);if(id)localStorage.setItem('degreeforge_memory_session',id);else localStorage.removeItem('degreeforge_memory_session')}
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [copilotOpen, setCopilotOpen] = useState(false)
  const [copilotPreset, setCopilotPreset] = useState<{id:number;text:string;context?:FacultySchedulingContext}>({id:0,text:''})
  const priorFocus = useRef<HTMLElement|null>(null)
  const copilotPanel = useRef<HTMLDivElement|null>(null)
  const [dashboard, setDashboard] = useState<Dashboard>(fallbackDashboard)
  const [backendOnline, setBackendOnline] = useState(false)
  const [dashboardLoaded, setDashboardLoaded] = useState(false)
  const [provider, setProvider] = useState<ProviderId>('groq')
  const [providers, setProviders] = useState<ProvidersResponse | null>(null)

  useEffect(() => {
    let active = true
    Promise.allSettled([healthCheck(), fetchDashboard(), fetchProviders()]).then(results => {
      if (!active) return
      if (results[0].status === 'fulfilled') setBackendOnline(true)
      if (results[1].status === 'fulfilled') { setDashboard(results[1].value); setDashboardLoaded(true) }
      if (results[2].status === 'fulfilled') { setProviders(results[2].value);setProvider(results[2].value.default_provider) }
    })
    return () => { active = false }
  }, [])
  const openCopilot = (text?:string, context?:FacultySchedulingContext) => {
    if(!copilotOpen)priorFocus.current=document.activeElement as HTMLElement
    if(text)setCopilotPreset(prev=>({id:prev.id+1,text,context}))
    setCopilotOpen(true)
  }
  const closeCopilot = () => {setCopilotOpen(false);priorFocus.current?.focus()}
  const navigate = (target:PageId) => {setHelpOpen(false);setPage(target === 'planner'||target === 'dependencies'?'studio':target);setSidebarOpen(false);setCopilotOpen(false)}
  useEffect(()=>{
    const onKey=(e:KeyboardEvent)=>{
      if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();setCopilotOpen(current=>{
        if(!current)priorFocus.current=document.activeElement as HTMLElement
        else priorFocus.current?.focus()
        return !current
      })}
      if(e.key==='F1'){e.preventDefault();setHelpTopic(({overview:'overview',studio:'studio',insights:'insights',agents:'agents',knowledge:'knowledge',evaluation:'evaluation',memory:'memory',settings:'settings',planner:'studio',dependencies:'map',copilot:'studio'} as Record<PageId,HelpTopic>)[page]);setCopilotOpen(false);setHelpOpen(open=>!open)}
      if(e.key==='Escape')setCopilotOpen(open=>{if(open){priorFocus.current?.focus();return false}return open})
    }
    window.addEventListener('keydown',onKey)
    return()=>window.removeEventListener('keydown',onKey)
  },[page])
  useEffect(()=>{
    if(!copilotOpen)return
    const old=document.body.style.overflow
    document.body.style.overflow='hidden'
    const frame=requestAnimationFrame(()=>copilotPanel.current?.querySelector<HTMLTextAreaElement>('textarea')?.focus())
    const trap=(event:KeyboardEvent)=>{
      if(event.key!=='Tab'||!copilotPanel.current)return
      const focusables=[...copilotPanel.current.querySelectorAll<HTMLElement>('button:not([disabled]),textarea:not([disabled]),select:not([disabled]),a[href],input:not([disabled]),summary,[tabindex]:not([tabindex="-1"])')].filter(element=>element.getClientRects().length>0)
      if(!focusables.length)return
      const first=focusables[0],last=focusables[focusables.length-1]
      if(event.shiftKey && document.activeElement===first){event.preventDefault();last.focus()}
      else if(!event.shiftKey && document.activeElement===last){event.preventDefault();first.focus()}
      else if(!copilotPanel.current.contains(document.activeElement)){event.preventDefault();first.focus()}
    }
    document.addEventListener('keydown',trap)
    return()=>{document.body.style.overflow=old;cancelAnimationFrame(frame);document.removeEventListener('keydown',trap)}
  },[copilotOpen])

  const screens: Record<Exclude<PageId,'planner'|'dependencies'|'copilot'>,ReactNode> = {
    overview: <Overview data={dashboard} verified={dashboardLoaded} onPlanner={()=>navigate('studio')} onCopilot={()=>openCopilot()}/>,
    studio: <Studio onAsk={openCopilot} onHelp={openHelp}/>,
    insights: <Insights onStudio={()=>navigate('studio')} onAsk={openCopilot} onHelp={openHelp}/>,
    agents: <Agents publicDemo={!!providers?.public_demo} provider={provider} onProvider={setProvider}/>,
    knowledge: <Knowledge onAsk={openCopilot}/>,
    evaluation: <Evaluation publicDemo={!!providers?.public_demo}/>,
    memory: <Memory profileId={memoryProfileId} sessionId={memorySessionId} onProfile={onProfile} onSession={onSession} onCopilot={()=>openCopilot()}/>,
    settings: <Settings provider={provider} onProvider={setProvider} status={providers} backendOnline={backendOnline}/>,
  }
  const visiblePage: Exclude<PageId,'planner'|'dependencies'|'copilot'> = page==='planner'||page==='dependencies'||page==='copilot'?'studio':page
  return <div className="app-shell v8-shell">
    <Sidebar active={visiblePage} onNavigate={navigate} open={sidebarOpen} onClose={()=>setSidebarOpen(false)}/>
    <div className="app-main">
      <Topbar page={visiblePage} backendOnline={backendOnline} onMenu={()=>setSidebarOpen(true)} onGoCopilot={()=>openCopilot()} onNavigate={navigate} onHelp={()=>openHelp()} theme={theme} onTheme={setTheme}/>
      <main className="content-container v8-main" id="main-content">{providers?.public_demo&&<div className="df-hosted-demo" role="note"><strong>Public demo</strong><span>Offline agents and temporary browser memory. Use fictional inputs only. Cloud LLMs and document uploads are disabled; Chroma uses TF-IDF vectors in this hosted edition.</span></div>}{screens[visiblePage]}</main>
      <footer className="app-footer v8-footer"><span>DegreeForge AI · Local academic workspace</span><span>Synthetic demonstration data · Not official university policy</span></footer>
    </div>
    <HelpPanel topic={helpTopic} open={helpOpen} onClose={()=>setHelpOpen(false)}/>
    <div className={`v8-copilot-layer ${copilotOpen?'is-active':''}`} aria-hidden={!copilotOpen}>
      <button type="button" aria-label="Close AI Copilot" className="v8-copilot-backdrop" onClick={closeCopilot} tabIndex={copilotOpen?0:-1}/>
      <section ref={copilotPanel} className="v8-copilot-panel" role="dialog" aria-modal={copilotOpen} aria-label="DegreeForge AI Copilot" style={{visibility:copilotOpen?'visible':'hidden'}}>
        <div className="v8-copilot-topline"><span><Sparkles size={17}/> One AI Copilot, everywhere</span><button aria-label="Close AI Copilot" type="button" onClick={closeCopilot}><X size={20}/></button></div>
        <Copilot publicDemo={!!providers?.public_demo} compact preset={copilotPreset} provider={provider} onProvider={setProvider} backendOnline={backendOnline} profileId={memoryProfileId} sessionId={memorySessionId} onSession={onSession} onMemory={()=>navigate('memory')}/>
      </section>
    </div>
  </div>
}
export default App
