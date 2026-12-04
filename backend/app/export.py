"""Exports: Markdown, and a printable HTML report (the browser saves it as PDF).

The server adds the disclaimer to every export, at the top and at the bottom.
"""
import html

from app.corpus import BACKGROUND_LABEL
from app.models import DISCLAIMER, NOT_FOUND, Run


def to_markdown(run: Run) -> str:
    lines = [f"> **{DISCLAIMER}**", "", "# LexForge compliance report", "",
             f"*Run {run.id}, created {run.created_at}*", "", "## Feature", "", run.feature_text, ""]
    a = run.analysis
    if a:
        lines += ["## Feature analysis", "", a.summary, "",
                  f"- **Data types:** {', '.join(a.data_types) or '-'}",
                  f"- **Sensitive data:** {'yes' if a.sensitive_data else 'no'}",
                  f"- **Countries:** {', '.join(a.countries) or '-'}",
                  f"- **Storage locations:** {', '.join(a.storage_locations) or '-'}",
                  f"- **Focus topics:** {', '.join(a.focus_topics) or '-'}"]
        for u in a.user_categories:
            ages = f"{u.min_age if u.min_age is not None else '?'}-{u.max_age if u.max_age is not None else '?'}"
            lines.append(f"- **Users:** {u.name} (ages {ages}){' - includes children' if u.includes_children else ''}")
        lines.append("")

    lines += ["## Applicable clauses (verified verbatim)", ""]
    if run.not_found or not run.retrieved:
        lines += [f"**{NOT_FOUND}**", ""]
    for r in run.retrieved:
        lines += [f"### {r.citation.section_id} - {r.title} ({r.jurisdiction})", "",
                  f"> \"{r.citation.quote}\"", "", f"*{r.citation.law}*", "", r.why_relevant, ""]
        if r.background:
            lines += [f"*{BACKGROUND_LABEL}:* {r.background}", ""]

    lines += ["## Conflict matrix", ""]
    if not run.conflicts:
        lines += ["No verified conflicts.", ""]
    for c in run.conflicts:
        lines += [f"### {c.id} [{c.severity}] {c.topic}: {c.clause_a.section_id} vs {c.clause_b.section_id}", "",
                  f"- **{c.clause_a.section_id}:** \"{c.clause_a.quote}\"",
                  f"- **{c.clause_b.section_id}:** \"{c.clause_b.quote}\"", "", c.explanation, ""]

    s = run.solution
    if s:
        lines += ["## Compliant architecture and policy specification", "", s.summary, ""]
        for heading, items in (("Architecture", s.architecture), ("Policies", s.policies)):
            lines += [f"### {heading}", ""]
            for item in items:
                lines += [f"#### {item.title}", "", item.detail, ""]
                if item.citations:
                    lines += [f"- {c.section_id}: \"{c.quote}\"" for c in item.citations] + [""]
                else:
                    lines += [f"*Legal basis: {NOT_FOUND}*", ""]
        if s.refusals:
            lines += ["### Refused requests", ""]
            lines += [f"- **{r.request}**: {r.reason}" for r in s.refusals] + [""]

    if run.amendment_results:
        lines += ["## Simulated amendments", ""]
        for r in run.amendment_results:
            lines += [f"### {r.section_id} ({r.status})", "", f"New text: \"{r.new_text}\"", "",
                      f"Re-evaluated: {', '.join(r.affected_outputs) or 'nothing'}. "
                      f"Untouched: {', '.join(r.untouched_outputs) or 'nothing'}.", ""]

    if run.rejected:
        lines += ["## Removed by the Citation Verifier", ""]
        lines += [f"- {r.agent} cited {r.section_id}: \"{r.quote}\" ({r.reason})" for r in run.rejected] + [""]

    lines += ["---", f"**{DISCLAIMER}**", ""]
    return "\n".join(lines)


def to_html(run: Run) -> str:
    """A printable page. Content is escaped; the browser's print dialog saves it as PDF."""
    body = html.escape(to_markdown(run))
    banner = html.escape(DISCLAIMER)
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>LexForge report {html.escape(run.id)}</title>
<style>
 body {{ font-family: Georgia, serif; max-width: 800px; margin: 2rem auto; padding: 0 1rem; color: #111; }}
 .disclaimer {{ background: #fef3c7; border: 1px solid #d97706; padding: .6rem 1rem; font-weight: bold; }}
 pre {{ white-space: pre-wrap; font-family: inherit; line-height: 1.5; }}
 @media print {{ .noprint {{ display: none; }} }}
</style></head>
<body>
<div class="disclaimer">{banner}</div>
<p class="noprint"><button onclick="window.print()">Save as PDF / Print</button></p>
<pre>{body}</pre>
<div class="disclaimer">{banner}</div>
</body></html>"""
