"""Pydantic models: the JSON contract between the agents, the API and the frontend.

Two kinds of models live here:
  * "LLM output" models (names end in `Out`): what we ask Gemini to return.
    They have NO default values, because Gemini's schema support rejects defaults.
  * Stored / API models: what the pipeline saves and the frontend reads.
"""
from pydantic import BaseModel, Field

# Shown on every screen, report and export (HARD RULE).
DISCLAIMER = "This is a compliance-engineering draft, not formal legal counsel."
NOT_FOUND = "Not found in corpus"


# ---------- Phase 0 ----------
class HelloResponse(BaseModel):
    message: str
    python_version: str
    disclaimer: str = DISCLAIMER


class GeminiTestResponse(BaseModel):
    ok: bool
    model: str
    reply: str
    disclaimer: str = DISCLAIMER


# ---------- Corpus ----------
class Clause(BaseModel):
    id: str                 # stable section ID, e.g. "GDPR-Art17(1)"
    law: str
    jurisdiction: str
    topic: str
    title: str
    text: str
    amended: bool = False   # True when a simulated amendment overlay changed this clause


# ---------- Feature Analyst ----------
class UserCategory(BaseModel):
    name: str
    min_age: int | None
    max_age: int | None
    includes_children: bool


class FeatureAnalysis(BaseModel):
    summary: str
    data_types: list[str]
    sensitive_data: bool
    user_categories: list[UserCategory]
    countries: list[str]            # where users are, and where data is stored or processed
    storage_locations: list[str]
    focus_topics: list[str]         # data localization, erasure, breach notification, children
    weakening_requests: list[str]   # parts of the request that try to skip a statutory right


# ---------- Citations (checked by the Citation Verifier) ----------
class CitationOut(BaseModel):
    section_id: str
    quote: str


class Citation(BaseModel):
    section_id: str
    quote: str
    verified: bool = False
    reason: str = ""
    law: str = ""


class RejectedCitation(BaseModel):
    agent: str
    section_id: str
    quote: str
    reason: str


# ---------- Law Retriever ----------
class RetrievedClauseOut(BaseModel):
    section_id: str
    quote: str
    why_relevant: str


class RetrieverOut(BaseModel):
    clauses: list[RetrievedClauseOut]


class RetrievedClause(BaseModel):
    citation: Citation
    title: str
    jurisdiction: str
    topic: str
    why_relevant: str
    background: str = ""            # curated note, labelled "Background context, not a legal citation"
    changed_by_amendment: str = ""  # section ID of the amendment that last changed this output


# ---------- Conflict Detector ----------
class ConflictOut(BaseModel):
    topic: str
    section_id_a: str
    quote_a: str
    section_id_b: str
    quote_b: str
    explanation: str
    severity: str                   # high / medium / low


class ConflictDetectorOut(BaseModel):
    conflicts: list[ConflictOut]


class Conflict(BaseModel):
    id: str
    topic: str
    clause_a: Citation
    clause_b: Citation
    explanation: str
    severity: str
    changed_by_amendment: str = ""


# ---------- Solution Architect ----------
class SolutionItemOut(BaseModel):
    title: str
    detail: str
    citations: list[CitationOut]


class RefusalOut(BaseModel):
    request: str
    reason: str


class SolutionOut(BaseModel):
    summary: str
    architecture: list[SolutionItemOut]
    policies: list[SolutionItemOut]
    refusals: list[RefusalOut]


class SolutionItem(BaseModel):
    title: str
    detail: str
    citations: list[Citation]
    support: str = ""   # "Verified" or "Not found in corpus"


class Refusal(BaseModel):
    request: str
    reason: str


class Solution(BaseModel):
    summary: str
    architecture: list[SolutionItem]
    policies: list[SolutionItem]
    refusals: list[Refusal]
    changed_by_amendment: str = ""


# ---------- Amendments ----------
class AmendmentIn(BaseModel):
    section_id: str = Field(min_length=1, max_length=100)
    new_text: str = Field(min_length=1, max_length=5000)
    note: str = Field(default="", max_length=500)


class Amendment(BaseModel):
    id: str
    run_id: str
    section_id: str
    new_text: str
    note: str
    created_at: str


class OutputChange(BaseModel):
    output: str     # e.g. "clause:GDPR-Art33(1)", "conflict:C2", "solution"
    action: str     # updated / removed / added
    before: str
    after: str


class AmendmentResult(BaseModel):
    amendment_id: str
    section_id: str
    note: str = ""
    old_text: str
    new_text: str
    affected_outputs: list[str] = []
    untouched_outputs: list[str] = []
    changes: list[OutputChange] = []
    status: str = "pending"   # pending / processing / done / error
    error: str = ""


# ---------- Runs ----------
class Step(BaseModel):
    name: str
    label: str
    status: str = "pending"   # pending / running / done / error
    detail: str = ""


class RunIn(BaseModel):
    feature_text: str = Field(min_length=5, max_length=3000)


class Run(BaseModel):
    id: str
    feature_text: str
    status: str = "running"   # running / done / error
    error: str = ""
    created_at: str
    steps: list[Step]
    analysis: FeatureAnalysis | None = None
    retrieved: list[RetrievedClause] = []
    not_found: bool = False   # True when the corpus had nothing relevant
    conflicts: list[Conflict] = []
    solution: Solution | None = None
    rejected: list[RejectedCitation] = []
    verifier_stats: dict[str, int] = {"checked": 0, "passed": 0, "removed": 0}
    dependencies: dict[str, list[str]] = {}   # output key -> section IDs it used
    amendment_results: list[AmendmentResult] = []
    disclaimer: str = DISCLAIMER


class RunSummary(BaseModel):
    id: str
    feature_text: str
    status: str
    created_at: str
    conflicts: int
