import { Activity, ArrowRight, BookOpenCheck, BrainCircuit, CalendarCheck2, CheckCircle2, CircleAlert, Cpu, Database, CalendarClock, GitBranchPlus, Loader2, PlugZap, Radar, ShieldAlert, UserRound, Waypoints } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { fetchAgentStatus, fetchMcpStatus, probeMcp, runAgent } from '../lib/api'
import type { AgentIntent, AgentRun, AgentStatus, McpProbe, McpStatus, ProviderId } from '../types'
import { PageHeading } from '../components/Shared'
import MarkdownText from '../components/MarkdownText'

const agents = [
  { id: 'profile', label: 'Profile Analyst', role: 'Reads and summarizes the validated synthetic student catalog.', icon: UserRound, tools: ['Student profile', 'Credits accounting'] },
  { id: 'knowledge', label: 'Knowledge Researcher', role: 'Searches the persistent Chroma corpus for inspectable source passages.', icon: BookOpenCheck, tools: ['Chroma search', 'Source references'] },
  { id: 'planning', label: 'Degree Planner', role: 'Runs a deterministic bounded search and independent semester validation.', icon: CalendarCheck2, tools: ['make_plan', 'validate_semesters'] },
  { id: 'risk', label: 'Academic Risk Analyst', role: 'Analyzes the prerequisite dependency graph and incomplete allocations.', icon: ShieldAlert, tools: ['Dependency graph', 'Risk signals'] },
  { id: 'replanning', label: 'Scenario Replanner', role: 'Recalculates a scenario and compares it against the default baseline.', icon: GitBranchPlus, tools: ['compare_plans', 'Course shifts'] },
  { id: 'scheduling', label: 'Faculty Scheduling Analyst', role: 'Audits the saved synthetic timetable and proposes alternatives without writing changes.', icon: CalendarClock, tools: ['validate_faculty', 'faculty_candidates'] },
]
const prompts = [
  { label: 'Create degree plan', text: 'Generate a validated semester-by-semester graduation plan for the synthetic student.', intent: 'planning' as AgentIntent },
  { label: 'Replan for 12 credits', text: 'What if I can take only 12 credit hours? Compare the updated plan with the baseline.', intent: 'replanning' as AgentIntent },
  { label: 'Audit academic risk', text: 'Which failed courses and prerequisite chains create academic risks?', intent: 'risk' as AgentIntent },
  { label: 'Audit faculty timetable', text: 'Audit the current faculty timetable, teacher workloads and room conflicts. Do not apply changes.', intent: 'scheduling' as AgentIntent },
  { label: 'Explain CS302 policy', text: 'According to the academic policy documents, what prerequisites does Algorithms CS302 have?', intent: 'knowledge' as AgentIntent },
]

interface Props { publicDemo?:boolean; provider: ProviderId; onProvider: (value: ProviderId) => void }
export default function Agents({ publicDemo=false, provider, onProvider }: Props) {
  const [selected, setSelected] = useState('planning')
  const [status, setStatus] = useState<AgentStatus | null>(null)
  const [message, setMessage] = useState(prompts[0].text)
  const [task, setTask] = useState<AgentIntent>('auto')
  const [creditLimit, setCreditLimit] = useState(18)
  const [excludeCS201, setExcludeCS201] = useState(false)
  const [useLLM, setUseLLM] = useState(true)
  const [useRag, setUseRag] = useState(true)
  const [useMcp, setUseMcp] = useState(true)
  const [mcpStatus, setMcpStatus] = useState<McpStatus | null>(null)
  const [mcpProbe, setMcpProbe] = useState<McpProbe | null>(null)
  const [mcpError, setMcpError] = useState('')
  const [mcpLoading, setMcpLoading] = useState(false)
  const [result, setResult] = useState<AgentRun | null>(null)
  const [error, setError] = useState('')
  const [running, setRunning] = useState(false)
  useEffect(() => {
    void fetchAgentStatus().then(setStatus).catch(()=>setStatus(null))
    void fetchMcpStatus().then(setMcpStatus).catch(()=>setMcpStatus(null))
  }, [])
  async function inspectMcp() {
    if (mcpLoading) return
    setMcpLoading(true); setMcpError(''); setMcpProbe(null)
    try { setMcpProbe(await probeMcp()) }
    catch (err) { setMcpError(err instanceof Error ? err.message : 'MCP probe failed') }
    finally { setMcpLoading(false) }
  }
  const current = agents.find(a=>a.id===selected)!
  const Icon = current.icon
  async function submit(e: FormEvent) {
    e.preventDefault()
    if (running || !message.trim()) return
    setRunning(true);setResult(null);setError('')
    try {
      const outcome = await runAgent(message, provider, task,
        { credit_limit: creditLimit, start_term: 6, horizon: 8,
          unavailable_first_term: excludeCS201 ? ['CS201'] : [] }, [], useLLM&&!publicDemo, useRag, useMcp)
      setResult(outcome)
    } catch(e) { setError(e instanceof Error ? e.message : 'Could not run the graph.') }
    finally { setRunning(false) }
  }
  return <div className="page-stack">
    <PageHeading kicker="MULTI-AGENT INTELLIGENCE"
      title={<>Intelligence is a <span className="gradient-type">team effort.</span></>}
      subtitle="Run a real LangGraph Supervisor workflow. Every specialist node calls actual application logic, and each completed step appears below." />
    <div className="agent-layout">
      <div className="surface-card network-card">
        <div className="section-heading"><div><small>GRAPH ORCHESTRATION</small><h2>Agent constellation</h2></div><span className="network-legend"><span/> Executable routes</span></div>
        <div className="network-visual">
          <div className="network-supervisor"><div className="network-supervisor-icon"><BrainCircuit size={27}/></div><div><span>PRIMARY LLM AGENT</span><strong>Supervisor</strong><small>Intent selection · Routing · Synthesis</small></div><span className="status-planned">Operational</span></div>
          <div className="network-trunk"/><div className="network-bridge"/>
          <div className="network-branches">{agents.map(agent=>{const AIcon=agent.icon;return <button key={agent.id} className={`network-node ${selected===agent.id?'network-node-selected':''}`} onClick={()=>setSelected(agent.id)}><span className="node-stem"/><span className="node-icon"><AIcon size={20}/></span><strong>{agent.label.split(' ')[0]}</strong><small>Workflow</small></button>})}</div>
        </div>
        <div className="network-tools"><div><Database size={17}/><strong>SQLite</strong><span>Local preferences + session turns</span></div><div><BookOpenCheck size={17}/><strong>Chroma</strong><span>Source retrieval</span></div><div><PlugZap size={17}/><strong>MCP</strong><span>Real stdio protocol</span></div></div>
      </div>
      <div className="surface-card agent-inspector">
        <div className="inspector-heading"><span className="inspector-dot"/> AGENT INSPECTOR <span className="tag-subtle">LIVE GRAPH</span></div>
        <div className="inspector-icon"><Icon size={28}/></div><h3>{current.label}</h3><p>{current.role}</p>
        <div className="inspector-rule"/><span className="inspector-label">IMPLEMENTED TOOLS</span>
        {current.tools.map(tool=><div className="inspector-tool" key={tool}><CheckCircle2 size={16}/>{tool}</div>)}
        <div className="inspector-rule"/><span className="inspector-label">EXECUTION MODEL</span>
        <div className="inspector-stage"><Radar size={16}/> LangGraph specialist node</div>
        <div className="inspector-caveat">Specialists invoke Python tools; they are not five independent LLM instances. The Supervisor uses a configured LLM for routing and synthesis when available. Faculty scheduling audits are read-only; no fabricated execution events.</div>
      </div>
    </div>
    <section className="surface-card agent-control-card">
      <form className="agent-controls" onSubmit={e=>void submit(e)}>
        <div className="section-heading"><div><small>LIVE WORKFLOW CONSOLE</small><h2>Run Supervisor Agent</h2></div></div>
        <div className="agent-examples">{prompts.map(p=><button key={p.label} type="button" onClick={()=>{setMessage(p.text);setTask(p.intent);setCreditLimit(p.intent==='replanning'?12:18)}}>{p.label}</button>)}</div>
        <textarea aria-label="Question for the supervisor" maxLength={1600} value={message} onChange={e=>setMessage(e.target.value)}/>
        <div className="agent-control-row"><label>Route <select aria-label="Agent task" value={task} onChange={e=>setTask(e.target.value as AgentIntent)}><option value="auto">Auto (Supervisor)</option>{agents.map(a=><option value={a.id} key={a.id}>{a.label}</option>)}<option value="general">General</option></select></label>
          <label>Provider <select aria-label="Agent provider" value={provider} onChange={e=>onProvider(e.target.value as ProviderId)}><option value="groq">Groq</option><option value="openrouter">OpenRouter</option><option value="ollama">Ollama</option></select></label>
          <label>Credit limit <select aria-label="Credit limit" value={creditLimit} onChange={e=>setCreditLimit(Number(e.target.value))}><option value={18}>18 CH</option><option value={15}>15 CH</option><option value={12}>12 CH</option><option value={9}>9 CH</option><option value={6}>6 CH</option></select></label></div>
        <label className="agent-flag"><input type="checkbox" checked={excludeCS201} onChange={e=>setExcludeCS201(e.target.checked)}/> Exclude CS201 from first-term offerings</label>
        <label className="agent-flag"><input type="checkbox" checked={useLLM&&!publicDemo} disabled={publicDemo} onChange={e=>setUseLLM(e.target.checked)}/> {publicDemo?'Offline supervisor routing (hosted demo)':'Allow LLM routing and final synthesis (uses API quota)'}</label>
        <label className="agent-flag"><input type="checkbox" checked={useRag} onChange={e=>setUseRag(e.target.checked)}/> Retrieve policy passages when relevant</label>
        <label className="agent-flag"><input type="checkbox" checked={useMcp} onChange={e=>setUseMcp(e.target.checked)}/> Require real MCP stdio plan validation (planning, replanning and risk routes)</label>
        <button className="agent-workflow-run" type="submit" disabled={running || !message.trim() || status?.installed===false}>{running?<Loader2 className="rag-spin" size={16}/>:<ArrowRight size={16}/>} {running?'Executing LangGraph…':'Execute workflow'}</button>
        <div className="agent-outcome-note">One request may use two LLM calls (routing + synthesis). With no cloud API key, it returns explicitly labeled deterministic results. Synthetic records only. MCP requires an installed SDK and starts a temporary server process on demand.</div>
      </form>
      <div className="agent-outcome"><div className="section-heading"><div><small>VERIFIED OUTPUT</small><h2>Execution result</h2></div></div>
        <div className="agent-operational-status"><span>MCP SDK: {mcpStatus?.sdk_installed ? "Installed" : mcpStatus===null ? "Checking" : "Missing"}</span><span>LangGraph: {status?.installed?'Installed':status===null?'Checking':'Not installed'}</span>{result&&<><span>Route: {result.intent} ({result.route_mode})</span><span>LLM calls: {result.llm_calls}</span></>}</div>
        {error&&<div className="agent-warning"><CircleAlert size={15}/> {error}</div>}
        <div className="agent-outcome-box">{result?<MarkdownText text={result.answer}/>:<p style={{color:'#9aacc8',fontSize:12}}>Select a sample or write your own request, then execute the graph to inspect real tool outputs and the generated response.</p>}</div>
        {result&&<><div className="agent-outcome-note">{result.routing}. {result.evidence_note} · Synthetic data. Persistent memory is used only when a profile and session are selected in Copilot.</div>
          {result.warnings.map((w,i)=><div className="agent-warning" key={i}>{w}</div>)}
          <div className="agent-operational-status"><span>MCP: {result.mcp_connected?'Connected · 2 real tool calls':'Not invoked'}</span>{result.mcp_result&&<span>Protocol: {result.mcp_result.protocol_version}</span>}</div>
          {result.mcp_result&&<div className="mcp-call-list">{result.mcp_result.calls.map((call,i)=><div className="mcp-call" key={`${call.tool}-${i}`}><strong><PlugZap size={16}/> tools/call · {call.tool}</strong><pre>{JSON.stringify({arguments:call.arguments,result:call.result},null,2)}</pre></div>)}</div>}
          {result.comparison&&<div className="agent-operational-status"><span>Shifted courses: {result.comparison.comparison.changed_courses.length}</span><span>Last-term difference: {result.comparison.comparison.last_term_difference??'n/a'}</span></div>}
          {result.plan&&<div className="agent-plan-validation"><CheckCircle2 size={15}/> Independently validated: {result.plan.validation.valid?'PASS':'FAIL'} · {result.plan.metrics.scheduled_credits} scheduled credits · Final semester {result.plan.metrics.last_term??'unknown'}</div>}
          {result.plan&&<div className="agent-plan-mini">{result.plan.semesters.filter(t=>t.courses.length>0).map(term=><div key={term.term} className="agent-plan-term"><strong>Semester {term.term}<span>{term.credits} CH</span></strong><small>{term.courses.map(c=>c.code).join(' · ')}</small></div>)}</div>}
          {result.comparison && result.comparison.comparison.changed_courses.length>0 &&<details className="agent-chat-trace"><summary>Inspect shifted courses ({result.comparison.comparison.changed_courses.length})</summary><ul>{result.comparison.comparison.changed_courses.map(c=><li key={c.code}>{c.code}: Semester {c.baseline_term??'not scheduled'} → {c.scenario_term??'not scheduled'}</li>)}</ul></details>}
          {result.citations.length>0&&<div className="rag-chat-sources"><strong>Retrieved evidence</strong>{result.citations.map(h=><span key={h.id}>{h.citation} {h.title} · Lines {h.start_line}–{h.end_line}</span>)}</div>}
        </>}
      </div>
    </section>
    <section className="surface-card mcp-explorer">
      <div className="section-heading"><div><small>REAL MODEL CONTEXT PROTOCOL</small><h2>MCP connection inspector</h2></div><span className="network-legend"><span/> On-demand stdio</span></div>
      <p>Connect to a separate Python server process, discover its exposed tools, and invoke a prerequisite check through the MCP protocol. No LLM key is needed.</p>
      <div className="agent-operational-status"><span>SDK: {mcpStatus?.sdk_installed?'Installed':mcpStatus===null?'Checking':'Not installed'}</span><span>Transport: stdio / subprocess</span><span>Tools declared: {mcpStatus?.tools_declared.length??5}</span></div>
      <button className="agent-workflow-run" type="button" onClick={()=>void inspectMcp()} disabled={mcpLoading}>{mcpLoading?<Loader2 className="rag-spin" size={16}/>:<PlugZap size={16}/>} {mcpLoading?'Connecting to MCP…':'Probe MCP server and call tool'}</button>
      {mcpError&&<div className="agent-warning"><CircleAlert size={15}/> {mcpError}</div>}
      {mcpProbe&&<><div className="agent-plan-validation"><CheckCircle2 size={16}/> Live MCP {mcpProbe.protocol_version} · {mcpProbe.server} · {mcpProbe.tools.length} discovered tools</div>
        <div className="mcp-tool-list">{mcpProbe.tools.map(t=><span key={t}>{t}</span>)}</div>
        <div className="mcp-call"><strong><PlugZap size={16}/> tools/call · {mcpProbe.probe_tool}</strong><pre>{JSON.stringify(mcpProbe.probe_result,null,2)}</pre></div></>}
    </section>
    {result&&<section className="surface-card agent-trace"><div className="section-heading"><div><small>ACTUAL EXECUTION LOG</small><h2>Agent decision & tool trace</h2></div><span className="network-legend"><span/> {result.trace.length} events</span></div>
      <div className="agent-trace-list">{result.trace.map((t,i)=><div className="agent-trace-item" key={i}><span className="agent-trace-index">{String(i+1).padStart(2,'0')}</span><div><strong>{t.agent} · {t.action}</strong><small>{t.detail}</small></div><span className={`trace-result ${t.status}`}>{t.status}</span></div>)}</div></section>}
    <div className="section-heading extra-space"><div><small>PROJECT MILESTONES</small><h2>Verified foundation, expandable workflows</h2></div></div>
    <div className="phase-grid">{[
      {num:'01',text:'App foundation',detail:'React, FastAPI, LLM chat',icon:Cpu,done:true},
      {num:'02',text:'Planning engine',detail:'Validated synthetic rules',icon:Waypoints,done:true},
      {num:'03',text:'Knowledge RAG',detail:'Local policy Chroma index',icon:Database,done:true},
      {num:'04',text:'Agent orchestration',detail:'Supervisor + 5 specialists',icon:Radar,done:true},
      {num:'05',text:'MCP tool execution',detail:'Real stdio client / server',icon:PlugZap,done:true},
      {num:'06',text:'Persistent memory',detail:'SQLite cross-session state',icon:Activity,done:true},
    ].map(item=>{const PIcon=item.icon;return <div className="phase-card" key={item.num}><span className="phase-number">{item.num}</span><PIcon size={20}/><strong>{item.text}</strong><small>{item.detail}</small><span className={`phase-state ${item.done?'phase-foundation':''}`}>{item.done?'Implemented':'Planned'}</span></div>})}</div>
    <div className="warning-line"><Activity size={15}/><span>The Supervisor really selects and invokes tool-backed specialist nodes. Data remains synthetic; Planning workflows can call real MCP tools. Session and long-term memory operate through explicit local profiles in Memory Studio.</span></div>
  </div>
}
