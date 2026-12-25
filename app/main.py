"""FastAPI entrypoint for ProjectProof."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.ai_client import AIClientError, LIVE_PROVIDER, analyze_with_ai, feedback_with_ai
from app.config import get_settings
from app.demo import DEMO_PROVIDER, analyze_demo, feedback_demo
from app.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    FeedbackRequest,
    FeedbackResponse,
    SampleReadmeResponse,
    StatusResponse,
)

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
SAMPLE_README_PATH = BASE_DIR / "sample" / "sample_readme.md"

app = FastAPI(
    title="ProjectProof",
    description="AI-powered project demo and interview practice app for students and internship applicants.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
async def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/status", response_model=StatusResponse)
async def get_status() -> StatusResponse:
    """Return runtime mode and safe provider metadata (never exposes secrets)."""
    settings = get_settings()
    if settings.live_mode_available:
        return StatusResponse(
            status="ok",
            mode="live",
            ai_configured=settings.ai_configured,
            force_demo_mode=settings.force_demo_mode,
            provider=LIVE_PROVIDER,
            model=settings.model,
        )
    return StatusResponse(
        status="ok",
        mode="demo",
        ai_configured=settings.ai_configured,
        force_demo_mode=settings.force_demo_mode,
        provider=DEMO_PROVIDER,
        model=None,
    )


@app.get("/api/sample", response_model=SampleReadmeResponse)
async def get_sample_readme() -> SampleReadmeResponse:
    """Return the bundled sample student project README for quick testing."""
    if not SAMPLE_README_PATH.exists():
        raise HTTPException(status_code=404, detail="Sample README file is missing.")
    content = SAMPLE_README_PATH.read_text(encoding="utf-8")
    return SampleReadmeResponse(
        project_name="CampusBite",
        filename=SAMPLE_README_PATH.name,
        readme=content,
    )


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_project(request: AnalyzeRequest) -> AnalyzeResponse:
    """Generate a summary, technologies list, 5 interview questions, and README checklist."""
    settings = get_settings()
    use_demo = request.use_demo or not settings.live_mode_available

    if use_demo:
        return analyze_demo(request.project_name, request.readme)

    try:
        return await analyze_with_ai(settings, request.project_name, request.readme)
    except AIClientError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.post("/api/feedback", response_model=FeedbackResponse)
async def submit_feedback(request: FeedbackRequest) -> FeedbackResponse:
    """Provide specific feedback on a student's answer to a project interview question."""
    settings = get_settings()
    use_demo = request.use_demo or not settings.live_mode_available

    if use_demo:
        return feedback_demo(
            project_name=request.project_name,
            readme=request.readme,
            question=request.question,
            answer=request.answer,
            technologies=request.technologies,
        )

    try:
        return await feedback_with_ai(
            settings=settings,
            project_name=request.project_name,
            readme=request.readme,
            question=request.question,
            answer=request.answer,
            technologies=request.technologies,
        )
    except AIClientError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
