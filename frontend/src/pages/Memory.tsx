import { useEffect, useState, type FormEvent } from 'react'
import { BrainCircuit, CheckCircle2, CircleAlert, Database, History, MessageSquareText, Plus, Save, ShieldAlert, Trash2, UserRound } from 'lucide-react'
import { createMemoryProfile, createMemorySession, deleteMemoryProfile, deleteMemorySession, fetchMemoryMessages, fetchMemoryProfile, fetchMemorySessions, fetchMemoryStats, updateMemoryProfile } from '../lib/api'
import { PageHeading } from '../components/Shared'
import type { MemoryProfile, MemorySession, MemoryStats, MemoryMessage } from '../types'
import MarkdownText from '../components/MarkdownText'

interface Props {
  profileId: string | null
  sessionId: string | null
  onProfile: (id: string | null) => void
  onSession: (id: string | null) => void
  onCopilot: () => void
}

export default function Memory({profileId,sessionId,onProfile,onSession,onCopilot}:Props) {
  const [profile,setProfile] = useState<MemoryProfile|null>(null)
  const [name,setName] = useState('Demo learner')
  const [limit,setLimit] = useState('12')
  const [goal,setGoal] = useState('Complete my remaining degree requirements while balancing work.')
  const [notes,setNotes] = useState('Prefer manageable workloads and clear prerequisite explanations.')
  const [sessions,setSessions] = useState<MemorySession[]>([])
  const [messages,setMessages] = useState<MemoryMessage[]>([])
  const [stats,setStats] = useState<MemoryStats|null>(null)
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  const [notice,setNotice] = useState('')

  async function refresh(id:string){
    const [p,s,st] = await Promise.all([fetchMemoryProfile(id),fetchMemorySessions(id),fetchMemoryStats(id)])
    setProfile(p);setName(p.display_name);setLimit(p.preferred_credit_limit?.toString()??'');setGoal(p.study_goal);setNotes(p.study_notes)
    setSessions(s);setStats(st)
  }
  useEffect(()=>{if (!profileId){setProfile(null);setSessions([]);setMessages([]);setStats(null);return}
    let active=true
    void Promise.all([fetchMemoryProfile(profileId),fetchMemorySessions(profileId),fetchMemoryStats(profileId)]).then(([p,s,st])=>{
      if(!active)return
      setProfile(p);setName(p.display_name);setLimit(p.preferred_credit_limit?.toString()??'');setGoal(p.study_goal);setNotes(p.study_notes);setSessions(s);setStats(st)
    }).catch(err=>{if(active)setError(err instanceof Error?err.message:'Profile failed to load')})
    return ()=>{active=false}
  },[profileId])
  useEffect(()=>{if(!profileId||!sessionId){setMessages([]);return}
    let active=true
    void fetchMemoryMessages(profileId,sessionId).then(x=>{if(active)setMessages(x)}).catch(err=>{if(active)setError(err instanceof Error?err.message:'Session failed to load')})
    return ()=>{active=false}
  },[profileId,sessionId])
  async function createProfile(e:FormEvent){e.preventDefault();setBusy(true);setError('');setNotice('');try{
    const p=await createMemoryProfile({display_name:name.trim(),preferred_credit_limit:limit?Number(limit):null,study_goal:goal.trim(),study_notes:notes.trim()})
    const s=await createMemorySession(p.id)
    onProfile(p.id);onSession(s.id);setNotice('Local profile and first session created.')
  }catch(err){setError(err instanceof Error?err.message:'Profile creation failed')}finally{setBusy(false)}}
  async function save(e:FormEvent){e.preventDefault();if(!profileId)return;setBusy(true);setError('');setNotice('');try{
    await updateMemoryProfile(profileId,{display_name:name.trim(),preferred_credit_limit:limit?Number(limit):null,study_goal:goal.trim(),study_notes:notes.trim()})
    await refresh(profileId);setNotice('Preferences saved to SQLite. They will be loaded in new sessions.')
  }catch(err){setError(err instanceof Error?err.message:'Save failed')}finally{setBusy(false)}}
  async function newSession(){if(!profileId)return;setBusy(true);setError('');try{const s=await createMemorySession(profileId);onSession(s.id);await refresh(profileId);setMessages([]);setNotice('New session created. Profile preferences will carry over; old messages remain in their original session.')}catch(err){setError(err instanceof Error?err.message:'Could not create session')}finally{setBusy(false)}}
  async function removeSession(s:MemorySession){if(!profileId||!window.confirm(`Delete conversation "${s.title}"? This cannot be undone.`))return
    setBusy(true);try{await deleteMemorySession(profileId,s.id);if(sessionId===s.id)onSession(null);setMessages([]);await refresh(profileId);setNotice('Conversation deleted.')}catch(err){setError(err instanceof Error?err.message:'Delete failed')}finally{setBusy(false)}}
  async function removeProfile(){if(!profileId||!window.confirm('Permanently delete this local profile, ALL saved preferences, and ALL sessions?'))return
    setBusy(true);try{await deleteMemoryProfile(profileId);onSession(null);onProfile(null);setNotice('Local profile and conversation records deleted.')}catch(err){setError(err instanceof Error?err.message:'Delete failed')}finally{setBusy(false)}}
  return <div className="page-stack memory-page">
    <PageHeading kicker="PHASE 06 / PERSISTENT MEMORY" title={<>Your academic <span className="gradient-type">memory.</span></>} subtitle="Separate short-term session history from long-term, explicitly saved study preferences. Both live in a local SQLite database." />
    <div className="memory-highlights">
      <div className="surface-card memory-highlight"><History size={22}/><strong>Short-term</strong><small>Prior messages from this exact conversation</small></div>
      <div className="surface-card memory-highlight"><Database size={22}/><strong>Long-term</strong><small>Preferences retained across new sessions and app restarts</small></div>
      <div className="surface-card memory-highlight"><ShieldAlert size={22}/><strong>Local demo</strong><small>No login or encryption; do not store sensitive information</small></div>
    </div>
    {error&&<div className="chat-error"><CircleAlert size={17}/>{error}</div>}
    {notice&&<div className="memory-notice"><CheckCircle2 size={17}/>{notice}</div>}
    <div className="memory-grid">
      <section className="surface-card memory-panel">
        <div className="memory-panel-title"><UserRound size={21}/><div><h2>{profile?'Saved student preferences':'Create a local memory profile'}</h2><p>{profile?'Your explicit preferences; not the synthetic academic transcript.':'Opt in to locally persisted data. No API key required.'}</p></div></div>
        <form className="memory-form" onSubmit={profile?save:createProfile}>
          <label>Display name <input value={name} onChange={e=>setName(e.target.value)} maxLength={80} required/></label>
          <label>Preferred maximum credits per semester <select value={limit} onChange={e=>setLimit(e.target.value)}><option value="">Not set</option>{[6,9,12,15,18].map(v=><option value={v} key={v}>{v} credits</option>)}</select></label>
          <label>Study goal <textarea value={goal} onChange={e=>setGoal(e.target.value)} maxLength={300} rows={3}/></label>
          <label>Study preferences / notes <textarea value={notes} onChange={e=>setNotes(e.target.value)} maxLength={700} rows={3}/></label>
          <button className="agent-workflow-run" disabled={busy}>{profile?<Save size={16}/>:<Plus size={16}/>} {busy?'Working…':profile?'Save long-term preferences':'Create profile & first session'}</button>
        </form>
        {profile&&<><div className="memory-meta"><span>Local ID: <code>{profile.id.slice(0,8)}…</code></span><span>Last updated: {profile.updated_at.replace('T',' ')}</span></div><button className="memory-danger" disabled={busy} onClick={()=>void removeProfile()}><Trash2 size={15}/> Delete profile and all sessions</button></>}
      </section>
      <section className="surface-card memory-panel">
        <div className="memory-panel-title"><MessageSquareText size={21}/><div><h2>Conversation sessions</h2><p>Start a fresh session to demonstrate that long-term preferences survive.</p></div></div>
        <div className="memory-counts"><span>{stats?.sessions??0} sessions</span><span>{stats?.messages??0} stored messages</span></div>
        <button className="memory-new-button" onClick={()=>void newSession()} disabled={!profileId||busy}><Plus size={17}/> New independent session</button>
        <div className="memory-session-list">{sessions.length? sessions.map(s=><div className={`memory-session ${sessionId===s.id?'memory-session-active':''}`} key={s.id}>
          <button onClick={()=>onSession(s.id)} className="memory-session-select"><strong>{s.title}</strong><small>{s.created_at.replace('T',' ')} · {s.id.slice(0,8)}</small></button>
          <button className="memory-session-delete" title="Delete session" onClick={()=>void removeSession(s)} disabled={busy}><Trash2 size={15}/></button>
        </div>):<p className="memory-empty">No sessions yet. Create a profile or use New independent session.</p>}</div>
        {sessionId&&<><div className="memory-history-title"><History size={16}/> Current session history ({messages.length} messages)</div><div className="memory-turn-list">{messages.length? messages.map(m=><div className="memory-turn" key={m.id}><strong>{m.role==='user'?'You':'DegreeForge AI'}</strong><MarkdownText text={m.content}/></div>):<p className="memory-empty">No exchanges yet. Chat in multi-agent mode to save this session's turns.</p>}</div></>}
        <button className="memory-copilot-button" onClick={onCopilot} disabled={!profileId||!sessionId}><BrainCircuit size={16}/> Open Copilot with selected session</button>
      </section>
    </div>
    <p className="memory-disclaimer">This local demonstration has no authentication or encryption. Keep the app on your own computer; do not expose its backend publicly. Profile preferences are not university rules, grades, or knowledge documents. Only completed <strong>Multi-agent workflow</strong> exchanges are saved automatically.</p>
  </div>
}
