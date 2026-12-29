export type PageId = 'overview' | 'studio' | 'insights' | 'planner' | 'dependencies' | 'agents' | 'knowledge' | 'copilot' | 'memory' | 'evaluation' | 'settings'
export type ProviderId = 'groq' | 'openrouter' | 'ollama'

export interface Course {
  name: string
  code: string
  credits: number
  tone: 'amber' | 'blue' | 'violet'
}

export interface Semester {
  semester: string
  credits: number
  courses: Course[]
}

export interface Dashboard {
  demo: boolean
  student: {
    name: string
    initials: string
    program: string
    semester: number
    credits_earned: number
    credits_required: number
    cgpa: number
    courses_remaining: number
  }
  momentum: { term: string; gpa: number }[]
  roadmap: Semester[]
}

export interface KnowledgeDocument {
  id: string
  title: string
  tag: string
  pages: number
  description: string
}

export interface ProviderStatus {
  id: ProviderId
  name: string
  model: string
  configured: boolean | null
  status: string
}

export interface ProvidersResponse {
  public_demo?: boolean
  default_provider: ProviderId
  providers: ProviderStatus[]
}

export interface ChatTurn {
  role: 'user' | 'assistant'
  content: string
}

// Phase 2: deterministic, validated synthetic academic-planning API.
export interface AcademicMeeting { day: string; start: string; end: string }
export interface AcademicCourse {
  code: string
  name: string
  credits: number
  prerequisites: string[]
  offering: 'every' | 'odd' | 'even'
  meetings: AcademicMeeting[]
  category: string
  status: 'completed' | 'remaining' | 'retake'
  unlocks: string[]
}
export interface AcademicCatalog {
  synthetic: boolean
  institution: string
  program: string
  notice: string
  policy: { credits_required: number; max_credits_per_term: number; min_credit_limit: number; initial_term: number; maximum_planning_terms: number }
  student: { id: string; name: string; semester: number; cgpa: number; credits_earned: number; credits_required: number; credits_remaining: number; completed_courses: string[]; failed_courses: string[] }
  courses: AcademicCourse[]
}
export interface PlanningOptions {
  credit_limit: number
  start_term: number
  horizon: number
  unavailable_first_term: string[]
}
export interface AcademicTerm {
  term: number
  semester: string
  credits: number
  courses: AcademicCourse[]
  idle: boolean
}
export interface PlanValidation {
  valid: boolean
  violations: string[]
  complete: boolean
  unscheduled: string[]
  scheduled_courses: number
  scheduled_credits: number
}
export interface AcademicPlan {
  synthetic: boolean
  status: 'complete' | 'partial' | 'blocked'
  search_method: string
  scenario: PlanningOptions
  semesters: AcademicTerm[]
  metrics: {
    terms_used: number
    last_term: number | null
    scheduled_courses: number
    scheduled_credits: number
    unscheduled_courses: number
    unscheduled_credits: number
    degree_credits_after_plan: number
  }
  validation: PlanValidation
  unscheduled: { code: string; name: string; credits: number; reason: string }[]
  warnings: string[]
}
export interface CourseEligibility {
  code: string
  name: string
  credits: number
  status: 'remaining' | 'retake'
  offered: boolean
  eligible: boolean
  unmet_prerequisites: string[]
  reasons: string[]
  unlocks: string[]
}
export interface PlanComparison {
  synthetic: boolean
  baseline: AcademicPlan
  scenario: AcademicPlan
  comparison: {
    term_count_difference: number
    last_term_difference: number | null
    changed_courses: { code: string; name: string; baseline_term: number | null; scenario_term: number | null; shift: number | null }[]
    reduced_scheduled_credits: number
    both_complete: boolean
  }
  eligibility: CourseEligibility[]
}

// Phase 3 RAG — real indexed sources, never the Phase 1 catalog placeholders.
export interface RagStatus {
  public_demo?: boolean
  available: boolean
  indexed: boolean
  model: string
  document_count: number
  indexed_documents: number
  chunk_count: number
  storage: string
  detail: string
}
export interface RagDocument {
  id: string
  title: string
  tag: string
  description: string
  source: string
  source_type: 'synthetic_policy' | 'user_upload'
  indexed_chunks: number
  indexed: boolean
  sha256: string
  characters: number
}
export interface RagDocumentPreview {
  id: string
  title: string
  tag: string
  source: string
  content: string
  synthetic: boolean
}
export interface RagHit {
  id: string
  citation: string
  doc_id: string
  title: string
  section: string
  source: string
  source_type: string
  start_line: number
  end_line: number
  distance: number
  excerpt: string
}
export interface RagSearchResponse {
  question: string
  results: RagHit[]
  result_count: number
  search_method: string
  note: string
}
export interface RagAnswer {
  answer: string
  grounded: boolean
  mode: 'evidence' | 'llm'
  provider: ProviderId | null
  model: string | null
  citations: RagHit[]
  synthetic: boolean
  note: string
}

// Phase 4 — LangGraph supervisor and inspectable tool executions.
export type AgentIntent = 'auto' | 'profile' | 'planning' | 'replanning' | 'risk' | 'knowledge' | 'memory' | 'scheduling' | 'general'
export interface AgentTrace { agent: string; action: string; detail: string; status: string }
export interface AgentRun {
  answer: string
  intent: Exclude<AgentIntent, 'auto'>
  route_mode: 'llm' | 'explicit' | 'rule-fallback'
  routing: string
  trace: AgentTrace[]
  warnings: string[]
  plan: AcademicPlan | null
  comparison: PlanComparison | null
  risks: { risks: { level: string; title: string; detail: string }[]; count: number } | null
  profile: Record<string, unknown> | null
  scheduling?: FacultySchedulingAudit | null
  citations: RagHit[]
  evidence_note: string
  grounded: boolean
  llm_calls: number
  provider: ProviderId | null
  model: string | null
  synthetic: boolean
  persistent_memory: boolean
  memory_profile_id?: string | null
  memory_session_id?: string | null
  mcp_connected: boolean
  mcp_result: McpRunAudit | null
}
export interface AgentStatus {
  framework: string
  installed: boolean
  primary: string
  specialists: string[]
  tool_paths: string[]
  short_term_history: string
  persistent_memory: boolean
  memory_profile_id?: string | null
  memory_session_id?: string | null
  mcp_connected: boolean
  mcp_installed: boolean
  mcp_transport: string
}

// Phase 5: actual stdio protocol inspection
export interface McpStatus {
  sdk_installed: boolean
  connected: boolean
  transport: string
  tools_declared: string[]
  note: string
}
export interface McpProbe {
  connected: boolean
  transport: string
  server: string
  protocol_version: string
  tools: string[]
  probe_tool: string
  probe_result: { course: string; eligible: boolean; missing_prerequisites: string[] }
}
export interface McpCallTrace {
  tool: string
  arguments: Record<string, unknown>
  result: Record<string, unknown>
}
export interface McpRunAudit {
  connected: boolean
  transport: string
  server: string
  protocol_version: string
  tools: string[]
  calls: McpCallTrace[]
}

// Phase 6 — local SQLite memory, explicitly enabled per profile/session.
export interface MemoryProfileInput { display_name:string; preferred_credit_limit:number|null; study_goal:string; study_notes:string }
export interface MemoryProfile extends MemoryProfileInput { id:string; created_at:string; updated_at:string }
export interface MemorySession { id:string; profile_id:string; title:string; created_at:string; updated_at:string }
export interface MemoryMessage { id:number; role:'user'|'assistant'; content:string; created_at:string }
export interface MemoryStats { sessions:number; messages:number; storage:string; data_type:string }

// Phase 7: read-only prerequisite graph and runtime verification report.
export interface DependencyNode {
  code: string; name: string; credits: number; category: string
  offering: 'every' | 'odd' | 'even'; status: 'completed' | 'remaining' | 'retake'
  prerequisites: string[]; unlocks: string[]; depth: number
  downstream_count: number; downstream_pending_count: number
}
export interface DependencyGraph {
  synthetic: boolean; directed: boolean; nodes: DependencyNode[]
  edges: {source: string; target: string}[]
  metrics: {total_courses: number; total_dependencies: number; completed_courses: number
    remaining_courses: number; retakes: number; max_prerequisite_depth: number}
  notice: string
}
export interface EvaluationOptions {
  verify_agents: boolean; verify_rag: boolean; verify_mcp: boolean
  verify_llm: boolean; provider: ProviderId
}
export interface EvaluationCheck {
  id: string; label: string; status: 'pass' | 'fail' | 'skipped'
  evidence: string; next_action: string
}
export interface EvaluationResult {
  project: string; phase: number; synthetic: boolean; generated_at_utc: string
  options: EvaluationOptions; checks: EvaluationCheck[]
  summary: {pass:number;fail:number;skipped:number;total:number}
  fully_verified: boolean; note: string
}
export interface EvaluationComponents {
  synthetic: boolean; catalog_courses: number; policy_documents: number
  installed: Record<string,boolean>; notes: string
}

// Phase 9: editable semester allocations and immutable local plan snapshots.
export interface EditableSemester {term: number; courses: string[]}
export interface EditableDraft {scenario: PlanningOptions; semesters: EditableSemester[]}
export interface DraftSummary {
  synthetic: boolean
  label: 'Validated complete' | 'Valid partial draft' | 'Invalid draft'
  validation: PlanValidation
  metrics: {scheduled_credits_unique: number; scheduled_courses_unique: number; remaining_courses: number; last_scheduled_term: number | null}
  allocations: Record<string, number>
}
export interface SavedPlanVersion extends EditableDraft, DraftSummary {
  id: string; name: string; created_at: string
}
export interface EditableComparison {
  baseline: DraftSummary; candidate: DraftSummary
  changed_courses: {code: string; name: string; before_term: number | null; after_term: number | null; shift: number | null}[]
  comparison_is_valid: boolean; both_complete: boolean; note: string
}

// Phase 10: synthetic faculty/section scheduling, independent from degree course plans.
export interface FacultyTeacher {id:string;name:string;specialization:string;qualified_courses:string[];max_weekly_sessions:number;unavailable:string[];preferred_days:string[];preferred_slots:string[];preferred_courses:string[]}
export interface FacultyRoom {id:string;name:string;room_type:'lecture'|'lab';capacity:number;unavailable:string[]}
export interface FacultySection {id:string;course_code:string;course_name:string;short_name:string;label:string;cohort:string;students:number;room_type:'lecture'|'lab';weekly_sessions:number}
export interface FacultyAssignment {section_id:string;occurrence:number;teacher_id:string;room_id:string;day:string;slot:string}
export interface FacultyCatalog {preference_revision:number;synthetic:boolean;term_label:string;notice:string;days:string[];slots:string[];teachers:FacultyTeacher[];rooms:FacultyRoom[];sections:FacultySection[];seed_assignments:FacultyAssignment[]}
export interface FacultyViolation {code:string;message:string;section_id:string|null;occurrence:number|null}
export interface FacultyValidation {valid:boolean;complete:boolean;violations:FacultyViolation[];missing:{section_id:string;occurrence:number}[];metrics:{scheduled_meetings:number;required_meetings:number;unassigned_meetings:number;conflict_count:number;active_teachers:number;rooms_used:number;weekly_teaching_hours:number;preference_match_percentage:number|null};teacher_workloads:{teacher_id:string;name:string;scheduled:number;maximum:number;percentage:number;preferred:number;preference_percentage:number|null}[];room_usage:{room_id:string;name:string;scheduled:number;available_slots:number}[];preferences:{matched_meetings:number;evaluated_meetings:number;unmatched_meetings:number;notes:{section_id:string;occurrence:number;teacher_id:string;reasons:string[]}[]}}
export interface FacultyWorkspace {assignments:FacultyAssignment[];revision:number;updated_at:string|null;is_seed:boolean;validation:FacultyValidation}
export interface FacultyVersion {id:string;name:string;assignments:FacultyAssignment[];created_at:string;validation:FacultyValidation}
export interface FacultyAutoResult {assignments:FacultyAssignment[];validation:FacultyValidation;method:string;preserved_existing:boolean;optimality_guaranteed:boolean}

export interface FacultyPreferences {preferred_days:string[];preferred_slots:string[];preferred_courses:string[];unavailable:string[];max_weekly_sessions:number}
export interface FacultyPreferencesResponse {revision:number;updated_at:string|null;overrides:Record<string,FacultyPreferences>;teachers:FacultyTeacher[];synthetic:boolean}
export interface FacultyPreferenceSaveResponse {revision:number;overrides:Record<string,FacultyPreferences>;teacher:FacultyTeacher}

// Phase 11: read-only analytics derived from selected validated sources; no LLM metrics.
export interface ReportSource {kind:string;name:string;version_id?:string|null;revision?:number;created_at?:string|null}
export interface ReportTerm {term:number;label:string;credits:number;courses:number}
export interface ReportAcademic {
  source:ReportSource;status:string;valid:boolean;complete:boolean;violations:string[];unscheduled:string[]
  credits_earned:number;credits_required:number;credits_remaining:number;progress_percentage:number
  courses_completed:number;courses_remaining:number;courses_to_retake:number;last_scheduled_term:number|null
  term_loads:ReportTerm[];categories:{category:string;credits:number;courses:number}[]
  semester_details:{term:number;label:string;credits:number;courses:{code:string;name:string;credits:number}[]}[]
}
export interface ReportTeacher {
  id:string;name:string;specialization:string;hours:number;capacity:number;utilization_percentage:number
  preferred_meetings:number;preference_match_percentage:number|null;has_explicit_preferences:boolean
  subject_misses:number;day_misses:number;time_misses:number
}
export interface ReportRoom {id:string;name:string;type:string;capacity:number;meetings:number;occupied_slots:number;available_slots:number;utilization_percentage:number|null}
export interface ReportFaculty {
  source:ReportSource;status:string;valid:boolean;complete:boolean;total_sections:number;teacher_count:number;room_count:number
  scheduled_meetings:number;required_meetings:number;unassigned_meetings:number;hard_violations:number;weekly_contact_hours:number
  preference_match_percentage:number|null;preference_evaluated_meetings:number
  room_utilization_percentage:number|null;total_room_slots:number;occupied_room_slots:number;workload_average_hours:number
  conflict_types:{type:string;count:number}[];conflicts:FacultyViolation[];teachers:ReportTeacher[];rooms:ReportRoom[]
  heatmap:{day:string;slot:string;occupied_rooms:number;available_rooms:number;utilization_percentage:number|null}[]
  daily_meetings:{day:string;meetings:number}[];slot_meetings:{slot:string;meetings:number}[];cohorts:{cohort:string;meetings:number}[]
}
export interface OperationsReport {
  report_id:string;generated_at_utc:string;synthetic:boolean;disclaimer:string
  academic:ReportAcademic;faculty:ReportFaculty
  integrity:{academic_source_validated:boolean;faculty_source_validated:boolean;academic_complete:boolean;faculty_complete:boolean;can_label_fully_validated:boolean}
}

// Phase 12 — submitted, potentially unsaved faculty timetable context.
export interface FacultySchedulingContext {
  assignments: FacultyAssignment[]
  selected_section_id?: string | null
  selected_occurrence?: number
}
export interface FacultySchedulingAudit {
  source:string; status:string; valid:boolean; complete:boolean
  metrics:FacultyValidation['metrics']; issues:FacultyViolation[]
  unassigned:{section_id:string;occurrence:number}[]
  candidate_alternatives:FacultyAssignment[]
  recommendations_are_proposals_only:boolean; auto_applied_changes:boolean
}
