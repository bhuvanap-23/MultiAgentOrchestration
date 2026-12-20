from pydantic import BaseModel

from agents.blog_writer import BLOG
from agents.blog_writer import STYLE as BLOG_STYLE
from agents.linkedin_writer import POST, STYLE


class Pair(BaseModel):
    linkedin: str
    blog: str


def baseline(api, brief, evidence=None):
    prompt = (
        STYLE
        + " "
        + BLOG_STYLE
        + " Respect audience, tone and both maximum lengths. Avoid unsupported claims, statistics, URLs and invented experiences."
    )
    if evidence is not None:
        prompt += " Ground all factual claims in the provided evidence."
    return api.ask(
        "baseline",
        "shared",
        prompt,
        {"brief": brief, "evidence": evidence},
        Pair,
        {"linkedin": POST, "blog": BLOG},
    )
