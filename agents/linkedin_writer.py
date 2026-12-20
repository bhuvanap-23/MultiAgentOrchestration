from pydantic import BaseModel


class Draft(BaseModel):
    text: str


POST = "What should a test check? A tool can run the test, but a developer still needs to check what it covers."
STYLE = (
    "Write a LinkedIn post with a clear hook, practical example and closing question."
)


def linkedin_writer(api, data):
    fixture = POST if data["previous"] else "Automation cuts testing time by 90%."
    return compose(api, data, "linkedin", STYLE, fixture)


def compose(api, data, platform, style, fixture):
    result = api.ask(
        platform + "_writer",
        platform,
        style
        + " Respect tone, audience and platform word limit. Only use supplied evidence for factual claims. "
        "Avoid invented experiences. Return the full updated draft following editorial instructions, "
        "without external URLs. Sources are attached separately.",
        data,
        Draft,
        {"text": fixture},
    )
    return result["text"]
