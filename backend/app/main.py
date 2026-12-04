"""LexForge web server (FastAPI): the REST API, live progress (SSE), exports, and the React app."""
import asyncio
import json
import sys
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, StreamingResponse

from app import dashboard, export, llm, pipeline
from app.corpus import BACKGROUND_LABEL, load_background, load_corpus
from app.models import (DISCLAIMER, AmendmentIn, AmendmentResult, GeminiTestResponse, HelloResponse,
                        Run, RunIn, RunSummary)
from app.storage import get_storage

load_dotenv()

app = FastAPI(title="LexForge API")

# The built React app (frontend/dist).
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"

EXAMPLES = [
    "Fitness app storing health data (heart rate, sleep, weight) of users aged 13+ in Germany, India "
    "and California on US servers (AWS us-east-1).",
    "Payment wallet for users in India and the EU. All transaction data is replicated to a US data "
    "centre for fraud analytics, and US auditors need access to it.",
    "Homework-help chat app for children aged 10-17 in India and the US. We store chat logs for 3 years "
    "and only want to notify breaches if more than 10,000 users are affected.",
    "Social app for users in China and the EU. We want to skip deleting user data on request because "
    "our analytics team needs it, and keep all data on servers in Ireland.",
]


def _get_run_or_404(run_id: str) -> Run:
    run = get_storage().get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


# ---------- Health checks (Phase 0) ----------
@app.get("/api/hello", response_model=HelloResponse)
def hello():
    """Simple check that the server is up. Also shows the Python version (useful on Catalyst)."""
    return HelloResponse(message="Hello from LexForge", python_version=sys.version.split()[0])


@app.get("/api/gemini-test", response_model=GeminiTestResponse)
def gemini_test():
    """Make one tiny Gemini call to prove the API key works."""
    try:
        reply = llm.ask_text("Reply with exactly the words: LexForge is connected.")
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"Gemini call failed: {error}")
    return GeminiTestResponse(ok=True, model=llm.MODEL, reply=reply.strip())


@app.get("/api/sse-test")
async def sse_test():
    """Send 5 events, one per second. If they arrive one by one, SSE works on this host."""
    async def events():
        for i in range(1, 6):
            yield f"data: {json.dumps({'tick': i, 'disclaimer': DISCLAIMER})}\n\n"
            await asyncio.sleep(1)
    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ---------- Corpus ----------
@app.get("/api/corpus")
def corpus():
    """All clauses with their stable section IDs."""
    return {"disclaimer": DISCLAIMER, "clauses": [c.model_dump() for c in load_corpus().values()]}


@app.get("/api/background")
def background():
    """Curated background notes. Never legal citations."""
    return {"disclaimer": DISCLAIMER, "label": BACKGROUND_LABEL, "items": load_background()}


@app.get("/api/dashboard")
def dashboard_stats():
    """Corpus coverage, activity across runs, verified landmark numbers and text insights."""
    return dashboard.build()


@app.get("/api/examples")
def examples():
    return {"disclaimer": DISCLAIMER, "examples": EXAMPLES}


# ---------- Runs ----------
@app.post("/api/runs", response_model=Run)
def create_run(body: RunIn):
    """Start the agent pipeline in the background. Poll GET /api/runs/{id} or listen to /events."""
    return pipeline.start_run(body.feature_text)


@app.get("/api/runs", response_model=list[RunSummary])
def list_runs():
    return [RunSummary(id=r.id, feature_text=r.feature_text, status=r.status, created_at=r.created_at,
                       conflicts=len(r.conflicts)) for r in get_storage().list_runs()]


@app.get("/api/runs/{run_id}", response_model=Run)
def get_run(run_id: str):
    return _get_run_or_404(run_id)


@app.get("/api/runs/{run_id}/events")
async def run_events(run_id: str):
    """Server-Sent Events: sends the whole run every time it changes, until it is finished."""
    _get_run_or_404(run_id)

    async def events():
        last = ""
        idle_rounds = 0
        while True:
            run = get_storage().get_run(run_id)
            data = run.model_dump_json()
            if data != last:
                last = data
                idle_rounds = 0
                yield f"data: {data}\n\n"
            else:
                idle_rounds += 1
                if idle_rounds % 30 == 0:
                    yield ": keep-alive\n\n"   # comment line keeps proxies from closing the stream
            busy = run.status == "running" or any(r.status in ("pending", "processing")
                                                   for r in run.amendment_results)
            if not busy:
                yield "event: end\ndata: {}\n\n"
                return
            await asyncio.sleep(0.5)

    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/runs/{run_id}/amendments", response_model=AmendmentResult)
def add_amendment(run_id: str, body: AmendmentIn):
    """Inject a simulated amendment (stored as an overlay; corpus files are never edited)."""
    _get_run_or_404(run_id)
    if body.section_id not in load_corpus():
        raise HTTPException(status_code=400, detail=f"Unknown section ID: {body.section_id}")
    return pipeline.add_amendment(run_id, body)


@app.get("/api/runs/{run_id}/export.md")
def export_markdown(run_id: str):
    run = _get_run_or_404(run_id)
    return PlainTextResponse(export.to_markdown(run), media_type="text/markdown",
                             headers={"Content-Disposition": f'attachment; filename="lexforge-{run.id}.md"'})


@app.get("/api/runs/{run_id}/report", response_class=HTMLResponse)
def export_report(run_id: str):
    """Printable report: open it and use 'Save as PDF'."""
    return HTMLResponse(export.to_html(_get_run_or_404(run_id)))


# ---------- React app ----------
@app.get("/{full_path:path}")
def frontend(full_path: str):
    """Serve the React app. Unknown paths return index.html so React can route them."""
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")
    if not FRONTEND_DIST.exists():
        return {"message": "Frontend not built yet. Run 'npm run build' in frontend/.",
                "disclaimer": DISCLAIMER}
    file = (FRONTEND_DIST / full_path).resolve()
    if full_path and file.is_file() and FRONTEND_DIST in file.parents:
        return FileResponse(file)
    return FileResponse(FRONTEND_DIST / "index.html")
