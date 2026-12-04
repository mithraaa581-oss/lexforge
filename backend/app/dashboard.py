"""Dashboard statistics. Plain Python, no LLM.

Numbers about the law (deadlines, ages) come from corpus/landmarks.json and are only shown
when their verbatim quote passes the Citation Verifier. Everything else is counting.
"""
import json
from collections import Counter
from pathlib import Path

from app.agents.citation_verifier import check_quote
from app.corpus import load_corpus
from app.models import DISCLAIMER, NOT_FOUND
from app.storage import get_storage

LANDMARKS_FILE = Path(__file__).parent / "corpus" / "landmarks.json"
TOPICS = ["data localization", "erasure", "breach notification", "children"]


def _verified_landmarks(corpus) -> dict:
    """Load curated landmark numbers and keep only those whose quote is verbatim in the corpus."""
    data = json.loads(LANDMARKS_FILE.read_text(encoding="utf-8"))
    result = {}
    for key in ("breach_deadlines", "child_ages"):
        rows = []
        for row in data[key]:
            ok, reason = check_quote(corpus, row["section_id"], row["quote"])
            rows.append({**row, "verified": ok,
                         "quote": row["quote"] if ok else NOT_FOUND,
                         "law": corpus[row["section_id"]].law if ok else ""})
        result[key] = rows
    return result


def _topic_group(topic: str) -> str:
    """Map a corpus or conflict topic onto one of the four focus topics."""
    t = topic.lower()
    if "locali" in t or "transfer" in t or "cross-border" in t:
        return "data localization"
    if "eras" in t or "delet" in t:
        return "erasure"
    if "breach" in t:
        return "breach notification"
    if "child" in t or "age" in t:
        return "children"
    return "other"


def build() -> dict:
    corpus = load_corpus()
    runs = get_storage().list_runs(limit=500)
    done = [r for r in runs if r.status == "done"]

    # ----- corpus coverage -----
    jurisdictions = sorted({c.jurisdiction for c in corpus.values()})
    matrix = {j: {t: 0 for t in TOPICS + ["other"]} for j in jurisdictions}
    for clause in corpus.values():
        matrix[clause.jurisdiction][_topic_group(clause.topic)] += 1
    laws = sorted({c.law for c in corpus.values()})

    # ----- activity across runs -----
    conflicts = [c for r in done for c in r.conflicts]
    severity = Counter(c.severity for c in conflicts)
    by_topic = Counter(_topic_group(c.topic) for c in conflicts)
    cited = Counter(item.citation.section_id for r in done for item in r.retrieved)
    countries = Counter(country for r in done if r.analysis for country in r.analysis.countries)
    checked = sum(r.verifier_stats.get("checked", 0) for r in runs)
    passed = sum(r.verifier_stats.get("passed", 0) for r in runs)
    removed = sum(r.verifier_stats.get("removed", 0) for r in runs)
    refusals = sum(len(r.solution.refusals) for r in done if r.solution)
    amendments = sum(len(r.amendment_results) for r in runs)
    children_runs = sum(1 for r in done if r.analysis and any(u.includes_children for u in r.analysis.user_categories))

    # ----- plain-language insights (statistics only, never legal claims) -----
    insights = []
    if done:
        insights.append(f"{len(done)} feature{'s' if len(done) != 1 else ''} analysed, surfacing "
                        f"{len(conflicts)} verified cross-border conflicts "
                        f"({len(conflicts) / len(done):.1f} per feature on average).")
    if by_topic:
        topic, count = by_topic.most_common(1)[0]
        insights.append(f"The most common conflict area is {topic}: {count} of {len(conflicts)} conflicts.")
    if checked:
        insights.append(f"The Citation Verifier checked {checked} LLM quotes; {removed} "
                        f"({100 * removed / checked:.1f}%) {'was' if removed == 1 else 'were'} not verbatim and "
                        f"{'was' if removed == 1 else 'were'} removed before anyone saw {'it' if removed == 1 else 'them'}.")
    if refusals:
        insights.append(f"{refusals} request{'s' if refusals != 1 else ''} to weaken a statutory right "
                        f"{'were' if refusals != 1 else 'was'} refused.")
    if done and children_runs:
        insights.append(f"{children_runs} of {len(done)} analysed features involve users who may be children.")
    if cited:
        sid, count = cited.most_common(1)[0]
        insights.append(f"The most frequently applicable clause is {sid}, relevant to {count} feature{'s' if count != 1 else ''}.")
    if not insights:
        insights.append("No analyses yet. Run one from the Analyse tab to populate the activity charts.")

    return {
        "disclaimer": DISCLAIMER,
        "kpis": {
            "runs": len(runs), "done": len(done), "conflicts": len(conflicts),
            "high_severity": severity.get("high", 0),
            "verifier_checked": checked, "verifier_passed": passed, "verifier_removed": removed,
            "pass_rate": round(100 * passed / checked, 1) if checked else None,
            "refusals": refusals, "amendments": amendments,
            "clauses": len(corpus), "laws": len(laws), "jurisdictions": len(jurisdictions),
        },
        "corpus_matrix": {"jurisdictions": jurisdictions, "topics": TOPICS + ["other"], "counts": matrix},
        "conflicts_by_topic": [{"label": k, "value": v} for k, v in by_topic.most_common()],
        "severity": [{"label": s, "value": severity.get(s, 0)} for s in ("high", "medium", "low")],
        "top_cited": [{"label": k, "value": v} for k, v in cited.most_common(8)],
        "countries": [{"label": k, "value": v} for k, v in countries.most_common(8)],
        "landmarks": _verified_landmarks(corpus),
        "insights": insights,
    }
