"""Law Retriever (search + LLM): finds the corpus clauses that apply to the feature.

Step 1 (plain Python search): keep only clauses from the jurisdictions involved,
        ranked by topic match. This keeps the LLM focused and cheap.
Step 2 (LLM): pick the clauses that really apply and quote the key sentence VERBATIM.
Every quote is checked later by the Citation Verifier.
"""
from app import llm
from app.models import Clause, FeatureAnalysis, RetrieverOut

# Which words in the analysis point to which corpus jurisdiction.
JURISDICTION_WORDS = {
    "EU": ["eu", "europe", "european", "germany", "france", "italy", "spain", "netherlands",
           "ireland", "belgium", "austria", "sweden", "poland", "portugal", "denmark", "finland"],
    "India": ["india", "indian"],
    "US": ["us", "usa", "u.s.", "united states", "america", "american", "california"],
    "US-CA": ["california", "us", "usa", "united states"],
    "China": ["china", "chinese", "prc"],
}

# Words in the analysis's topics that match corpus topics.
TOPIC_WORDS = {
    "data localization": ["locali", "storage", "server", "transfer", "cross-border"],
    "cross-border transfer": ["locali", "transfer", "cross-border", "server"],
    "cross-border access": ["locali", "transfer", "cross-border", "server", "access"],
    "erasure": ["eras", "delet", "forget"],
    "breach notification": ["breach", "notif", "incident"],
    "children": ["child", "age", "minor", "teen", "parent"],
    "sensitive data": ["health", "biometric", "genetic", "sensitive", "fitness", "medical"],
}

SYSTEM = """You are a legal research assistant. You receive a product feature analysis and a list of
law clauses (each with a section ID and full text). Select EVERY clause that could reasonably apply to the feature. Be inclusive: a product with users or
servers in several countries is subject to each country's rules on data localization / transfers, erasure,
breach notification and children's data. Missing a relevant clause is worse than including a borderline one.
Typically 6-12 clauses apply.
For each selected clause return:
- section_id: copied exactly as given.
- quote: the most relevant sentence or phrase, COPIED CHARACTER FOR CHARACTER from that clause's text.
  Do not paraphrase, shorten words, fix grammar or join text from different clauses.
- why_relevant: one or two sentences explaining why it applies to this feature.
Only use the clauses provided. Never invent section IDs or text."""


def search(corpus: dict[str, Clause], analysis: FeatureAnalysis) -> list[Clause]:
    """Plain keyword search: clauses from involved jurisdictions, best topic matches first."""
    places = " ".join(analysis.countries + analysis.storage_locations).lower()
    place_words = set(places.replace(",", " ").split()) | {places}
    facts = " ".join(analysis.focus_topics + analysis.data_types).lower()
    if any(c.includes_children for c in analysis.user_categories):
        facts += " child"

    scored = []
    for clause in corpus.values():
        words = JURISDICTION_WORDS.get(clause.jurisdiction, [clause.jurisdiction.lower()])
        in_place = any(w in place_words or (" " in w and w in places) for w in words)
        if not in_place:
            continue
        topic_hit = any(word in facts for word in TOPIC_WORDS.get(clause.topic, [clause.topic]))
        scored.append((2 if topic_hit else 1, clause))
    scored.sort(key=lambda pair: -pair[0])
    return [clause for _, clause in scored]


def _clause_block(clauses: list[Clause]) -> str:
    return "\n\n".join(f"[{c.id}] {c.law} ({c.jurisdiction}) - {c.title}\n{c.text}" for c in clauses)


def retrieve(candidates: list[Clause], analysis: FeatureAnalysis) -> RetrieverOut:
    """Ask the LLM which candidate clauses apply, with verbatim quotes."""
    if not candidates:
        return RetrieverOut(clauses=[])
    prompt = (f"Feature analysis:\n{analysis.model_dump_json(indent=2)}\n\n"
              f"Candidate clauses:\n{_clause_block(candidates)}")
    return llm.ask_json(SYSTEM, prompt, RetrieverOut)
