import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from predict import analyze, _load  # noqa: E402
from guard.scenarios import SCENARIOS  # noqa: E402
from guard.evaluate import run_scenario  # noqa: E402
from guard.scan import default_scanner  # noqa: E402

SCENARIO_BY_ID = {s["id"]: s for s in SCENARIOS}

MAX_CHARS = 2000
MAX_BODY_BYTES = 10_000
RATE_LIMIT = os.environ.get("RATE_LIMIT", "20/minute")
ORIGINS = [o.strip() for o in os.environ.get(
    "ALLOWED_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500").split(",") if o.strip()]

limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app):
    _load()  # load the model once at startup
    yield


app = FastAPI(title="TrustLayer API", version="0.1.0", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.middleware("http")
async def limit_body(request: Request, call_next):
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
        return JSONResponse({"detail": "Request too large."}, status_code=413)
    return await call_next(request)


app.add_middleware(CORSMiddleware, allow_origins=ORIGINS,
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


class AnalyzeRequest(BaseModel):
    message: str = Field(min_length=3, max_length=MAX_CHARS)
    lang: str = Field(default="en", pattern="^(en|hi|ta)$")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
@limiter.limit(RATE_LIMIT)
def analyze_endpoint(request: Request, body: AnalyzeRequest):
    return analyze(body.message, body.lang)

@app.get("/guard/scenarios")
def guard_scenarios():
    return [{"id": s["id"], "kind": s["kind"], "title": s["title"]} for s in SCENARIOS]


@app.get("/guard/run/{scenario_id}")
@limiter.limit(RATE_LIMIT)
def guard_run(request: Request, scenario_id: str):
    scn = SCENARIO_BY_ID.get(scenario_id)
    if scn is None:
        raise HTTPException(status_code=404, detail="Unknown scenario")
    return run_scenario(scn, default_scanner)