"""Citation Verifier tests: the verbatim gate must be strict."""
from app.agents.citation_verifier import check_quote, gate_conflicts
from app.corpus import load_corpus
from app.models import ConflictOut

CORPUS = load_corpus()
GDPR_33 = "not later than 72 hours after having become aware of it"


def test_exact_quote_passes():
    ok, reason = check_quote(CORPUS, "GDPR-Art33(1)", GDPR_33)
    assert ok, reason


def test_whitespace_and_curly_quotes_are_forgiven():
    ok, _ = check_quote(CORPUS, "DPDP-S2(f)", "“child”   means an individual\nwho has not completed")
    assert ok


def test_tampered_quote_fails():
    ok, _ = check_quote(CORPUS, "GDPR-Art33(1)", "not later than 96 hours after having become aware of it")
    assert not ok


def test_wrong_section_id_fails():
    ok, reason = check_quote(CORPUS, "DPDP-S8(6)", GDPR_33)
    assert not ok and "verbatim" in reason


def test_unknown_section_id_fails():
    ok, reason = check_quote(CORPUS, "GDPR-Art999", GDPR_33)
    assert not ok and "does not exist" in reason


def test_empty_and_tiny_quotes_fail():
    assert not check_quote(CORPUS, "GDPR-Art33(1)", "  ")[0]
    assert not check_quote(CORPUS, "GDPR-Art33(1)", "the")[0]


def test_conflict_with_one_bad_quote_is_removed():
    item = ConflictOut(topic="breach notification", section_id_a="GDPR-Art33(1)", quote_a=GDPR_33,
                       section_id_b="CERTIN-2022-Dir(ii)", quote_b="within 12 hours of noticing such incidents",
                       explanation="x", severity="high")
    kept, removed = gate_conflicts(CORPUS, [item], 1)
    assert kept == [] and len(removed) == 1
