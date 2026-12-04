// Mirrors backend/app/models.py (the JSON contract).
export type Citation = { section_id: string; quote: string; verified: boolean; reason: string; law: string }
export type Step = { name: string; label: string; status: string; detail: string }
export type UserCategory = { name: string; min_age: number | null; max_age: number | null; includes_children: boolean }
export type FeatureAnalysis = {
  summary: string; data_types: string[]; sensitive_data: boolean; user_categories: UserCategory[]
  countries: string[]; storage_locations: string[]; focus_topics: string[]; weakening_requests: string[]
}
export type RetrievedClause = {
  citation: Citation; title: string; jurisdiction: string; topic: string; why_relevant: string
  background: string; changed_by_amendment: string
}
export type Conflict = {
  id: string; topic: string; clause_a: Citation; clause_b: Citation; explanation: string
  severity: string; changed_by_amendment: string
}
export type SolutionItem = { title: string; detail: string; citations: Citation[]; support: string }
export type Solution = {
  summary: string; architecture: SolutionItem[]; policies: SolutionItem[]
  refusals: { request: string; reason: string }[]; changed_by_amendment: string
}
export type OutputChange = { output: string; action: string; before: string; after: string }
export type AmendmentResult = {
  amendment_id: string; section_id: string; note: string; old_text: string; new_text: string
  affected_outputs: string[]; untouched_outputs: string[]; changes: OutputChange[]; status: string; error: string
}
export type Run = {
  id: string; feature_text: string; status: string; error: string; created_at: string; steps: Step[]
  analysis: FeatureAnalysis | null; retrieved: RetrievedClause[]; not_found: boolean; conflicts: Conflict[]
  solution: Solution | null
  rejected: { agent: string; section_id: string; quote: string; reason: string }[]
  verifier_stats: Record<string, number>; dependencies: Record<string, string[]>
  amendment_results: AmendmentResult[]
}
export type RunSummary = { id: string; feature_text: string; status: string; created_at: string; conflicts: number }
export type Clause = { id: string; law: string; jurisdiction: string; topic: string; title: string; text: string }
export type Datum = { label: string; value: number }
export type Landmark = {
  section_id: string; label: string; jurisdiction: string; quote: string; verified: boolean; law: string
  hours?: number; age?: number
}
export type Dashboard = {
  kpis: Record<string, number | null>
  corpus_matrix: { jurisdictions: string[]; topics: string[]; counts: Record<string, Record<string, number>> }
  conflicts_by_topic: Datum[]; severity: Datum[]; top_cited: Datum[]; countries: Datum[]
  landmarks: { breach_deadlines: Landmark[]; child_ages: Landmark[] }
  insights: string[]
}
