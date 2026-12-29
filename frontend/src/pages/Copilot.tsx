import { Database, ArrowUp, Bot, Check, ChevronDown, CircleAlert, Cloud, Copy, CornerDownLeft, Cpu, MessageSquareText, RotateCcw, ShieldCheck, Sparkles, UserRound, X } from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { askCopilot, askRag, runAgent, createMemorySession, fetchMemoryMessages } from '../lib/api'
import type { AgentRun, ChatTurn, FacultySchedulingContext, ProviderId, RagHit } from '../types'
import MarkdownText from '../components/MarkdownText'
import { PageHeading, PreviewTag } from '../components/Shared'

interface Props { provider: ProviderId; onProvider: (id: ProviderId) => void; backendOnline: boolean;
  profileId: string|null; sessionId: string|null; onSession: (id:string|null)=>void; onMemory: ()=>void; compact?:boolean; publicDemo?:boolean; preset?:{id:number;text:string;context?:FacultySchedulingContext} }
const examples = [
  'How can I organize my study schedule?',
  'Explain prerequisites in simple terms.',
  'What prerequisites does Algorithms require?',
]
export default function Copilot({ provider, onProvider, backendOnline, profileId, sessionId, onSession, onMemory, compact=false, publicDemo=false, preset }: Props) {
  const [messages, setMessages] = useState<ChatTurn[]>([])
  const [mode, setMode] = useState<'agent' | 'knowledge' | 'general'>('agent')
  const [agentRuns, setAgentRuns] = useState<Record<number,AgentRun>>({})
  const [sources, setSources] = useState<Record<number,RagHit[]>>({})
  const [draft, setDraft] = useState('')
  const [facultyContext,setFacultyContext] = useState<FacultySchedulingContext|null>(null)
  const [loading, setLoading] = useState(false)
  const [switching, setSwitching] = useState(false)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState<number | null>(null)
  const scrollRef = useRef<HTMLDivElement | null>(null)
  useEffect(()=>{if(preset?.text){setDraft(preset.text);setFacultyContext(preset.context||null);if(preset.context)setMode('agent')}},[preset])
  useEffect(() => { scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' }) }, [messages,loading,error])
  useEffect(()=>{
    if(!profileId||!sessionId){setMessages([]);setSources({});setAgentRuns({});return}
    let active=true
    setSwitching(true)
    void fetchMemoryMessages(profileId,sessionId).then(rows=>{
      if(active){setMessages(rows.map(row=>({role:row.role, content:row.content})));setSources({});setAgentRuns({});setError('')}
    }).catch(err=>{if(active)setError(err instanceof Error?err.message:'Could not load saved conversation')})
      .finally(()=>{if(active)setSwitching(false)})
    return()=>{active=false}
  },[profileId,sessionId])
  async function newSession(){
    if(loading||switching)return
    setFacultyContext(null)
    if(profileId){setSwitching(true);try{const session=await createMemorySession(profileId);onSession(session.id)}catch(err){setError(err instanceof Error?err.message:'Could not create session')}finally{setSwitching(false)}}
    else{setMessages([]);setSources({});setAgentRuns({});setError('')}
  }

  const send = async (content?: string) => {
    const message = (content ?? draft).trim()
    if (!message || loading || switching) return
    const history = messages
    setMessages(prev => [...prev, { role: 'user', content: message }])
    setDraft('')
    setLoading(true)
    setError('')
    try {
      if (mode==='agent') {
        const outcome = await runAgent(message, provider, facultyContext?'scheduling':'auto', undefined, history, !publicDemo, !facultyContext, !facultyContext, profileId, sessionId, facultyContext)
        setAgentRuns(prev => ({ ...prev, [history.length+1]: outcome }))
        setSources(prev => ({ ...prev, [history.length+1]: outcome.citations }))
        setMessages(prev => [...prev, { role: 'assistant', content: outcome.answer }])
      } else if (mode==='knowledge') {
        const grounded = await askRag(message, publicDemo?'evidence':'llm', provider)
        setSources(prev => ({ ...prev, [history.length+1]: grounded.citations }))
        setMessages(prev => [...prev, { role: 'assistant', content: grounded.answer }])
      } else {
        const answer = await askCopilot(message, history, provider)
        setMessages(prev => [...prev, { role: 'assistant', content: answer }])
      }
    } catch (err) {
      setMessages(prev => prev.slice(0,-1))
      setDraft(message)
      setError(err instanceof Error ? err.message : 'Unable to complete your request.')
    } finally {
      setLoading(false)
    }
  }
  const submit = (e: FormEvent) => { e.preventDefault(); void send() }
  return <div className={`page-stack copilot-page ${compact?'v8-embedded-chat':''}`}>
    {!compact&&<PageHeading kicker="CONVERSATIONAL INTERFACE" title={<>Meet your <span className="gradient-type">AI Copilot.</span></>} subtitle="Use the real multi-agent Supervisor for planning and retrieval, or switch to general LLM chat and evidence-only RAG chat." action={<PreviewTag>LangGraph + MCP audit</PreviewTag>}/>}
    <div className="copilot-layout">
      {!compact&&<aside className="copilot-info surface-card"><div className="copilot-info-icon"><Bot size={25}/></div><h2>A tool-using academic AI team.</h2><p>Agent mode invokes a LangGraph Supervisor and deterministic planning tools, with optional Chroma citations. General mode is plain LLM chat. Planning routes use read-only MCP validation. Save study preferences and restore sessions through Memory Studio.</p>
        <div className="copilot-fact"><span><Cloud size={17}/></span><div><strong>Switchable providers</strong><small>Groq, OpenRouter, or Ollama</small></div></div>
        <div className="copilot-fact"><span><ShieldCheck size={17}/></span><div><strong>Server-side API keys</strong><small>Credentials stay in the backend</small></div></div>
        <div className="copilot-fact"><span><MessageSquareText size={17}/></span><div><strong>Conversation memory</strong><small>SQLite sessions when Memory Studio is enabled</small></div></div>
        <div className="copilot-info-foot"><CircleAlert size={17}/><span>Grounded answers cite synthetic policy documents, not real university regulations. Agent mode can invoke the validated Degree Planner; these are synthetic policies.</span></div>
      </aside>}
      <section className="chat-shell surface-card" aria-label="AI Copilot conversation">
        <div className="chat-header"><div className="chat-identity"><div className="chat-avatar"><Sparkles size={18}/></div><div><strong>DegreeForge Copilot</strong><span><i/> {backendOnline ? 'Connected to backend' : 'Backend disconnected'}</span></div></div><div className="chat-header-actions"><label className="provider-select"><span className="sr-only">Language model provider</span>{provider!=='ollama'?<Cloud size={15}/>:<Cpu size={15}/>}<select disabled={publicDemo} value={provider} onChange={e=>onProvider(e.target.value as ProviderId)}><option value="groq">Groq Cloud</option><option value="openrouter">OpenRouter Free</option><option value="ollama">Ollama Local</option></select><ChevronDown size={14}/></label><button className="icon-button" disabled={loading||switching} onClick={()=>void newSession()} aria-label="New independent session" title={profileId?'Create new saved session':'Clear ephemeral conversation'}><RotateCcw size={18}/></button></div></div>
        <div className="memory-copilot-strip"><button onClick={onMemory}><Database size={14}/> {profileId&&sessionId?'Saved conversation · manage memory':'Save conversations · set up memory'}</button><small>{profileId&&sessionId?`Session ${sessionId.slice(0,8)} · preferences persist`:'Unsaved until a profile and session are selected'}</small></div>
        <div className={`chat-messages ${messages.length===0?'chat-empty-state':''}`} ref={scrollRef}>
          {messages.length===0 ? <div className="chat-welcome"><div className="welcome-emblem"><Sparkles size={29}/></div><h2>Where shall we begin?</h2><p>Ask about course planning, prerequisites, or academic policies.</p><div className="prompt-grid">{examples.map(p=><button key={p} onClick={()=>void send(p)}><span>{p}</span><CornerDownLeft size={15}/></button>)}</div></div> : messages.map((m,idx)=><div className={`chat-message ${m.role}`} key={`${idx}-${m.role}`}><div className={`message-avatar ${m.role}`}>{m.role==='assistant'?<Sparkles size={17}/>:<UserRound size={17}/>}</div><div className="message-body"><span className="message-author">{m.role==='assistant'?'DegreeForge AI':'You'}</span><div className="message-bubble"><MarkdownText text={m.content}/></div>{m.role==='assistant' && agentRuns[idx] && <details className="agent-chat-trace"><summary>Agent trace · {agentRuns[idx].intent} · {agentRuns[idx].llm_calls} LLM call(s) · {agentRuns[idx].trace.length} steps · MCP: {agentRuns[idx].mcp_connected?"executed":"not invoked"}</summary><ul>{agentRuns[idx].trace.map((event,i)=><li key={i}><strong>{event.agent}</strong> — {event.action}: {event.detail} ({event.status})</li>)}</ul>{agentRuns[idx].warnings.map((w,i)=><p key={i}>{w}</p>)}</details>}{m.role==='assistant' && (sources[idx]?.length??0)>0 && <div className="rag-chat-sources"><strong>Retrieved citations</strong>{sources[idx].map(h=><span key={h.id}>{h.citation} {h.title} · {h.section} (lines {h.start_line}–{h.end_line})</span>)}</div>}{m.role==='assistant'&&<button className="copy-response" onClick={()=>{void navigator.clipboard?.writeText(m.content).then(()=>{setCopied(idx);setTimeout(()=>setCopied(null),1500)})}}>{copied===idx?<Check size={13}/>:<Copy size={13}/>} {copied===idx?'Copied':'Copy response'}</button>}</div></div>)}
          {loading&&<div className="chat-message assistant"><div className="message-avatar assistant"><Sparkles size={17}/></div><div className="message-body"><span className="message-author">DegreeForge AI</span><div className="typing"><span/><span/><span/></div></div></div>}
          {error&&<div className="chat-error"><CircleAlert size={17}/><span>{error}</span></div>}
        </div>
        <form className="chat-composer" onSubmit={submit}>
          {facultyContext&&<div className="p12-copilot-context" role="status"><ShieldCheck size={15}/><div><strong>Faculty timetable draft attached</strong><small>{facultyContext.assignments.length} scheduled meetings · Read-only audit · Suggestions are not automatically applied</small></div><button type="button" onClick={()=>setFacultyContext(null)} aria-label="Clear faculty timetable context" title="Detach timetable context"><X size={16}/></button></div>}
          <div className="rag-modes"><button type="button" className={mode==='agent'?'rag-mode-active':''} onClick={()=>setMode('agent')}>Agent</button><button type="button" className={mode==='knowledge'?'rag-mode-active':''} onClick={()=>setMode('knowledge')}>Grounded</button><button type="button" disabled={publicDemo} title={publicDemo?'General LLM chat is available in the local app':undefined} className={mode==='general'?'rag-mode-active':''} onClick={()=>setMode('general')}>General</button></div><div className="composer-box"><textarea aria-label="Message AI Copilot" placeholder={backendOnline?'Ask anything about studying or the project...':'Start the backend to enable live chat...'} value={draft} disabled={loading||switching} onChange={e=>setDraft(e.target.value)} rows={2} maxLength={4000} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();void send()}}}/><button className="send-button" type="submit" disabled={loading||switching||!draft.trim()||!backendOnline} aria-label="Send message"><ArrowUp size={19}/></button></div><div className="composer-meta"><span>{facultyContext&&mode==='agent'?'Faculty timetable context attached · read-only scheduling audit':'Shift + Enter for a new line'}</span><span>{publicDemo?'Offline tool execution':provider==='ollama'?'Local inference':'Online inference'} · {mode==='agent'?(profileId&&sessionId?'LangGraph + SQLite session persistence':'LangGraph tool execution (memory off)'):mode==='knowledge'?'RAG only · not stored':'General LLM chat · not stored'}</span></div></form>
      </section>
    </div>
  </div>
}
