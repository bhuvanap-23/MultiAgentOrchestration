from urllib.parse import urlparse

from pydantic import BaseModel


class Finding(BaseModel):
    source_index: int
    claim: str


class Research(BaseModel):
    valid: bool
    feedback: str
    findings: list[Finding]


def research(api, brief, branch="shared", queries=None):
    query = " ".join(queries or [brief["idea"]]).strip()
    if not query:
        return False, "Provide a specific idea or question.", []
    sources = api.search(query, branch)
    if not sources:
        return False, "Search returned no evidence.", []
    result = api.ask(
        "research",
        branch,
        "Assess the supplied question for relevance to the audience and support. Prefer primary sources. "
        "For follow-up queries investigate only the missing claims. Return only findings directly supported "
        "by the snippets, using zero-based source_index. Give actionable feedback if invalid.",
        {"brief": brief, "question": query, "sources": sources},
        Research,
        {
            "valid": True,
            "feedback": "Fixture",
            "findings": [{"source_index": 0, "claim": "Tests can be run with tools."}],
        },
    )
    evidence = []
    for item in result["findings"]:
        i = item["source_index"]
        if 0 <= i < len(sources) and urlparse(sources[i]["url"]).hostname:
            evidence.append(
                {
                    "claim": item["claim"],
                    "url": sources[i]["url"],
                    "excerpt": sources[i]["excerpt"],
                }
            )
    valid = result["valid"] and bool(evidence)
    return (
        valid,
        result["feedback"] if evidence else "No supported findings.",
        evidence if valid else [],
    )
