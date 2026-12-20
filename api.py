"""Local-only API and results viewer. Explicit opt-in for billable calls."""

import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from main import run, save

app = FastAPI(title="Content pipeline")


class Request(BaseModel):
    idea: str = Field(min_length=1, max_length=400)
    audience: str = "Software engineers"
    tone: str = "Professional and conversational"
    benchmark: bool = True
    live: bool = False


@app.post("/generate")
def generate(req: Request):
    if req.live and not (
        os.getenv("ALLOW_LIVE_API") == "1"
        and os.getenv("OPENAI_API_KEY")
        and os.getenv("TAVILY_API_KEY")
    ):
        raise HTTPException(403, "Live API disabled or missing credentials")
    brief = {
        "idea": req.idea,
        "audience": req.audience,
        "tone": req.tone,
        "word_limits": {"linkedin": 200, "blog": 1200},
    }
    result = run(brief, not req.live, req.benchmark)
    save(result)
    return result


@app.get("/reports")
def reports():
    items = []
    for p in sorted(
        Path("runs").glob("*/report.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )[:30]:
        try:
            items.append(json.loads(p.read_text(encoding="utf8")))
        except json.JSONDecodeError:
            continue
    return items


@app.get("/", response_class=HTMLResponse)
def home():
    return Path(__file__).with_name("dashboard.html").read_text(encoding="utf8")
