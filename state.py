"""State contracts for Python 3.11+. Treat all inputs as immutable."""

from operator import add
from typing import Annotated, Literal, TypedDict
from uuid import uuid4

Platform = Literal["linkedin", "blog"]
MAX_REVISIONS = 3
MAX_EXTRA_SEARCHES = 1


class Brief(TypedDict):
    idea: str
    audience: str
    tone: str
    word_limits: dict[Platform, int]


class Evidence(TypedDict):
    claim: str
    url: str
    excerpt: str


class Review(TypedDict):
    version: int
    score: float
    facts_passed: bool
    approved: bool
    issues: list[str]


class EditPlan(TypedDict):
    action: Literal["research", "revise", "stop"]
    queries: list[str]
    instructions: list[str]


class Snapshot(TypedDict):
    draft: str
    review: Review
    plan: EditPlan


class ContentState(TypedDict):
    draft: str
    version: int
    review: Review | None
    plan: EditPlan | None
    extra_evidence: list[Evidence]
    extra_searches: int
    history: list[Snapshot]
    status: Literal["pending", "review", "edit", "approved", "unapproved"]


class CallMetric(TypedDict):
    call_id: str
    agent: str
    branch: Literal["shared", "linkedin", "blog"]
    latency_ms: float
    input_tokens: int | None
    output_tokens: int | None
    cost_usd: float | None


class PipelineState(TypedDict):
    experiment_id: str
    run_id: str
    brief: Brief
    valid: bool | None
    validation_feedback: str
    evidence: list[Evidence]
    linkedin: ContentState
    blog: ContentState
    metrics: Annotated[list[CallMetric], add]


def empty_content() -> ContentState:
    return {
        "draft": "",
        "version": 0,
        "review": None,
        "plan": None,
        "extra_evidence": [],
        "extra_searches": 0,
        "history": [],
        "status": "pending",
    }


def initialize(brief: Brief, experiment_id: str) -> PipelineState:
    return {
        "experiment_id": experiment_id,
        "run_id": str(uuid4()),
        "brief": brief,
        "valid": None,
        "validation_feedback": "",
        "evidence": [],
        "linkedin": empty_content(),
        "blog": empty_content(),
        "metrics": [],
    }


def writer_update(branch: ContentState, text: str) -> ContentState:
    """Called only by a writer. Version 1 is the original, versions 2–4 are revisions."""
    if not text.strip():
        raise ValueError("Empty draft")
    history = branch["history"]
    if branch["version"]:
        review, plan = branch["review"], branch["plan"]
        if (
            branch["status"] != "edit"
            or not review
            or not plan
            or plan["action"] != "revise"
            or branch["version"] > MAX_REVISIONS
        ):
            raise ValueError("Revision unavailable")
        history = history + [Snapshot(draft=branch["draft"], review=review, plan=plan)]
    return {
        **branch,
        "draft": text,
        "version": branch["version"] + 1,
        "history": history,
        "review": None,
        "plan": None,
        "status": "review",
    }


def reviewed(branch: ContentState, review: Review) -> ContentState:
    if branch["status"] != "review" or review["version"] != branch["version"]:
        raise ValueError("Review must match the active draft")
    if not 0 <= review["score"] <= 100:
        raise ValueError("Invalid score")
    if review["approved"] and review["facts_passed"] and review["score"] >= 85:
        status = "approved"
    elif branch["version"] - 1 >= MAX_REVISIONS:
        status = "unapproved"
    else:
        status = "edit"
    return {**branch, "review": review, "status": status}


def editor_route(branch: ContentState) -> str:
    plan = branch["plan"]
    if branch["status"] != "edit" or not plan:
        raise ValueError("Missing active edit plan")
    if plan["action"] == "research" and branch["extra_searches"] < MAX_EXTRA_SEARCHES:
        return "research"
    if plan["action"] == "revise" and plan["instructions"]:
        return "writer"
    return "unapproved"
