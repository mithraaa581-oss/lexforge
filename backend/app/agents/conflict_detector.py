"""Conflict Detector (LLM): finds pairs of clauses that pull in different directions."""
from app import llm
from app.models import Clause, ConflictDetectorOut, FeatureAnalysis

SYSTEM = """You are a cross-jurisdictional privacy law expert. You receive a product feature analysis and
the law clauses that apply to it. Find every conflict or tension BETWEEN TWO CLAUSES that the product team must resolve to serve ALL its users
with ONE product. Different rules for the same thing across jurisdictions ARE conflicts, because the team has to
pick one design. For example:
- one law requires data to stay in a country while another allows/forces access from abroad,
- different breach notification deadlines,
- different ages of consent for children,
- a right to erasure versus a duty to retain data (e.g. mandatory log retention),
- a transfer restriction versus storing the data in another country.
Look at every pair of clauses on the same topic and every localization/transfer pair.
For each conflict return:
- topic: one of "data localization", "right to erasure", "breach notification", "children's data", or another short label.
- section_id_a / section_id_b: copied exactly from the list (two DIFFERENT clauses).
- quote_a / quote_b: the conflicting sentence or phrase COPIED CHARACTER FOR CHARACTER from that clause's text.
- explanation: 2-3 plain sentences explaining why they conflict for this feature.
- severity: "high" (cannot satisfy both without redesign), "medium" (needs careful design) or "low" (minor tension).
Only use the clauses provided. Never invent text. Return an empty list if there are no real conflicts."""


def detect(clauses: list[Clause], analysis: FeatureAnalysis, focus_section_id: str = "") -> ConflictDetectorOut:
    """Find conflicts. With focus_section_id, only return conflicts that involve that clause."""
    if len(clauses) < 2:
        return ConflictDetectorOut(conflicts=[])
    block = "\n\n".join(f"[{c.id}] {c.law} ({c.jurisdiction}) - {c.title}\n{c.text}" for c in clauses)
    prompt = f"Feature analysis:\n{analysis.model_dump_json(indent=2)}\n\nApplicable clauses:\n{block}"
    if focus_section_id:
        prompt += (f"\n\nOnly return conflicts where one of the two clauses is {focus_section_id}. "
                   f"Its text may have been amended, so read it carefully.")
    return llm.ask_json(SYSTEM, prompt, ConflictDetectorOut)
