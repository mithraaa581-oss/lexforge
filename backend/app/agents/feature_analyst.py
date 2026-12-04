"""Feature Analyst (LLM): turns a feature description into structured facts."""
import re

from app import llm
from app.models import FeatureAnalysis

SYSTEM = """You are a privacy compliance analyst. Read a proposed product feature and extract:
- summary: one sentence describing the feature.
- data_types: every kind of personal data involved (e.g. "health data", "location", "payment data").
- sensitive_data: true if any special-category data (health, biometric, genetic, children's data) is involved.
- user_categories: each group of users, with min_age / max_age as numbers (null if not stated) and
  includes_children = true if anyone could be under 18.
- countries: every country or region where users live OR data is stored/processed/accessed.
  Use plain names like "EU", "Germany", "India", "United States", "California", "China".
- storage_locations: where the data is stored or processed (countries/regions).
- focus_topics: which of these apply: "data localization", "right to erasure",
  "breach notification", "children's data". Any service storing personal data is subject to erasure and
  breach notification; any cross-border storage raises data localization; any user under 18 raises children's data.
- weakening_requests: quote any part of the request that asks to skip, delay, weaken or avoid a
  user right or legal duty (e.g. not deleting data on request, not notifying a breach). Empty list if none.
Only use facts stated or clearly implied by the text. Do not invent countries."""

# Simple keyword safety net in plain Python, in case the LLM misses a weakening request.
WEAKENING_PATTERN = re.compile(
    r"\b(skip|avoid|ignore|bypass|disable|delay|postpone|never|without|don'?t|do not|no need to)\b"
    r"[^.]{0,60}\b(eras|delet|forget|breach|notif|report|consent|parent)",
    re.IGNORECASE,
)


def analyze(feature_text: str) -> FeatureAnalysis:
    analysis = llm.ask_json(SYSTEM, f"Feature description:\n{feature_text}", FeatureAnalysis)
    for match in WEAKENING_PATTERN.finditer(feature_text):
        sentence = match.group(0)
        if not any(sentence.lower() in w.lower() or w.lower() in sentence.lower()
                   for w in analysis.weakening_requests):
            analysis.weakening_requests.append(sentence)
    return analysis
