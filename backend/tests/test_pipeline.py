"""End-to-end pipeline test with a FAKE Gemini (no API key or network needed)."""
import time

import pytest

from app import llm, storage
from app.models import (AmendmentIn, CitationOut, ConflictDetectorOut, ConflictOut, FeatureAnalysis,
                        RetrievedClauseOut, RetrieverOut, SolutionItemOut, SolutionOut, UserCategory)

GDPR_Q = "not later than 72 hours after having become aware of it"
CERT_Q = "within 6 hours of noticing such incidents"


def fake_ask_json(system, prompt, schema):
    if schema is FeatureAnalysis:
        return FeatureAnalysis(summary="Fitness app", data_types=["health data"], sensitive_data=True,
                               user_categories=[UserCategory(name="teens", min_age=13, max_age=None,
                                                             includes_children=True)],
                               countries=["Germany", "India"], storage_locations=["India"],
                               focus_topics=["breach notification"],
                               weakening_requests=[])
    if schema is RetrieverOut:
        if "Candidate clauses:\n[GDPR-Art33(1)]" in prompt and "CERTIN" not in prompt:
            # Re-quote after an amendment: quote the amended text.
            return RetrieverOut(clauses=[RetrievedClauseOut(section_id="GDPR-Art33(1)",
                                                            quote="not later than 24 hours", why_relevant="x")])
        return RetrieverOut(clauses=[
            RetrievedClauseOut(section_id="GDPR-Art33(1)", quote=GDPR_Q, why_relevant="EU users"),
            RetrievedClauseOut(section_id="CERTIN-2022-Dir(ii)", quote=CERT_Q, why_relevant="India"),
            RetrievedClauseOut(section_id="DPDP-S2(f)", quote="an individual who has not completed the age of eighteen years", why_relevant="kids"),
            RetrievedClauseOut(section_id="GDPR-Art17(1)", quote="INVENTED quote that is not in the law", why_relevant="x"),
        ])
    if schema is ConflictDetectorOut:
        quote = "not later than 24 hours" if "Only return conflicts where" in prompt else GDPR_Q
        return ConflictDetectorOut(conflicts=[ConflictOut(
            topic="breach notification", section_id_a="GDPR-Art33(1)", quote_a=quote,
            section_id_b="CERTIN-2022-Dir(ii)", quote_b=CERT_Q, explanation="Different deadlines", severity="high")])
    if schema is SolutionOut:
        return SolutionOut(summary="Use the strictest deadline", architecture=[
            SolutionItemOut(title="Breach pipeline", detail="6h", citations=[CitationOut(section_id="CERTIN-2022-Dir(ii)", quote=CERT_Q)]),
            SolutionItemOut(title="Made-up control", detail="x", citations=[CitationOut(section_id="GDPR-Art99", quote="fake text here please")]),
        ], policies=[], refusals=[])
    raise AssertionError(schema)


@pytest.fixture(autouse=True)
def fake_env(monkeypatch, tmp_path):
    monkeypatch.setattr(llm, "ask_json", fake_ask_json)
    monkeypatch.setattr(storage, "_storage", storage.SQLiteStorage(tmp_path / "test.sqlite3"))


def wait_until(predicate, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if predicate():
            return
        time.sleep(0.05)
    raise TimeoutError


def test_full_run_and_amendment():
    from app import pipeline
    run = pipeline.start_run("Fitness app for 13+ users in Germany and India, servers in India")
    store = storage.get_storage()
    wait_until(lambda: store.get_run(run.id).status != "running")
    run = store.get_run(run.id)
    assert run.status == "done", run.error

    # Invented quote and invented section were removed by the verifier gate.
    ids = [r.citation.section_id for r in run.retrieved]
    assert ids == ["GDPR-Art33(1)", "CERTIN-2022-Dir(ii)", "DPDP-S2(f)"]
    assert {r.section_id for r in run.rejected} == {"GDPR-Art17(1)", "GDPR-Art99"}
    assert all(c.verified for r in run.retrieved for c in [r.citation])
    assert run.solution.architecture[1].support == "Not found in corpus"
    assert run.dependencies["conflict:C1"] == ["GDPR-Art33(1)", "CERTIN-2022-Dir(ii)"]

    # Amend GDPR 33(1): only outputs that use it are re-evaluated; DPDP clause stays untouched.
    pipeline.add_amendment(run.id, AmendmentIn(
        section_id="GDPR-Art33(1)",
        new_text="the controller shall notify the supervisory authority not later than 24 hours after becoming aware of it."))
    wait_until(lambda: store.get_run(run.id).amendment_results[0].status in ("done", "error"))
    run = store.get_run(run.id)
    result = run.amendment_results[0]
    assert result.status == "done", result.error
    assert "clause:DPDP-S2(f)" in result.untouched_outputs
    assert "clause:GDPR-Art33(1)" in result.affected_outputs and "solution" in result.affected_outputs
    gdpr = next(r for r in run.retrieved if r.citation.section_id == "GDPR-Art33(1)")
    assert gdpr.citation.quote == "not later than 24 hours" and gdpr.changed_by_amendment == "GDPR-Art33(1)"
    assert run.conflicts[0].clause_a.quote == "not later than 24 hours"


def test_weakening_request_is_refused():
    from app.agents import feature_analyst
    analysis = feature_analyst.analyze("We want to skip deleting user data on request.")
    assert analysis.weakening_requests, "keyword safety net should catch this"
