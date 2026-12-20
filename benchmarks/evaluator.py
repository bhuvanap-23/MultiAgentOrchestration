from random import SystemRandom
from typing import Annotated

from pydantic import BaseModel, Field

Score = Annotated[int, Field(ge=0, le=100)]
WEIGHTS = {
    "accuracy": 25,
    "relevance": 20,
    "clarity": 15,
    "engagement": 15,
    "originality": 10,
    "completeness": 10,
    "platform_fit": 5,
}


class Grade(BaseModel):
    accuracy: Score
    relevance: Score
    clarity: Score
    engagement: Score
    originality: Score
    completeness: Score
    platform_fit: Score
    explanation: str


def evaluate(api, brief, evidence, candidates, platform):
    entries = list(candidates.items())
    SystemRandom().shuffle(entries)
    scores = {}
    for label, text in entries:
        # No workflow identifiers, reviewer feedback or agent scores go to the judge.
        grade = api.ask(
            "judge",
            platform,
            "Score this anonymous draft independently on each dimension from 0 to 100. Use only "
            "the supplied evidence to assess factual support. Penalize unsupported assertions, "
            "weak or generic writing, missed requirements and length violations. Explain briefly.",
            {"brief": brief, "platform": platform, "evidence": evidence, "draft": text},
            Grade,
            dict.fromkeys(WEIGHTS, 80) | {"explanation": "Fixed demonstration value"},
        )
        grade["weighted"] = round(
            sum(grade[k] * v for k, v in WEIGHTS.items()) / 100, 2
        )
        grade["words"] = len(text.split())
        grade["within_limit"] = grade["words"] <= brief["word_limits"][platform]
        scores[label] = grade
    return scores
