import { useEffect, useState } from 'react'
import { Activity, AlertCircle, BookOpenCheck, CheckCircle2, CircleDashed, Clock3, Cloud, Database, Download, FileJson, FileText, GitBranch, Loader2, Play, PlugZap, RefreshCcw, ShieldCheck, Sparkles, XCircle } from 'lucide-react'
import { fetchEvaluationComponents, runEvaluation } from '../lib/api'
import type { EvaluationOptions, EvaluationResult, EvaluationComponents, ProviderId } from '../types'
import { PageHeading } from '../components/Shared'

const planned = [
  {id:'curriculum',name:'Curriculum & course rules',detail:'Catalog integrity and prerequisite structure',icon:BookOpenCheck},
  {id:'planning',name:'Feasible semester planning',detail:'Independent plan validation, 48 remaining credits',icon:Activity},
  {id:'replanning',name:'Scenario replanning',detail:'12-credit restriction and CS201 offering disruption',icon:GitBranch},
  {id:'rag_corpus',name:'RAG knowledge corpus',detail:'Six real synthetic source files',icon:Database},
  {id:'memory',name:'Long-term + short-term memory',detail:'Fresh SQLite connection and separate sessions',icon:RefreshCcw},
  {id:'agents',name:'LangGraph Supervisor',detail:'Runs a real deterministic specialist workflow',icon:Sparkles},
  {id:'rag',name:'Semantic retrieval',detail:'Queries indexed Chroma with cited passages',icon:Database},
  {id:'mcp',name:'MCP tools/list and tools/call',detail:'Starts a subprocess and audits plan through protocol',icon:PlugZap},
  {id:'llm',name:'Live LLM inference',detail:'Makes an authenticated provider API request',icon:Cloud},
  {id:'agent_mcp',name:'Supervisor + MCP audit',detail:'Agent graph must invoke real stdio MCP tools',icon:PlugZap},
  {id:'agent_rag',name:'Supervisor + RAG citations',detail:'Agent retrieves source-backed Chroma evidence',icon:BookOpenCheck},
  {id:'agent_llm',name:'Supervisor + LLM routing',detail:'LLM selects and completes an actual specialist workflow',icon:Sparkles},
]

function createDownload(content: string, filename: string, type: string) {
  const url = URL.createObjectURL(new Blob([content], {type}))
  const a = document.createElement('a')
  a.href = url;a.download=filename;document.body.appendChild(a);a.click();a.remove()
  window.setTimeout(()=>URL.revokeObjectURL(url),1000)
}
function reportMarkdown(result: EvaluationResult): string {
  const lines=[
    '# DegreeForge AI — Runtime Verification Report','',
    `Generated (UTC): ${result.generated_at_utc}`,
    `Project phase: ${result.phase} | Synthetic academic dataset: Yes`,
    `Checks: ${result.summary.pass} pass / ${result.summary.fail} fail / ${result.summary.skipped} skipped`,
    `Fully verified: ${result.fully_verified?'Yes':'No — review failed/skipped checks'}`,'',
    '## Executed checks','',
    ...result.checks.flatMap(c=>[`### ${c.label} — ${c.status.toUpperCase()}`,`Evidence: ${c.evidence}`, c.next_action?`Next action: ${c.next_action}`:'','']),
    '## Scope and limitations','',
    result.note,
    'This report records runtime observations from the local application. It is not a third-party audit.',
    'Attach genuine terminal screenshots and tool traces for the final submission. Do not report skipped checks as passes.','',
  ]
  return lines.join('\n')
}

export default function Evaluation({publicDemo=false}:{publicDemo?:boolean}={}) {
  const [options,setOptions] = useState<EvaluationOptions>({verify_agents:true,verify_rag:true,verify_mcp:true,verify_llm:false,provider:'groq'})
  const [components,setComponents] = useState<EvaluationComponents|null>(null)
  const [result,setResult] = useState<EvaluationResult|null>(null)
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  useEffect(()=>{let active=true;fetchEvaluationComponents().then(x=>{if(active)setComponents(x)}).catch(()=>{});return()=>{active=false}},[])
  async function run(){
    setBusy(true);setError('');setResult(null)
    try {setResult(await runEvaluation(options))} catch(e) {setError(e instanceof Error?e.message:'Verification failed unexpectedly.')} finally {setBusy(false)}
  }
  const badge=(status:string)=>status==='pass'?<CheckCircle2 size={17}/>:status==='fail'?<XCircle size={17}/>:<CircleDashed size={17}/>
  return <div className="page-stack">
    <PageHeading kicker="SUBMISSION READINESS / LIVE EVIDENCE" title={<>Verify before you <span className="gradient-type">present.</span></>}
      subtitle="Execute real system checks, distinguish successful integrations from untested ones, and export honest evidence for your assignment." />
    <div className="df-synthetic-notice"><ShieldCheck size={18}/><span><strong>Evidence policy:</strong> A passing unit test does not prove that Groq, Chroma, MCP, or LangGraph ran successfully on this computer. Only explicitly executed integrations receive PASS status. Skipped checks remain unverified.</span></div>
    <div className="df-eval-layout">
      <section className="surface-card df-eval-config">
        <div className="df-small-label">CHECK CONFIGURATION</div><h2>Verification controls</h2>
        <p>Five local checks always run, without any cloud API keys or modification of your saved profiles.</p>
        <div className="df-eval-local"><CheckCircle2 size={18}/> Academic rules · Planning · Replanning · Policy files · Temporary SQLite</div>
        <div className="df-eval-divider"/>
        <div className="df-small-label">OPT-IN LIVE INTEGRATIONS</div>
        {([
          {field:'verify_agents',label:'LangGraph agent workflow',detail:'Real graph, no LLM credits'},
          {field:'verify_rag',label:'Chroma semantic retrieval',detail:'Requires an existing indexed knowledge base'},
          {field:'verify_mcp',label:'MCP subprocess tools',detail:'Real stdio connection and validation calls'},
          {field:'verify_llm',label:'Live LLM provider',detail:publicDemo?'Disabled in hosted demo':'Consumes provider API quota; optional'},
        ] as {field:keyof EvaluationOptions;label:string;detail:string}[]).map(item=><label className="df-eval-option" key={item.field}>
          <input type="checkbox" disabled={busy||(publicDemo&&item.field==='verify_llm')} checked={Boolean(options[item.field])&&!(publicDemo&&item.field==='verify_llm')} onChange={e=>setOptions(o=>({...o,[item.field]:e.target.checked}))}/>
          <span><strong>{item.label}</strong><small>{item.detail}</small></span>
        </label>)}
        <label className="df-eval-select">LLM provider (when enabled)
          <select disabled={busy||!options.verify_llm} value={options.provider} onChange={e=>setOptions(o=>({...o,provider:e.target.value as ProviderId}))}>
            <option value="groq">Groq</option><option value="openrouter">OpenRouter</option><option value="ollama">Ollama (local)</option>
          </select>
        </label>
        {options.verify_llm&&<div className="df-eval-warning"><AlertCircle size={16}/> Live provider calls may incur free-tier quota consumption; they are not simulated.</div>}
        <button className="button-primary df-eval-run" disabled={busy} onClick={()=>void run()}>{busy?<Loader2 className="df-spinning" size={18}/>:<Play size={18}/>} {busy?'Running verification…':'Run selected checks'}</button>
        {components&&<div className="df-eval-components"><span className="df-small-label">INSTALLED PACKAGES (NOT RUNTIME PROOF)</span>{Object.entries(components.installed).map(([key,ok])=><span key={key}><i className={ok?'installed':'missing'}/>{key}: {ok?'Installed':'Missing'}</span>)}</div>}
      </section>
      <section className="surface-card df-eval-results">
        <div className="df-eval-heading"><div><span className="df-small-label">RUNTIME REPORT</span><h2>Integration scorecard</h2></div>{result&&<span className="df-eval-date"><Clock3 size={13}/>{new Date(result.generated_at_utc).toLocaleString()}</span>}</div>
        {error&&<div role="alert" className="df-error"><AlertCircle size={16}/>{error}</div>}
        {!result&&<div className="df-eval-empty"><Activity size={32}/><strong>No verification run yet</strong><p>Run the checks to generate an evidence-backed scorecard. Every unexecuted item remains unverified.</p></div>}
        {result&&<>
          <div className="df-eval-summary"><div><strong>{result.summary.pass}</strong><span>Passed</span></div><div><strong>{result.summary.fail}</strong><span>Failed</span></div><div><strong>{result.summary.skipped}</strong><span>Not verified</span></div></div>
          <div className={`df-eval-verdict ${result.fully_verified?'ready':'not-ready'}`}><ShieldCheck size={17}/>{result.fully_verified?'All selected integrations verified — capture your terminal evidence.':'Incomplete verification — address failures and skipped integrations before presenting them as working.'}</div>
          <div className="df-eval-report-actions"><button onClick={()=>createDownload(reportMarkdown(result),'DegreeForge_Verification_Report.md','text/markdown')}><FileText size={15}/> Export Markdown</button><button onClick={()=>createDownload(JSON.stringify(result,null,2),'DegreeForge_Verification_Report.json','application/json')}><FileJson size={15}/> Export JSON</button></div>
        </>}
        <div className="df-eval-checklist">{planned.map(entry=>{
          const check=result?.checks.find(c=>c.id===entry.id)
          const status=check?.status??'not-run';const Icon=entry.icon
          return <div className="df-eval-check" key={entry.id}>
            <div className="df-eval-check-icon"><Icon size={17}/></div>
            <div className="df-eval-check-body"><strong>{entry.name}</strong><small>{check?.evidence??entry.detail}</small>{check?.next_action&&<em>{check.next_action}</em>}</div>
            <span className={`df-eval-status ${status}`}>{badge(status)}{status==='not-run'?'NOT RUN':status.toUpperCase()}</span>
          </div>
        })}</div>
      </section>
    </div>
    <div className="surface-card df-eval-demo">
      <div><span className="df-small-label">TEACHER DEMONSTRATION CHECKLIST</span><h2>Five evidence moments to capture</h2><p>The examiner should see functional results, not merely an attractive dashboard.</p></div>
      <div className="df-eval-demo-grid">{[
        ['01','AI decision','Execute an Auto Supervisor route with Groq and show actual LLM routing and tool trace.'],
        ['02','Source-grounded RAG','Ask why CS201 delays SE402; show retrieved documents and citations.'],
        ['03','Real MCP protocol','Run the MCP inspector, show tools/list and tools/call with returned data.'],
        ['04','Independent memory','Save 12-credit preference; open a new session; retrieve it and preserve history isolation.'],
        ['05','Replanning','Exclude CS201 from Semester 6; show both validated schedules and moved courses.'],
      ].map(([number,title,detail])=><div key={number}><span>{number}</span><strong>{title}</strong><p>{detail}</p></div>)}</div>
      <p className="df-graph-caption"><Download size={14}/> Export the verification report after running all tests, and include actual UI/terminal screenshots in your assignment.</p>
    </div>
  </div>
}
