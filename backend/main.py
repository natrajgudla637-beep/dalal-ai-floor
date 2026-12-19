"""
Dalal AI Floor — FastAPI Backend for Multi-Agent Autonomous Indian Hedge Fund.
"""
from __future__ import annotations

import io
import json
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from agents.llm_client import resolve_llm_runtime
from agents.orchestrator import run_adversarial_floor_stream
from config import INDIA_UNIVERSE
from data.india_market import fetch_india_macro_snapshot
from learning.scorecard import (
    get_scorecard_state,
    init_db,
    reset_learning_state,
    resolve_prediction,
)

app = FastAPI(
    title="Dalal AI Floor — Autonomous Hedge Fund",
    description="Multi-Agent Adversarial AI Investment Floor for Indian Equities (NSE/BSE)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    init_db()


class AnalyzeRequest(BaseModel):
    ticker: str = Field(..., min_length=1, max_length=32)
    horizon_months: int = Field(default=12, ge=3, le=36)
    capital_lakhs: float = Field(default=50.0, gt=0, le=100000)
    uploaded_notes: str = Field(default="")
    llm_provider: Optional[str] = Field(default="auto")
    api_key: Optional[str] = Field(default="")


class ResolvePredictionRequest(BaseModel):
    outcome_price: Optional[float] = Field(default=None, gt=0)


@app.get("/api/health")
def health() -> dict:
    rt = resolve_llm_runtime()
    return {
        "status": "ok",
        "market": "India (NSE/BSE)",
        "llm_mode": rt["mode"],
        "llm_provider": rt["provider"],
        "llm_model": rt["model"],
    }


@app.get("/api/universe")
def get_universe() -> dict:
    rt = resolve_llm_runtime()
    return {
        "universe": INDIA_UNIVERSE,
        "runtime": {
            "mode": rt["mode"],
            "provider": rt["provider"],
            "model": rt["model"],
            "has_env_key": rt["mode"] == "llm",
        },
    }


@app.get("/api/macro")
def get_macro() -> dict:
    return fetch_india_macro_snapshot()


@app.post("/api/analyze/stream")
async def analyze_stream(req: AnalyzeRequest) -> StreamingResponse:
    async def event_generator():
        async for payload in run_adversarial_floor_stream(
            ticker=req.ticker,
            horizon_months=req.horizon_months,
            capital_lakhs=req.capital_lakhs,
            uploaded_notes=req.uploaded_notes,
            llm_provider=req.llm_provider,
            api_key=req.api_key,
        ):
            yield f"data: {json.dumps(payload, default=str)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/parse-report")
async def parse_report(file: UploadFile = File(...)) -> dict:
    """Extract text from an uploaded Annual Report / Concall / Footnote PDF or TXT file."""
    raw = await file.read()
    filename = (file.filename or "report.txt").lower()
    text = ""
    if filename.endswith(".pdf"):
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(raw))
            chunks = []
            for page in reader.pages[:25]:
                chunks.append(page.extract_text() or "")
            text = "\n".join(chunks)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Failed to parse PDF: {exc}")
    else:
        text = raw.decode("utf-8", errors="ignore")

    cleaned = " ".join(text.split())[:15000]
    return {
        "filename": file.filename,
        "chars_extracted": len(cleaned),
        "text": cleaned,
    }


@app.get("/api/scorecard")
def scorecard() -> dict:
    return get_scorecard_state()


@app.post("/api/scorecard/resolve/{prediction_id}")
def resolve_pred(prediction_id: int, req: ResolvePredictionRequest) -> dict:
    try:
        result = resolve_prediction(prediction_id, outcome_price=req.outcome_price)
        return {"resolution": result, "scorecard": get_scorecard_state()}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/scorecard/reset")
def reset_scorecard() -> dict:
    return reset_learning_state()
