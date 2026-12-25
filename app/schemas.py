"""Pydantic request and response schemas for ProjectProof."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

ModeType = Literal["live", "demo"]
RatingType = Literal["strong", "good", "needs_work"]

MAX_PROJECT_NAME_LENGTH = 120
MAX_README_LENGTH = 100_000
MIN_README_LENGTH = 20
MAX_ANSWER_LENGTH = 5_000
MIN_ANSWER_LENGTH = 5


class StatusResponse(BaseModel):
    status: str = "ok"
    mode: ModeType
    ai_configured: bool
    force_demo_mode: bool
    provider: str
    model: str | None = None


class SampleReadmeResponse(BaseModel):
    project_name: str
    filename: str
    readme: str


class AnalyzeRequest(BaseModel):
    project_name: str = Field(..., max_length=MAX_PROJECT_NAME_LENGTH)
    readme: str = Field(..., max_length=MAX_README_LENGTH)
    use_demo: bool = False

    @field_validator("project_name")
    @classmethod
    def validate_project_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Please enter a project name.")
        return cleaned

    @field_validator("readme")
    @classmethod
    def validate_readme(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < MIN_README_LENGTH:
            raise ValueError(
                f"README content is too short (minimum {MIN_README_LENGTH} characters). "
                "Paste your README or upload a .md file."
            )
        return cleaned


class InterviewQuestion(BaseModel):
    id: int = Field(..., ge=1, le=5)
    focus: str = Field(..., min_length=1, max_length=60)
    question: str = Field(..., min_length=5, max_length=500)


class ChecklistItem(BaseModel):
    key: str
    label: str
    present: bool
    evidence: str
    suggestion: str


class ChecklistResult(BaseModel):
    items: list[ChecklistItem]
    present_count: int
    missing_count: int
    total_count: int


class AnalyzeResponse(BaseModel):
    project_name: str
    mode: ModeType
    provider: str
    model: str | None = None
    notice: str | None = None
    summary: str
    technologies: list[str]
    questions: list[InterviewQuestion]
    checklist: ChecklistResult


class FeedbackRequest(BaseModel):
    project_name: str = Field(..., max_length=MAX_PROJECT_NAME_LENGTH)
    readme: str = Field(..., max_length=MAX_README_LENGTH)
    question: str = Field(..., min_length=5, max_length=500)
    answer: str = Field(..., max_length=MAX_ANSWER_LENGTH)
    technologies: list[str] = Field(default_factory=list, max_length=30)
    use_demo: bool = False

    @field_validator("project_name", "question")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field cannot be empty.")
        return cleaned

    @field_validator("readme")
    @classmethod
    def strip_readme(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("README content is required to ground feedback.")
        return cleaned

    @field_validator("answer")
    @classmethod
    def validate_answer(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < MIN_ANSWER_LENGTH:
            raise ValueError(
                f"Please write a slightly longer answer (at least {MIN_ANSWER_LENGTH} characters)."
            )
        return cleaned


class FeedbackResponse(BaseModel):
    mode: ModeType
    provider: str
    model: str | None = None
    notice: str | None = None
    rating: RatingType
    strengths: list[str]
    gaps: list[str]
    suggestion: str
    follow_up_question: str | None = None
