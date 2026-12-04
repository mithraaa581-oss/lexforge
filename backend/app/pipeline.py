"""Runs the agents in order, in a background thread.

Rules enforced here:
  * Every quote passes the Citation Verifier BEFORE it is stored or returned.
  * Every output records which section IDs it used (run.dependencies), so the
    Amendment Watcher can re-evaluate only what depends on a changed clause.
  * Progress is saved after every step, so the frontend can show it live.
"""
import threading
import traceback
import uuid
from datetime import datetime, timezone

from app.agents import (amendment_watcher, citation_verifier, conflict_detector,
                        feature_analyst, law_retriever, solution_architect)
from app.corpus import apply_amendments, load_background, load_corpus
from app.models import Amendment, AmendmentIn, AmendmentResult, RejectedCitation, Run, Step
from app.storage import get_storage

STEPS = [
    ("feature_analyst", "Feature Analyst"),
    ("law_retriever", "Law Retriever"),
    ("conflict_detector", "Conflict Detector"),
    ("solution_architect", "Solution Architect"),
    ("citation_verifier", "Citation Verifier (final gate)"),
]

_update_lock = threading.Lock()        # one read-modify-write of a run at a time
_worker_locks: dict[str, threading.Lock] = {}   # one worker per run at a time


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _worker_lock(run_id: str) -> threading.Lock:
    with _update_lock:
        return _worker_locks.setdefault(run_id, threading.Lock())


def _update(run_id: str, change) -> Run:
    """Load the run, apply `change(run)`, save it. Always use this to modify a run."""
    with _update_lock:
        storage = get_storage()
        run = storage.get_run(run_id)
        change(run)
        storage.save_run(run)
        return run


def _set_step(run_id: str, name: str, status: str, detail: str = "") -> None:
    def change(run: Run):
        for step in run.steps:
            if step.name == name:
                step.status = status
                step.detail = detail or step.detail
    _update(run_id, change)


def _record_verifier(run: Run, passed: int, removed: list[RejectedCitation]) -> None:
    """Add the verifier's results to the run's statistics and the 'removed' list."""
    run.rejected += removed
    run.verifier_stats["checked"] += passed + len(removed)
    run.verifier_stats["passed"] += passed
    run.verifier_stats["removed"] += len(removed)
    for step in run.steps:
        if step.name == "citation_verifier":
            s = run.verifier_stats
            step.detail = f"{s['checked']} quotes checked, {s['passed']} verbatim, {s['removed']} removed"


def run_corpus(run_id: str):
    """The corpus as this run sees it: the files plus this run's amendment overlays."""
    return apply_amendments(load_corpus(), get_storage().list_amendments(run_id))


# ---------------------------------------------------------------- start a run
def start_run(feature_text: str) -> Run:
    run = Run(id=uuid.uuid4().hex[:12], feature_text=feature_text.strip(), created_at=_now(),
              steps=[Step(name=n, label=label) for n, label in STEPS])
    get_storage().save_run(run)
    threading.Thread(target=_execute, args=(run.id,), daemon=True).start()
    return run


def _execute(run_id: str) -> None:
    with _worker_lock(run_id):
        try:
            _main(run_id)
        except Exception as error:
            traceback.print_exc()

            def fail(run: Run):
                run.status = "error"
                run.error = str(error)
                for step in run.steps:
                    if step.status == "running":
                        step.status = "error"
            _update(run_id, fail)
        _process_pending_amendments(run_id)


def _main(run_id: str) -> None:
    background = load_background()
    feature_text = get_storage().get_run(run_id).feature_text
    _set_step(run_id, "citation_verifier", "running", "Waiting for quotes...")

    # 1. Feature Analyst
    _set_step(run_id, "feature_analyst", "running")
    analysis = feature_analyst.analyze(feature_text)

    def save_analysis(run: Run):
        run.analysis = analysis
    _update(run_id, save_analysis)
    _set_step(run_id, "feature_analyst", "done",
              f"{len(analysis.data_types)} data type(s), {len(analysis.countries)} countr{'y' if len(analysis.countries) == 1 else 'ies'}")

    # 2. Law Retriever (keyword search + LLM), then the verifier gate
    _set_step(run_id, "law_retriever", "running")
    corpus = run_corpus(run_id)
    candidates = law_retriever.search(corpus, analysis)
    out = law_retriever.retrieve(candidates, analysis)
    retrieved, removed = citation_verifier.gate_retrieved(corpus, out.clauses, background)

    def save_retrieved(run: Run):
        run.retrieved = retrieved
        run.not_found = not retrieved
        for item in retrieved:
            run.dependencies[f"clause:{item.citation.section_id}"] = [item.citation.section_id]
        _record_verifier(run, len(retrieved), removed)
    _update(run_id, save_retrieved)
    _set_step(run_id, "law_retriever", "done",
              f"{len(candidates)} candidates searched, {len(retrieved)} clauses quoted verbatim")

    # 3. Conflict Detector, then the verifier gate
    _set_step(run_id, "conflict_detector", "running")
    corpus = run_corpus(run_id)   # re-read: an amendment may have been injected mid-run
    clauses = [corpus[r.citation.section_id] for r in retrieved]
    out = conflict_detector.detect(clauses, analysis)
    conflicts, removed = citation_verifier.gate_conflicts(corpus, out.conflicts, first_number=1)

    def save_conflicts(run: Run):
        run.conflicts = conflicts
        for c in conflicts:
            run.dependencies[f"conflict:{c.id}"] = [c.clause_a.section_id, c.clause_b.section_id]
        _record_verifier(run, 2 * len(conflicts), removed)
    _update(run_id, save_conflicts)
    _set_step(run_id, "conflict_detector", "done", f"{len(conflicts)} verified conflicts")

    # 4. Solution Architect, then the verifier gate
    _set_step(run_id, "solution_architect", "running")
    corpus = run_corpus(run_id)
    clause_texts = {cid: corpus[cid].text for cid in corpus}
    out = solution_architect.design(feature_text, analysis, retrieved, clause_texts, conflicts)
    solution, removed = citation_verifier.gate_solution(corpus, out)

    def save_solution(run: Run):
        run.solution = solution
        run.dependencies["solution"] = amendment_watcher.solution_dependencies(run)
        passed = sum(len(i.citations) for i in solution.architecture + solution.policies)
        _record_verifier(run, passed, removed)
        run.status = "done"
        for step in run.steps:
            if step.name in ("solution_architect", "citation_verifier"):
                step.status = "done"
    _update(run_id, save_solution)
    _set_step(run_id, "solution_architect", "done",
              f"{len(solution.architecture)} components, {len(solution.policies)} policies, "
              f"{len(solution.refusals)} refusals")


# ---------------------------------------------------------------- amendments
def add_amendment(run_id: str, body: AmendmentIn) -> AmendmentResult:
    """Store an amendment overlay and queue the Amendment Watcher (works mid-run too)."""
    old_text = run_corpus(run_id)[body.section_id].text
    amendment = Amendment(id=uuid.uuid4().hex[:8], run_id=run_id, section_id=body.section_id,
                          new_text=body.new_text.strip(), note=body.note.strip(), created_at=_now())
    get_storage().add_amendment(amendment)
    result = AmendmentResult(amendment_id=amendment.id, section_id=amendment.section_id, note=amendment.note,
                             old_text=old_text, new_text=amendment.new_text, status="pending")

    def queue(run: Run):
        run.amendment_results.append(result)
        for step in run.steps:
            if step.name == "amendment_watcher":
                break
        else:
            run.steps.append(Step(name="amendment_watcher", label="Amendment Watcher"))
    _update(run_id, queue)
    # If the pipeline is still running, this thread waits for it, then re-evaluates.
    threading.Thread(target=_watch, args=(run_id,), daemon=True).start()
    return result


def _watch(run_id: str) -> None:
    with _worker_lock(run_id):
        _process_pending_amendments(run_id)


def _process_pending_amendments(run_id: str) -> None:
    """Run the Amendment Watcher for every amendment that is still pending."""
    storage = get_storage()
    amendments = storage.list_amendments(run_id)
    background = load_background()
    base = load_corpus()
    for index, amendment in enumerate(amendments):
        run = storage.get_run(run_id)
        result = next((r for r in run.amendment_results if r.amendment_id == amendment.id), None)
        if result is None or result.status != "pending":
            continue
        _set_result(run_id, amendment.id, status="processing")
        _set_step(run_id, "amendment_watcher", "running", f"Re-evaluating outputs that use {amendment.section_id}")
        if run.status != "done" or run.analysis is None:
            _set_result(run_id, amendment.id, status="error",
                        error="The run did not finish, so there are no outputs to re-evaluate.")
            _set_step(run_id, "amendment_watcher", "error", "Run did not finish")
            continue
        corpus = apply_amendments(base, amendments[: index + 1])
        try:
            new_result, removed, passed = amendment_watcher.reevaluate(run, amendment, corpus, background)
        except Exception as error:
            traceback.print_exc()
            _set_result(run_id, amendment.id, status="error", error=str(error))
            _set_step(run_id, "amendment_watcher", "error", str(error))
            continue

        def save(latest: Run):
            # Copy the re-evaluated outputs onto the latest stored run.
            latest.retrieved = run.retrieved
            latest.conflicts = run.conflicts
            latest.solution = run.solution
            latest.dependencies = run.dependencies
            _record_verifier(latest, passed, removed)
            for i, r in enumerate(latest.amendment_results):
                if r.amendment_id == amendment.id:
                    latest.amendment_results[i] = new_result.model_copy(update={"old_text": r.old_text})
        _update(run_id, save)
        _set_step(run_id, "amendment_watcher", "done",
                  f"{amendment.section_id}: {len(new_result.affected_outputs)} outputs re-evaluated, "
                  f"{len(new_result.untouched_outputs)} untouched")


def _set_result(run_id: str, amendment_id: str, **fields) -> None:
    def change(run: Run):
        for i, r in enumerate(run.amendment_results):
            if r.amendment_id == amendment_id:
                run.amendment_results[i] = r.model_copy(update=fields)
    _update(run_id, change)
