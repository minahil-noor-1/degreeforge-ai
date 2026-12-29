import type { ChatTurn, Dashboard, KnowledgeDocument, ProviderId, ProvidersResponse } from '../types'

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(url, options)
  } catch {
    throw new Error('Backend unavailable. Start FastAPI on port 8000.')
  }
  if (!response.ok) {
    let message = `Request failed (${response.status}).`
    try {
      const body = await response.json() as { detail?: string }
      if (body.detail) message = body.detail
    } catch { /* non-JSON upstream error */ }
    throw new Error(message)
  }
  return response.json() as Promise<T>
}

export async function healthCheck(): Promise<boolean> {
  await request<{ status: string }>('/api/health')
  return true
}
export function fetchDashboard(): Promise<Dashboard> {
  return request<Dashboard>('/api/demo/dashboard')
}
export function fetchDocuments(): Promise<KnowledgeDocument[]> {
  return request<{ documents: KnowledgeDocument[] }>('/api/demo/documents').then(x => x.documents)
}
export function fetchProviders(): Promise<ProvidersResponse> {
  return request<ProvidersResponse>('/api/providers')
}
export async function askCopilot(message: string, history: ChatTurn[], provider: ProviderId): Promise<string> {
  const result = await request<{ reply: string }>('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, history, provider }),
  })
  return result.reply
}

// Phase 2 planning calls; all rules execute in Python, not in the browser.
export function fetchPlanningCatalog(): Promise<import('../types').AcademicCatalog> {
  return request<import('../types').AcademicCatalog>('/api/planning/catalog')
}
export function fetchPlanComparison(options: import('../types').PlanningOptions): Promise<import('../types').PlanComparison> {
  return request<import('../types').PlanComparison>('/api/planning/compare', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(options),
  })
}
export function fetchBaselinePlan(): Promise<import('../types').AcademicPlan> {
  return request<import('../types').AcademicPlan>('/api/planning/baseline')
}

// Phase 3: Chroma-backed policy RAG (independent of general chat and student memory).
export function fetchRagStatus(): Promise<import('../types').RagStatus> {
  return request<import('../types').RagStatus>('/api/rag/status')
}
export function fetchRagDocuments(): Promise<import('../types').RagDocument[]> {
  return request<{ documents: import('../types').RagDocument[] }>('/api/rag/documents').then(x => x.documents)
}
export function indexRag(force = false): Promise<{ chunk_count: number; document_count: number; new_or_updated_chunks: number }> {
  return request('/api/rag/index', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ force }) })
}
export function fetchRagDocument(docId: string): Promise<import('../types').RagDocumentPreview> {
  return request<import('../types').RagDocumentPreview>(`/api/rag/documents/${encodeURIComponent(docId)}`)
}
export function searchRag(question: string, top_k = 5, category?: string): Promise<import('../types').RagSearchResponse> {
  return request('/api/rag/search', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question, top_k, category: category && category !== 'All' ? category : null }) })
}
export function askRag(question: string, mode: 'evidence' | 'llm', provider?: ProviderId): Promise<import('../types').RagAnswer> {
  return request('/api/rag/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question, mode, provider, top_k: 4 }) })
}
export async function uploadRagDocument(file: File): Promise<{ name: string; doc_id: string; uploaded: boolean }> {
  const data = new FormData()
  data.append('file', file)
  return request('/api/rag/upload', { method: 'POST', body: data })
}
export function deleteRagDocument(docId: string): Promise<{ deleted: boolean }> {
  return request(`/api/rag/documents/${encodeURIComponent(docId)}`, { method: 'DELETE' })
}

// Phase 5: LangGraph and MCP audit with read-only subprocess tools.
export function fetchAgentStatus(): Promise<import('../types').AgentStatus> {
  return request('/api/agents/status')
}
export function runAgent(
  message: string, provider: ProviderId, task: import('../types').AgentIntent = 'auto',
  scenario: import('../types').PlanningOptions = { credit_limit: 18, start_term: 6, horizon: 8, unavailable_first_term: [] },
  history: ChatTurn[] = [], use_llm = true, retrieve_evidence = true, use_mcp = true,
  memory_profile_id: string | null = null, memory_session_id: string | null = null,
  scheduling_context: import('../types').FacultySchedulingContext | null = null,
): Promise<import('../types').AgentRun> {
  return request('/api/agents/run', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, provider, task, scenario, history: history.slice(-12), use_llm, retrieve_evidence, use_mcp, memory_profile_id, memory_session_id, scheduling_context }) })
}

export function fetchMcpStatus(): Promise<import('../types').McpStatus> {
  return request('/api/mcp/status')
}
export function probeMcp(): Promise<import('../types').McpProbe> {
  return request('/api/mcp/probe', { method: 'POST' })
}

// Phase 6: explicit local SQLite memory, separate from Chroma policy documents.
export function createMemoryProfile(data: import('../types').MemoryProfileInput): Promise<import('../types').MemoryProfile> {
  return request('/api/memory/profiles',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
}
export function fetchMemoryProfile(id:string): Promise<import('../types').MemoryProfile>{return request(`/api/memory/profiles/${encodeURIComponent(id)}`)}
export function updateMemoryProfile(id:string, data: import('../types').MemoryProfileInput): Promise<import('../types').MemoryProfile>{
  return request(`/api/memory/profiles/${encodeURIComponent(id)}`,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
}
export function deleteMemoryProfile(id:string):Promise<{deleted:boolean}>{return request(`/api/memory/profiles/${encodeURIComponent(id)}`,{method:'DELETE'})}
export function createMemorySession(id:string,title='New conversation'):Promise<import('../types').MemorySession>{
  return request(`/api/memory/profiles/${encodeURIComponent(id)}/sessions`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title})})
}
export function fetchMemorySessions(id:string):Promise<import('../types').MemorySession[]>{return request<{sessions:import('../types').MemorySession[]}>(`/api/memory/profiles/${encodeURIComponent(id)}/sessions`).then(x=>x.sessions)}
export function fetchMemoryMessages(id:string,sid:string):Promise<import('../types').MemoryMessage[]>{return request<{messages:import('../types').MemoryMessage[]}>(`/api/memory/profiles/${encodeURIComponent(id)}/sessions/${encodeURIComponent(sid)}/messages`).then(x=>x.messages)}
export function deleteMemorySession(id:string,sid:string):Promise<{deleted:boolean}>{return request(`/api/memory/profiles/${encodeURIComponent(id)}/sessions/${encodeURIComponent(sid)}`,{method:'DELETE'})}
export function fetchMemoryStats(id:string):Promise<import('../types').MemoryStats>{return request(`/api/memory/profiles/${encodeURIComponent(id)}/stats`)}

// Phase 7: instructor-facing verification and the synthetic prerequisite DAG.
export function fetchDependencyGraph(): Promise<import('../types').DependencyGraph> {
  return request('/api/planning/dependencies')
}
export function fetchEvaluationComponents(): Promise<import('../types').EvaluationComponents> {
  return request('/api/evaluation/components')
}
export function runEvaluation(options: import('../types').EvaluationOptions): Promise<import('../types').EvaluationResult> {
  return request('/api/evaluation/run', {method:'POST', headers:{'Content-Type':'application/json'},body:JSON.stringify(options)})
}

// Phase 9: server-validated manual editing and SQLite-backed immutable versions.
export function fetchGeneratedPlan(options: import('../types').PlanningOptions): Promise<import('../types').AcademicPlan> {
  return request('/api/planning/plan', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(options)})
}
export function validateEditableDraft(draft: import('../types').EditableDraft): Promise<import('../types').DraftSummary> {
  return request('/api/planning/editor/validate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(draft)})
}
export function compareEditableDrafts(baseline: import('../types').EditableDraft, candidate: import('../types').EditableDraft): Promise<import('../types').EditableComparison> {
  return request('/api/planning/editor/compare',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({baseline,candidate})})
}
export function fetchSavedPlanVersions(): Promise<import('../types').SavedPlanVersion[]> {
  return request<{versions:import('../types').SavedPlanVersion[]}>('/api/planning/versions').then(x=>x.versions)
}
export function saveEditableDraft(name: string, draft:import('../types').EditableDraft): Promise<import('../types').SavedPlanVersion> {
  return request('/api/planning/versions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...draft,name})})
}
export function deleteSavedPlanVersion(id:string):Promise<{deleted:boolean}>{return request(`/api/planning/versions/${encodeURIComponent(id)}`,{method:'DELETE'})}

// Phase 10: faculty scheduling runs deterministic Python rules, not speculative LLM scheduling.
export function fetchFacultyCatalog():Promise<import('../types').FacultyCatalog>{return request('/api/scheduling/catalog')}
export function fetchFacultyWorkspace():Promise<import('../types').FacultyWorkspace>{return request('/api/scheduling/workspace')}
export function validateFaculty(assignments:import('../types').FacultyAssignment[]):Promise<import('../types').FacultyValidation>{return request('/api/scheduling/validate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({assignments})})}
export function saveFacultyWorkspace(assignments:import('../types').FacultyAssignment[],expected_revision:number):Promise<import('../types').FacultyWorkspace>{return request('/api/scheduling/workspace',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({assignments,expected_revision})})}
export function autoFacultySchedule(assignments:import('../types').FacultyAssignment[],preserve_existing=true):Promise<import('../types').FacultyAutoResult>{return request('/api/scheduling/auto',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({assignments,preserve_existing})})}
export function suggestFacultyMeeting(assignments:import('../types').FacultyAssignment[],section_id:string,occurrence:number):Promise<{suggestions:import('../types').FacultyAssignment[]}>{return request('/api/scheduling/suggest',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({assignments,section_id,occurrence,limit:6})})}
export function fetchFacultyVersions():Promise<import('../types').FacultyVersion[]>{return request<{versions:import('../types').FacultyVersion[]}>('/api/scheduling/versions').then(r=>r.versions)}
export function saveFacultyVersion(name:string,assignments:import('../types').FacultyAssignment[]):Promise<import('../types').FacultyVersion>{return request('/api/scheduling/versions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,assignments})})}
export function deleteFacultyVersion(id:string):Promise<{deleted:boolean}>{return request(`/api/scheduling/versions/${encodeURIComponent(id)}`,{method:'DELETE'})}

// Faculty availability and teaching preferences use independent SQLite revision tracking.
export function fetchFacultyPreferences():Promise<import('../types').FacultyPreferencesResponse>{return request('/api/scheduling/preferences')}
export function saveFacultyPreferences(teacherId:string,preferences:import('../types').FacultyPreferences,revision:number):Promise<import('../types').FacultyPreferenceSaveResponse>{return request(`/api/scheduling/preferences/${encodeURIComponent(teacherId)}`,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({...preferences,expected_revision:revision})})}
export function resetFacultyPreferences(teacherId:string,revision:number):Promise<import('../types').FacultyPreferenceSaveResponse>{return request(`/api/scheduling/preferences/${encodeURIComponent(teacherId)}?expected_revision=${revision}`,{method:'DELETE'})}

// Phase 11 reporting endpoints. Source selectors make downloaded exports and charts consistent.
export interface ReportSelection {academic_version?:string;faculty_version?:string}
function reportQuery(selection:ReportSelection):string {
  const params = new URLSearchParams()
  if(selection.academic_version)params.set('academic_version',selection.academic_version)
  if(selection.faculty_version)params.set('faculty_version',selection.faculty_version)
  return params.toString()
}
export function fetchOperationsReport(selection:ReportSelection={}):Promise<import('../types').OperationsReport> {
  const query=reportQuery(selection)
  return request(`/api/reports/overview${query?'?'+query:''}`)
}
export async function downloadOperationsReport(format:'pdf'|'csv',selection:ReportSelection={},kind:'faculty'|'student'|'rooms'|'conflicts'='faculty'):Promise<void> {
  const params=new URLSearchParams(reportQuery(selection))
  if(format==='csv')params.set('kind',kind)
  const url=`/api/reports/export/${format}?${params.toString()}`
  let response:Response
  try{response=await fetch(url)}catch{throw new Error('Backend unavailable. Start FastAPI and try again.')}
  if(!response.ok){
    let detail=`Export failed (${response.status}).`
    try{const body=await response.json() as {detail?:string};if(body.detail)detail=body.detail}catch{/* non-JSON response */}
    throw new Error(detail)
  }
  const blob=await response.blob()
  const objectURL=URL.createObjectURL(blob)
  const a=document.createElement('a');a.href=objectURL
  a.download=format==='pdf'?'DegreeForge_Academic_Operations.pdf':`DegreeForge_${kind}_report.csv`
  document.body.appendChild(a);a.click();a.remove()
  window.setTimeout(()=>URL.revokeObjectURL(objectURL),1000)
}

// Phase 12 — print the submitted working draft by teacher, cohort, or room.
export async function printFacultyPdf(assignments:import('../types').FacultyAssignment[],scope:'teacher'|'cohort'|'room',resource_id:string):Promise<Blob>{
  const response=await fetch('/api/scheduling/print/pdf',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({assignments,scope,resource_id})})
  if(!response.ok){
    let detail=`Timetable PDF failed (${response.status}).`
    try {const payload=await response.json() as {detail?:string};if(payload.detail)detail=payload.detail}catch{ /* non-JSON response */ }
    throw new Error(detail)
  }
  return response.blob()
}
