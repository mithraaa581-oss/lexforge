# LexForge Build Plan

Build one phase at a time. After each phase: explain what was built, show how to test it, then wait.

Stack: FastAPI (Python 3.12) backend + React (Vite, TypeScript, Tailwind, shadcn/ui) frontend,
SQLite locally / Catalyst Data Store in production, deployed on Zoho Catalyst AppSail.

**Prerequisites:** Python 3.12, Node.js 20 LTS, a Gemini API key, a Zoho Catalyst account and
the Catalyst CLI (`npm install -g zcatalyst-cli`).

- [ ] **Phase 0: Setup.** Folder structure (`backend/`, `frontend/`), Python venv,
      `requirements.txt`, `.env.example`, `.gitignore`, FastAPI "hello" endpoint plus a Gemini
      test call, React skeleton whose layout shows the disclaimer, and a **Catalyst hello-world
      deploy**. Use the deploy to check the Python version, the start command / port, whether SSE
      works, and Data Store access.
      - Status: everything works locally. Still to do: the Catalyst hello-world deploy (user runs it).
- [x] **Phase 1: Law corpus.** Small curated corpus files with stable section IDs covering
      data localization, right to erasure, breach notification and children's data. Add a loader
      and `GET /api/corpus`.
- [x] **Phase 2: Citation Verifier.** Plain-Python verbatim quote checker with pytest tests
      (exact match, tampered quote, wrong section ID). It is built early because every later
      agent depends on it.
- [x] **Phase 3: Feature Analyst.** Feature text → Pydantic/JSON (data types, user
      categories/ages, countries).
- [x] **Phase 4: Law Retriever.** Analysis → relevant clauses, quoted verbatim with section IDs
      and checked by the verifier.
- [x] **Phase 5: Conflict Detector.** Builds the conflict matrix (clause vs clause, with reasons);
      every quote is verified.
- [x] **Phase 6: Solution Architect.** Compliant architecture and policy spec. Refuses requests
      to weaken statutory rights.
- [x] **Phase 7: Pipeline + storage + API.** `pipeline.py` (verifier gate, clause → output
      dependency tracking), SQLite storage, `POST /api/runs`, `GET /api/runs/{id}`, and SSE progress.
- [x] **Phase 8: Frontend.** Analysis form, live pipeline view, conflict matrix, spec view,
      run history, and export (PDF/Markdown) with the disclaimer.
- [x] **Phase 9: Amendment Watcher.** Inject a simulated amendment (stored as an overlay), re-run
      only the outputs that depend on the changed clause, and highlight the diff in the UI.
- [ ] **Phase 10: Production deploy.** Catalyst Data Store adapter, built frontend served by
      FastAPI, full deploy to AppSail, end-to-end check on the live URL.
      - Status: FastAPI serves the built frontend and `scripts/build_appsail.ps1` builds the deploy folder.
        Not done: Catalyst Data Store adapter (SQLite in /tmp is used on AppSail, so data resets on restart),
        and the live deploy itself.
- [x] **Phase 11 (bonus): Background context.** Read from a curated file only, labelled
      "Background context, not a legal citation".
- [ ] **Phase 12: Polish and demo.** Example inputs, error handling, README, demo script.
      - Status: examples, error handling and README done. Demo script still to do.
