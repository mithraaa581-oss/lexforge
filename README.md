# LexForge: Cross-Jurisdictional Regulatory Conflict Resolver

> **This is a compliance-engineering draft, not formal legal counsel.**

Describe a product feature. Six agents analyse it, quote the relevant law clauses **verbatim**,
build a conflict matrix, propose a compliant architecture, and re-evaluate only the affected
outputs when you inject a simulated law amendment.

## Run locally
```
cd backend
..\.venv\Scripts\python.exe run.py
```
Open http://localhost:8000. Requires `GEMINI_API_KEY` in `.env` (see `.env.example`).

Frontend development (hot reload): `cd frontend; npm run dev` and open http://localhost:5173.
After changing the frontend, run `npm run build` so the server on port 8000 serves the new version.

## Tests
```
cd backend
..\.venv\Scripts\python.exe -m pytest
```

## Deploy to Zoho Catalyst AppSail
1. `npm install -g zcatalyst-cli`, then `catalyst login`
2. Build the deploy folder (match the Python version of the stack you pick in step 3):
   `powershell -ExecutionPolicy Bypass -File scripts\build_appsail.ps1 -PythonVersion 3.11`
3. In the `lexforge` folder: `catalyst init`, choose your project and **AppSail**.
   Build path: `appsail_build` · Stack: Python 3.11 (or newest offered) · Startup command: `python3 backend/run.py`
4. `catalyst deploy`
5. In the Catalyst console, open the AppSail app, add environment variables
   `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-3.5-flash-lite`, then restart. Open the URL it shows.

## Layout
- `backend/app/agents/`: one file per agent; `citation_verifier.py` is plain Python (no LLM)
- `backend/app/corpus/laws.json`: the law corpus (stable section IDs); `background.json`: curated notes
- `backend/app/pipeline.py`: runs the agents, verifier gate, dependency tracking, amendments
- `frontend/src/`: React app; `components/Layout.tsx` shows the disclaimer on every screen
