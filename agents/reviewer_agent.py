from pydantic import BaseModel, Field


class Verdict(BaseModel):
    score: int = Field(ge=0, le=100)
    facts_passed: bool
    approved: bool
    issues: list[str]


def review(api, platform, data, version):
    bad = "90%" in data["draft"]
    result = api.ask(
        "reviewer",
        platform,
        "Check every factual assertion against evidence. Mark facts_passed false for unsupported claims. "
        "Score 0-100 for accuracy, clarity, relevance, engagement, completeness and platform fit. "
        "List specific defects. Approve only at 85 or above with supported facts and no blocking issues.",
        dict(data, platform=platform),
        Verdict,
        {
            "score": 55 if bad else 90,
            "approved": not bad,
            "facts_passed": not bad,
            "issues": ["Unsupported 90% figure"] if bad else [],
        },
    )
    if len(data["draft"].split()) > data["brief"]["word_limits"][platform]:
        result["approved"] = False
        result["issues"].append("Exceeds word limit")
    return dict(result, version=version)
