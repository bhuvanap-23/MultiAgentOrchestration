from typing import Literal

from pydantic import BaseModel


class Plan(BaseModel):
    action: Literal["research", "revise", "stop"]
    queries: list[str]
    instructions: list[str]


def edit(api, platform, data):
    more = data["can_search"]
    return api.ask(
        "editor",
        platform,
        "Plan corrections without writing the draft. If evidence is missing and can_search, request "
        "one targeted research query. Otherwise give specific revision instructions, removing unsupported "
        "claims. Stop only if no responsible revision is possible.",
        dict(data, platform=platform),
        Plan,
        {
            "action": "research" if more else "revise",
            "queries": ["Does automation cut testing time by 90%?"] if more else [],
            "instructions": []
            if more
            else ["Remove unsupported figure and include an example."],
        },
    )
