import { ArrowRight, BookOpenText, CheckCircle2, CircleAlert, Database, FileSearch2, FileText, FolderOpen, Layers3, Loader2, RefreshCcw, Search, ShieldCheck, Sparkles, Trash2, UploadCloud, X } from 'lucide-react'
import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { askRag, deleteRagDocument, fetchRagDocument, fetchRagDocuments, fetchRagStatus, indexRag, searchRag, uploadRagDocument } from '../lib/api'
import type { RagAnswer, RagDocument, RagDocumentPreview, RagHit, RagSearchResponse, RagStatus } from '../types'
import { PageHeading, SectionHeading } from '../components/Shared'
import MarkdownText from '../components/MarkdownText'

type Props = { onAsk: (prompt:string)=>void }
const suggestions = [
  'What are the prerequisites for Algorithms?',
  'Why does failing Data Structures delay the final year project?',
  'What is the maximum credit-hour limit per semester?',
  'Which courses are offered only in odd semesters?',
]

export default function Knowledge({ onAsk }: Props) {
  const [status, setStatus] = useState<RagStatus | null>(null)
  const [docs, setDocs] = useState<RagDocument[]>([])
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('All')
  const [docFilter, setDocFilter] = useState('')
  const [mode, setMode] = useState<'search' | 'evidence'>('search')
  const [searchResult, setSearchResult] = useState<RagSearchResponse | null>(null)
  const [answer, setAnswer] = useState<RagAnswer | null>(null)
  const [active, setActive] = useState<RagDocumentPreview | null>(null)
  const [focusLines, setFocusLines] = useState<[number,number] | null>(null)
  const [busy, setBusy] = useState<'index' | 'query' | 'upload' | 'delete' | ''>('')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const uploadRef = useRef<HTMLInputElement | null>(null)

  const refresh = async () => {
    const results = await Promise.allSettled([fetchRagStatus(), fetchRagDocuments()])
    if (results[0].status === 'fulfilled') setStatus(results[0].value)
    else setError(results[0].reason instanceof Error ? results[0].reason.message : 'Could not check the knowledge service.')
    if (results[1].status === 'fulfilled') setDocs(results[1].value)
  }
  useEffect(() => { void refresh() }, [])
  const categories = useMemo(() => ['All', ...new Set(docs.map(d => d.tag))], [docs])
  const shown = useMemo(() => docs.filter(d =>
    (category==='All'||d.tag===category) &&
    `${d.title} ${d.description} ${d.tag}`.toLowerCase().includes(docFilter.toLowerCase())
  ),[docs,category,docFilter])
  const references: RagHit[] = mode==='search' ? searchResult?.results ?? [] : answer?.citations ?? []

  async function buildIndex() {
    if (busy) return
    setBusy('index');setError('');setMessage('')
    try {
      const result = await indexRag()
      setMessage(`${result.document_count} documents indexed · ${result.chunk_count} total chunks · ${result.new_or_updated_chunks} new or refreshed.`)
      await refresh()
    } catch(e) { setError(e instanceof Error ? e.message : 'Indexing failed.') }
    finally { setBusy('') }
  }
  async function runQuery(event?: FormEvent) {
    event?.preventDefault()
    if (!query.trim() || busy) return
    setBusy('query');setError('');setMessage('');setSearchResult(null);setAnswer(null)
    try {
      if (mode==='search') setSearchResult(await searchRag(query, 5, category))
      else setAnswer(await askRag(query, 'evidence'))
    } catch(e) { setError(e instanceof Error ? e.message : 'Knowledge request failed.') }
    finally { setBusy('') }
  }
  async function preview(docId:string, range?:[number, number]) {
    setError('');setFocusLines(range ?? null)
    try { setActive(await fetchRagDocument(docId)) }
    catch(e) { setError(e instanceof Error ? e.message : 'Source unavailable.') }
  }
  async function upload(file?:File) {
    if(!file || busy) return
    setBusy('upload');setError('');setMessage('')
    try {
      await uploadRagDocument(file)
      setMessage('File saved locally. Click Build / update index to include it in searches.')
      await refresh()
    } catch(e) { setError(e instanceof Error ? e.message : 'Upload failed.') }
    finally { setBusy('');if(uploadRef.current)uploadRef.current.value='' }
  }
  async function remove(docId:string) {
    if(busy) return
    if(!window.confirm('Delete this uploaded document and its indexed chunks?')) return
    setBusy('delete');setError('')
    try { await deleteRagDocument(docId);setActive(null);setMessage('Uploaded document deleted.');await refresh() }
    catch(e) { setError(e instanceof Error ? e.message : 'Delete failed.') }
    finally { setBusy('') }
  }

  return <div className="page-stack rag-page">
    <PageHeading kicker="KNOWLEDGE SOURCES / SEMANTIC RETRIEVAL" title={<>The Knowledge <span className="gradient-type">Vault.</span></>}
      subtitle="Browse indexed academic policies, verify retrieved evidence and inspect exact source citations. Ask AI from the global Copilot."
      action={<span className={`rag-index-state ${status?.indexed?'rag-index-ok':''}`}><span className="status-dot"/>{status?.indexed?'Vector index ready':'Index not ready'}</span>}/>
    <div className="rag-metrics">
      <div className="rag-metric"><div><FileText size={19}/><span>Source documents</span></div><strong>{status?.document_count ?? '—'}</strong><small>6 bundled synthetic policies</small></div>
      <div className="rag-metric"><div><Layers3 size={19}/><span>Embedded chunks</span></div><strong>{status?.chunk_count ?? '—'}</strong><small>{status?.indexed_documents ?? 0} documents indexed</small></div>
      <div className="rag-metric"><div><Database size={19}/><span>Vector database</span></div><strong>Chroma</strong><small>{status?.public_demo?'Temporary hosted vector index':'On-device, persistent storage'}</small></div>
      <div className="rag-metric"><div><Sparkles size={19}/><span>Embedding model</span></div><strong>{status?.public_demo?'TF-IDF':'MiniLM'}</strong><small>{status?.public_demo?'Hosted CPU · no model download':'Local CPU · no paid API'}</small></div>
    </div>
    <section className="rag-command surface-card">
      <div className="rag-command-copy"><div className="rag-kicker"><ShieldCheck size={14}/> SOURCE-FIRST ACADEMIC INTELLIGENCE</div><h2>{status?.indexed?'Evidence engine is ready.':'Build your knowledge index.'}</h2><p>{status?.detail ?? 'Checking local vector database…'} {status?.public_demo?' Hosted retrieval builds a lightweight TF-IDF index from bundled synthetic policies.':' First indexing may download the small ONNX embedding model; subsequent use is local.'}</p></div>
      <div className="rag-command-buttons"><button className="rag-secondary-button" onClick={()=>void refresh()} disabled={!!busy}><RefreshCcw size={15}/> Refresh</button><button className="rag-primary-button" onClick={()=>void buildIndex()} disabled={!!busy||status?.available===false}>{busy==='index'?<Loader2 className="rag-spin" size={16}/>:<Database size={16}/>} {busy==='index'?'Embedding documents…':status?.indexed?'Update knowledge index':'Build index now'}</button></div>
    </section>
    {error&&<div className="rag-alert rag-alert-error" role="alert"><CircleAlert size={17}/>{error}<button onClick={()=>setError('')} aria-label="Dismiss error"><X size={15}/></button></div>}
    {message&&<div className="rag-alert rag-alert-good"><CheckCircle2 size={17}/>{message}<button onClick={()=>setMessage('')} aria-label="Dismiss message"><X size={15}/></button></div>}
    <section className="rag-workspace surface-card">
      <div className="rag-workspace-head"><SectionHeading eyebrow="01 / SEMANTIC RETRIEVAL" title="Search and interrogate policy evidence"/><div className="rag-modes"><button className={mode==='search'?'rag-mode-active':''} onClick={()=>setMode('search')}><Search size={14}/> Search</button><button className={mode==='evidence'?'rag-mode-active':''} onClick={()=>setMode('evidence')}><BookOpenText size={14}/> Evidence</button><button type="button" className="v8-knowledge-ask" onClick={()=>onAsk(query.trim()||'Explain the synthetic academic rules for course prerequisites using cited policy passages.')}><Sparkles size={14}/> Ask AI <ArrowRight size={14}/></button></div></div>
      <form onSubmit={e=>void runQuery(e)} className="rag-query-form"><div className="rag-query-input"><Search size={18}/><input aria-label="Question to search knowledge base" placeholder="Ask about credits, prerequisites, retakes or schedules…" value={query} maxLength={2000} onChange={e=>setQuery(e.target.value)}/></div><button type="submit" className="rag-primary-button" disabled={!query.trim()||!!busy||!status?.indexed}>{busy==='query'?<Loader2 className="rag-spin" size={16}/>:<ArrowRight size={17}/>} {mode==='search'?'Retrieve':'Find evidence'}</button></form>
      <div className="rag-suggestion-row">{suggestions.map(s=><button key={s} onClick={()=>setQuery(s)}>{s}<ArrowRight size={12}/></button>)}</div>
      <div className="rag-mode-note">{mode==='search'?'Semantic similarity plus a lexical relevance check. Open a result to inspect the source passage and line numbers.':'Shows retrieved passages without an LLM call. To ask an AI question with citations, use the global Copilot.'}</div>
      {mode==='search'&&searchResult&&<div className="rag-results"><div className="rag-result-summary"><strong>{searchResult.result_count} relevant passages</strong><span>Local vector search · lower distance = closer match</span></div>{searchResult.result_count===0&&<div className="rag-empty"><FileSearch2 size={24}/> No sufficient policy evidence matched. Try using specific course codes or prerequisite terms.</div>}</div>}
      {mode!=='search'&&answer&&<div className="rag-answer"><div className="rag-answer-top"><span><Sparkles size={15}/>Retrieved source excerpts</span><span className={`rag-grounding ${answer.grounded?'good':''}`}>{answer.grounded?'Source evidence supplied':'Evidence insufficient'}</span></div><div className="rag-answer-text"><MarkdownText text={answer.answer}/></div><p>{answer.note}</p></div>}
      {references.length>0&&<div className="rag-references"><div className="rag-reference-title"><BookOpenText size={17}/> Inspect cited passages <span>{references.length} sources</span></div><div className="rag-hit-grid">{references.map(hit=><button key={hit.id} className="rag-hit" onClick={()=>void preview(hit.doc_id,[hit.start_line,hit.end_line])}><div><strong>{hit.citation}</strong><span>{hit.title}</span></div><small>{hit.section} · Lines {hit.start_line}–{hit.end_line}</small><div className="rag-hit-excerpt"><MarkdownText compact text={hit.excerpt.replace(/^.*\nSection: [^\n]+\n/s,'').slice(0,280)+'…'}/></div><span className="rag-hit-footer">Distance {hit.distance.toFixed(3)} <ArrowRight size={14}/></span></button>)}</div></div>}
    </section>
    <section className="rag-library surface-card">
      <div className="rag-library-head"><SectionHeading eyebrow="02 / KNOWLEDGE CORPUS" title="Document library"/><div className="rag-library-actions"><input ref={uploadRef} type="file" accept=".md,.txt,.pdf" className="sr-only" aria-label="Upload knowledge document" onChange={e=>void upload(e.target.files?.[0])}/><button className="rag-secondary-button" onClick={()=>uploadRef.current?.click()} disabled={!!busy||status?.public_demo} title={status?.public_demo?'Use the local application to upload a document':undefined}><UploadCloud size={15}/> Upload source</button></div></div>
      <div className="rag-toolbar"><div className="rag-filter-input"><Search size={16}/><input placeholder="Filter source library…" aria-label="Filter knowledge documents" value={docFilter} onChange={e=>setDocFilter(e.target.value)}/>{docFilter&&<button onClick={()=>setDocFilter('')} aria-label="Clear filter"><X size={14}/></button>}</div><div className="rag-chips">{categories.map(c=><button key={c} className={category===c?'rag-chip-active':''} onClick={()=>setCategory(c)}>{c}</button>)}</div></div>
      <div className="rag-document-grid">{shown.map((doc,i)=><div key={doc.id} className="rag-document-card"><div className="rag-document-top"><span className="rag-doc-icon"><FileText size={22}/></span><span className={`rag-document-state ${doc.indexed?'indexed':''}`}>{doc.indexed?<><CheckCircle2 size={11}/> Indexed</>: 'Not indexed'}</span></div><div className="rag-doc-number">SOURCE {String(i+1).padStart(2,'0')}</div><h3>{doc.title}</h3><p>{doc.description}</p><div className="rag-document-foot"><span>{doc.tag} · {doc.indexed_chunks} chunks</span><button onClick={()=>void preview(doc.id)}>Read source <ArrowRight size={13}/></button></div>{doc.source_type==='user_upload'&&<button aria-label={`Delete ${doc.title}`} title="Delete uploaded document" className="rag-delete" disabled={!!busy} onClick={()=>void remove(doc.id)}><Trash2 size={14}/></button>}</div>)}</div>
      {!shown.length&&<div className="rag-empty"><FolderOpen size={22}/> No sources match the filter.</div>}
      <div className="rag-library-disclaimer"><ShieldCheck size={17}/><span>All six bundled policies are fictional academic data. Uploaded content stays on this machine and is treated as untrusted source material. Neither replaces verified university regulations.</span></div>
    </section>
    {active&&<div className="rag-preview-backdrop" onClick={()=>setActive(null)}><aside className="rag-preview-panel" onClick={e=>e.stopPropagation()} role="dialog" aria-label={`Document ${active.title}`} aria-modal="true"><div className="rag-preview-top"><div><small>ORIGINAL SOURCE / {active.tag.toUpperCase()}</small><h2>{active.title}</h2><span>{active.source}</span></div><button onClick={()=>setActive(null)} aria-label="Close source"><X size={20}/></button></div><div className="rag-preview-text">{active.content.split('\n').map((line,index)=><div key={index} className={`rag-preview-line ${focusLines&&index+1>=focusLines[0]&&index+1<=focusLines[1]?'rag-line-highlight':''}`}><span>{index+1}</span><div><MarkdownText compact text={line||' '}/></div></div>)}</div><div className="rag-preview-bottom">Source line numbers correspond to the searchable text; for PDFs, they refer to extracted text.</div></aside></div>}
  </div>
}
