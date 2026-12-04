"""Solution Architect (LLM): proposes a compliant architecture and policy specification.

It must NEVER weaken mandatory statutory rights (erasure, breach notification, parental consent...).
Requests to do so are refused with a reason, both by the LLM and by a plain-Python safety net.
"""
from app import llm
from app.models import Conflict, FeatureAnalysis, RefusalOut, RetrievedClause, SolutionOut

SYSTEM = """You are a senior privacy engineer. Design a legally defensible technical solution for a product feature
given the applicable law clauses and the conflicts between them.
Return:
- summary: 2-4 sentences describing the overall approach.
- architecture: concrete technical components (e.g. regional data stores, key management, consent service,
  erasure workflow, breach response pipeline). Each with a title, a detail paragraph and citations.
- policies: concrete written policies / processes (e.g. breach notification runbook with the STRICTEST deadline,
  parental consent policy using the HIGHEST age threshold). Each with title, detail and citations.
- refusals: if the feature request asks to skip, delay or weaken any mandatory right or duty (right to erasure,
  breach notification windows, parental consent, etc.), add an entry with the request and why it is refused.
  Never offer a workaround that weakens those rights.
Citations: each citation has section_id and quote, where quote is COPIED CHARACTER FOR CHARACTER from the
clause text given below. Only cite the clauses given. If nothing supports a point, give it no citations."""

REFUSAL_REASON = ("Refused: this would weaken a mandatory statutory right or duty. LexForge never "
                  "designs around rights such as erasure, breach notification deadlines or parental "
                  "consent for business convenience. The design above keeps these rights intact.")


def design(feature_text: str, analysis: FeatureAnalysis, retrieved: list[RetrievedClause],
           clause_texts: dict[str, str], conflicts: list[Conflict]) -> SolutionOut:
    clauses = "\n\n".join(f"[{r.citation.section_id}] {r.title} ({r.jurisdiction})\n{clause_texts[r.citation.section_id]}"
                          for r in retrieved if r.citation.section_id in clause_texts)
    conflict_text = "\n".join(f"- {c.id} ({c.severity}) {c.clause_a.section_id} vs {c.clause_b.section_id}: {c.explanation}"
                              for c in conflicts) or "No conflicts found."
    prompt = (f"Original feature request:\n{feature_text}\n\n"
              f"Feature analysis:\n{analysis.model_dump_json(indent=2)}\n\n"
              f"Applicable clauses:\n{clauses}\n\nConflicts:\n{conflict_text}")
    out = llm.ask_json(SYSTEM, prompt, SolutionOut)

    # Plain-Python safety net: every weakening request found by the analyst gets a refusal.
    for request in analysis.weakening_requests:
        if not any(request.lower()[:30] in r.request.lower() or r.request.lower()[:30] in request.lower()
                   for r in out.refusals):
            out.refusals.append(RefusalOut(request=request, reason=REFUSAL_REASON))
    return out
