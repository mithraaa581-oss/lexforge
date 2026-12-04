"""Citation Verifier: PLAIN PYTHON, NO LLM. The final gate for every quote.

A quote passes only if it appears VERBATIM in the corpus under the cited section ID.
The only things we forgive are differences in whitespace and straight vs curly quote marks;
every word, number and punctuation mark must match exactly.
"""
from app.models import (
    NOT_FOUND, Citation, CitationOut, Clause, Conflict, ConflictOut, Refusal, RejectedCitation,
    RetrievedClause, RetrievedClauseOut, Solution, SolutionItem, SolutionOut,
)


def _normalise(text: str) -> str:
    """Turn curly quotes into straight ones and collapse all whitespace to single spaces."""
    text = (text.replace("“", '"').replace("”", '"')
                .replace("‘", "'").replace("’", "'"))
    return " ".join(text.split())


def check_quote(corpus: dict[str, Clause], section_id: str, quote: str) -> tuple[bool, str]:
    """Return (passed, reason) for one quote."""
    if not quote or not quote.strip():
        return False, "Empty quote"
    clause = corpus.get(section_id)
    if clause is None:
        return False, f"Section ID '{section_id}' does not exist in the corpus"
    if len(_normalise(quote)) < 15:
        return False, "Quote is too short to be a meaningful citation"
    if _normalise(quote) in _normalise(clause.text):
        return True, "Verbatim match"
    return False, f"Quote does not appear verbatim under {section_id}"


def verify(corpus: dict[str, Clause], citation: CitationOut | Citation) -> Citation:
    """Check one citation and return it with `verified`, `reason` and `law` filled in."""
    passed, reason = check_quote(corpus, citation.section_id, citation.quote)
    law = corpus[citation.section_id].law if passed else ""
    return Citation(section_id=citation.section_id, quote=citation.quote,
                    verified=passed, reason=reason, law=law)


def rejected(agent: str, citation: Citation) -> RejectedCitation:
    """Turn a failed citation into a record for the 'removed by verifier' list."""
    return RejectedCitation(agent=agent, section_id=citation.section_id,
                            quote=citation.quote, reason=citation.reason)


# ---------- Gate helpers: check a whole agent output, keep only what passes ----------
def gate_retrieved(corpus: dict[str, Clause], items: list[RetrievedClauseOut],
                   background: dict[str, str]) -> tuple[list[RetrievedClause], list[RejectedCitation]]:
    """Law Retriever output -> verified clauses + rejected quotes. Duplicate section IDs are dropped."""
    kept, removed, seen = [], [], set()
    for item in items:
        citation = verify(corpus, CitationOut(section_id=item.section_id, quote=item.quote))
        if not citation.verified:
            removed.append(rejected("Law Retriever", citation))
            continue
        if item.section_id in seen:
            continue
        seen.add(item.section_id)
        clause = corpus[item.section_id]
        kept.append(RetrievedClause(citation=citation, title=clause.title, jurisdiction=clause.jurisdiction,
                                    topic=clause.topic, why_relevant=item.why_relevant,
                                    background=background.get(item.section_id, "")))
    return kept, removed


def gate_conflicts(corpus: dict[str, Clause], items: list[ConflictOut],
                   first_number: int) -> tuple[list[Conflict], list[RejectedCitation]]:
    """Conflict Detector output -> conflicts whose BOTH quotes are verbatim, numbered C<n>."""
    kept, removed, number = [], [], first_number
    for item in items:
        a = verify(corpus, CitationOut(section_id=item.section_id_a, quote=item.quote_a))
        b = verify(corpus, CitationOut(section_id=item.section_id_b, quote=item.quote_b))
        for citation in (a, b):
            if not citation.verified:
                removed.append(rejected("Conflict Detector", citation))
        if a.verified and b.verified and a.section_id != b.section_id:
            severity = item.severity.lower() if item.severity.lower() in ("high", "medium", "low") else "medium"
            kept.append(Conflict(id=f"C{number}", topic=item.topic, clause_a=a, clause_b=b,
                                 explanation=item.explanation, severity=severity))
            number += 1
    return kept, removed


def gate_solution(corpus: dict[str, Clause], out: SolutionOut) -> tuple[Solution, list[RejectedCitation]]:
    """Solution Architect output -> only verified citations survive; unsupported items say 'Not found in corpus'."""
    removed = []

    def check_items(items) -> list[SolutionItem]:
        result = []
        for item in items:
            citations = []
            for raw in item.citations:
                citation = verify(corpus, raw)
                if citation.verified:
                    citations.append(citation)
                else:
                    removed.append(rejected("Solution Architect", citation))
            result.append(SolutionItem(title=item.title, detail=item.detail, citations=citations,
                                       support="Verified" if citations else NOT_FOUND))
        return result

    solution = Solution(summary=out.summary, architecture=check_items(out.architecture),
                        policies=check_items(out.policies),
                        refusals=[Refusal(request=r.request, reason=r.reason) for r in out.refusals])
    return solution, removed
