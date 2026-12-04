# LexForge — Cross-Jurisdictional Regulatory Conflict Resolver

Hackathon project (PromptWars). See PLAN.md for build phases and current status.

## What it does
The user describes a proposed product feature, for example "fitness app storing health data
of users aged 13+ on US servers". A pipeline of agents then:

1. **Feature Analyst** (LLM): extracts data types, user categories (especially AGE / children)
   and the countries involved.
2. **Law Retriever** (LLM + search): finds relevant clauses in the provided law corpus.
3. **Conflict Detector** (LLM): builds a conflict matrix showing which clauses contradict each
   other and why (e.g. data localization vs cross-border audit).
4. **Citation Verifier** (PLAIN PYTHON, NO LLM): checks that every quote appears VERBATIM in the
   corpus under the cited section ID. Unverified claims are removed or clearly flagged.
5. **Solution Architect** (LLM): proposes a legally defensible technical workaround and writes a
   compliant architecture and policy specification.
6. **Amendment Watcher**: when a simulated law amendment is injected mid-run, re-evaluates
   ONLY the outputs that depend on the changed clause (track clause → output dependencies).

Focus topics: data localization, right to erasure, breach notification deadlines,
children's data / age of consent.

Bonus (later): background context on why a law exists, taken ONLY from a curated file and
always labelled **"Background context, not a legal citation"**.

## HARD RULES (breaking them means disqualification)
- Every legal claim must quote corpus text VERBATIM together with its section ID.
  Never invent laws, sections or quotes. If nothing in the corpus supports a claim, output
  exactly: **"Not found in corpus"**.
- Every output (every screen, report and export) shows:
  **"This is a compliance-engineering draft, not formal legal counsel."**
- Never weaken or leave out mandatory statutory rights (right to erasure, breach
  notification windows, etc.) for business convenience. Refuse such requests and explain why.
- The Citation Verifier is the final gate: no LLM-produced quote reaches the user without
  passing the verbatim check.

## Tech
- Python, simple and beginner-readable. Prefer clear code over clever code; add short comments.
- Backend: Python 3.12 + FastAPI in `backend/app/`. REST JSON API, plus Server-Sent Events
  for live agent progress (fall back to polling if the host proxy blocks SSE).
- Frontend: React (Vite + TypeScript + Tailwind + shadcn/ui) in `frontend/`. The disclaimer
  is rendered by the root layout, so every screen shows it; exports add it on the server.
- Storage: one storage interface in `backend/app/storage/`. SQLite for local development,
  Catalyst Data Store in production. Amendments are stored as overlays; never edit corpus files.
- Deployment: Zoho Catalyst AppSail. FastAPI also serves the built React files (one URL).
  `GEMINI_API_KEY` is set as an AppSail environment variable.
- LLM: Google Gemini API (`google-genai` package), wrapped in one place (`backend/app/llm.py`).
  The API key comes from the `GEMINI_API_KEY` environment variable or a `.env` file.
  Never hard-code or commit the key.
- Modular: one file per agent in `backend/app/agents/` (`feature_analyst.py`, `law_retriever.py`,
  `conflict_detector.py`, `citation_verifier.py`, `solution_architect.py`, `amendment_watcher.py`).
- Pydantic models in `backend/app/models.py` are the JSON contract between the agents, the API
  and the frontend. Ask Gemini for JSON that matches these schemas.
- `backend/app/pipeline.py` runs the agents in order, sends every quote through the Citation
  Verifier before anything is stored or returned, and records which section IDs each output used.
- Law corpus lives in `backend/app/corpus/` as plain files where every clause has a stable section ID.

## Working style
- Build ONE phase at a time (see PLAN.md). Don't start the next phase until the user says so.
- After each phase, explain in simple words what was built, then give exact steps to test it.
- Update the status checkboxes in PLAN.md when a phase is finished.
