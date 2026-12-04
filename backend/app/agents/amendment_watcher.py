"""Amendment Watcher: when a clause is amended, re-evaluate ONLY the outputs that used it.

Every output of a run records the section IDs it used (run.dependencies), e.g.
    "clause:GDPR-Art33(1)" -> ["GDPR-Art33(1)"]
    "conflict:C2"          -> ["GDPR-Art33(1)", "CERTIN-2022-Dir(ii)"]
    "solution"             -> [... every section it cites or whose conflicts it resolves ...]
Outputs that do not depend on the amended clause are left untouched.
"""
from app.agents import citation_verifier, conflict_detector, law_retriever, solution_architect
from app.models import Amendment, AmendmentResult, Clause, OutputChange, RejectedCitation, Run


def find_affected(dependencies: dict[str, list[str]], section_id: str) -> tuple[list[str], list[str]]:
    """Split output keys into (depends on section_id, does not)."""
    affected = [key for key, ids in dependencies.items() if section_id in ids]
    untouched = [key for key in dependencies if key not in affected]
    return affected, untouched


def solution_dependencies(run: Run) -> list[str]:
    """Section IDs the solution depends on: what it cites plus the clauses of the conflicts it resolves."""
    ids = set()
    if run.solution:
        for item in run.solution.architecture + run.solution.policies:
            ids.update(c.section_id for c in item.citations)
    for conflict in run.conflicts:
        ids.update([conflict.clause_a.section_id, conflict.clause_b.section_id])
    return sorted(ids)


def reevaluate(run: Run, amendment: Amendment, corpus: dict[str, Clause],
               background: dict[str, str]) -> tuple[AmendmentResult, list[RejectedCitation], int]:
    """Update `run` in place for one amendment. Returns (what changed, rejected quotes, quotes passed)."""
    sid = amendment.section_id
    affected, untouched = find_affected(run.dependencies, sid)
    changes: list[OutputChange] = []
    removed: list[RejectedCitation] = []
    passed = 0
    analysis = run.analysis

    # 1. The retrieved clause itself: re-quote it from the amended text.
    old_item = next((r for r in run.retrieved if r.citation.section_id == sid), None)
    if old_item is not None:
        out = law_retriever.retrieve([corpus[sid]], analysis)
        new_items, bad = citation_verifier.gate_retrieved(
            corpus, [c for c in out.clauses if c.section_id == sid], background)
        removed += bad
        passed += len(new_items[:1])
        index = run.retrieved.index(old_item)
        if new_items:
            new_items[0].changed_by_amendment = sid
            run.retrieved[index] = new_items[0]
            changes.append(OutputChange(output=f"clause:{sid}", action="updated",
                                        before=old_item.citation.quote, after=new_items[0].citation.quote))
        else:
            run.retrieved.pop(index)
            run.dependencies.pop(f"clause:{sid}", None)
            changes.append(OutputChange(output=f"clause:{sid}", action="removed",
                                        before=old_item.citation.quote,
                                        after="No longer relevant after the amendment (or no verbatim quote passed the verifier)."))

    # 2. Conflicts that involve the clause: drop them and re-detect conflicts for this clause only.
    old_conflicts = [c for c in run.conflicts if sid in (c.clause_a.section_id, c.clause_b.section_id)]
    if old_conflicts or old_item is not None:
        run.conflicts = [c for c in run.conflicts if c not in old_conflicts]
        for c in old_conflicts:
            run.dependencies.pop(f"conflict:{c.id}", None)
        new_conflicts = []
        if any(r.citation.section_id == sid for r in run.retrieved):
            clauses = [corpus[r.citation.section_id] for r in run.retrieved]
            out = conflict_detector.detect(clauses, analysis, focus_section_id=sid)
            next_number = 1 + max([int(c.id[1:]) for c in run.conflicts + old_conflicts if c.id[1:].isdigit()] or [0])
            new_conflicts, bad = citation_verifier.gate_conflicts(
                corpus, [c for c in out.conflicts if sid in (c.section_id_a, c.section_id_b)], next_number)
            removed += bad
            passed += 2 * len(new_conflicts)
        for c in new_conflicts:
            c.changed_by_amendment = sid
            run.conflicts.append(c)
            run.dependencies[f"conflict:{c.id}"] = [c.clause_a.section_id, c.clause_b.section_id]
        changes += _diff_conflicts(old_conflicts, new_conflicts)

    # 3. The solution: rebuild only if it depends on the clause or its conflicts changed.
    conflicts_changed = any(ch.output.startswith("conflict:") for ch in changes)
    if run.solution is not None and ("solution" in affected or conflicts_changed):
        before = run.solution.summary
        clause_texts = {cid: corpus[cid].text for cid in corpus}
        out = solution_architect.design(run.feature_text, analysis, run.retrieved, clause_texts, run.conflicts)
        run.solution, bad = citation_verifier.gate_solution(corpus, out)
        removed += bad
        passed += sum(len(i.citations) for i in run.solution.architecture + run.solution.policies)
        run.solution.changed_by_amendment = sid
        run.dependencies["solution"] = solution_dependencies(run)
        changes.append(OutputChange(output="solution", action="updated", before=before, after=run.solution.summary))

    touched = {ch.output for ch in changes} | set(affected)
    result = AmendmentResult(
        amendment_id=amendment.id, section_id=sid, note=amendment.note,
        old_text="", new_text=amendment.new_text,
        affected_outputs=sorted(touched),
        untouched_outputs=[key for key in untouched if key not in touched],
        changes=changes, status="done")
    return result, removed, passed


def _diff_conflicts(old, new) -> list[OutputChange]:
    """Pair old and new conflicts by their two section IDs to describe what changed."""
    def pair(c):
        return frozenset([c.clause_a.section_id, c.clause_b.section_id])

    changes, matched = [], set()
    for o in old:
        match = next((n for n in new if pair(n) == pair(o) and n.id not in matched), None)
        if match:
            matched.add(match.id)
            changes.append(OutputChange(output=f"conflict:{o.id}", action="updated",
                                        before=f"[{o.severity}] {o.explanation}",
                                        after=f"now {match.id} [{match.severity}] {match.explanation}"))
        else:
            changes.append(OutputChange(output=f"conflict:{o.id}", action="removed",
                                        before=f"[{o.severity}] {o.explanation}", after="Conflict no longer exists."))
    for n in new:
        if n.id not in matched:
            changes.append(OutputChange(output=f"conflict:{n.id}", action="added",
                                        before="", after=f"[{n.severity}] {n.explanation}"))
    return changes
