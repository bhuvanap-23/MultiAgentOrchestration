from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from agents.blog_writer import blog_writer
from agents.editor_agent import edit
from agents.linkedin_writer import linkedin_writer
from agents.research_agent import research
from agents.reviewer_agent import review
from routing import after_editor, after_research, after_review
from state import (
    MAX_EXTRA_SEARCHES,
    Brief,
    ContentState,
    Evidence,
    PipelineState,
    reviewed,
    writer_update,
)


class Branch(TypedDict):
    brief: Brief
    evidence: list[Evidence]
    content: ContentState


def build_branch(api, platform, write):
    def context(s):
        return {
            "brief": s["brief"],
            "evidence": s["evidence"] + s["content"]["extra_evidence"],
        }

    def writer(s):
        b = s["content"]
        data = dict(
            context(s), previous=b["draft"], plan=b["plan"], feedback=b["review"]
        )
        return {"content": writer_update(b, write(api, data))}

    def reviewer(s):
        b = s["content"]
        verdict = review(
            api, platform, dict(context(s), draft=b["draft"]), b["version"]
        )
        return {"content": reviewed(b, verdict)}

    def editor(s):
        b = s["content"]
        plan = edit(
            api,
            platform,
            dict(
                context(s),
                draft=b["draft"],
                review=b["review"],
                prior_plan=b["plan"],
                can_search=b["extra_searches"] < MAX_EXTRA_SEARCHES,
            ),
        )
        return {"content": dict(b, plan=plan)}

    def extra(s):
        b = s["content"]
        _, _, new = research(api, s["brief"], platform, b["plan"]["queries"] or [""])
        return {
            "content": dict(
                b,
                extra_evidence=b["extra_evidence"] + new,
                extra_searches=b["extra_searches"] + 1,
            )
        }

    g = StateGraph(Branch)
    for node in (writer, reviewer, editor):
        g.add_node(node.__name__, node)
    g.add_node("research", extra)
    g.add_node(
        "unapproved", lambda s: {"content": dict(s["content"], status="unapproved")}
    )
    g.add_edge(START, "writer")
    g.add_edge("writer", "reviewer")
    g.add_conditional_edges("reviewer", after_review)
    g.add_conditional_edges("editor", after_editor)
    g.add_edge("research", "editor")
    g.add_edge("unapproved", END)
    return g.compile()


def build_graph(api):
    # Each invocation owns its provider and meter. Return only new events for this branch.
    def initial(s):
        valid, msg, evidence = research(api, s["brief"])
        return {
            "valid": valid,
            "validation_feedback": msg,
            "evidence": evidence,
            "metrics": list(api.meter.events),
        }

    def wrap(platform, write):
        sub = build_branch(api, platform, write)

        def invoke(s):
            result = sub.invoke(
                {"brief": s["brief"], "evidence": s["evidence"], "content": s[platform]}
            )
            with api.meter.lock:
                events = [e for e in api.meter.events if e["branch"] == platform]
            return {platform: result["content"], "metrics": events}

        return invoke

    g = StateGraph(PipelineState)
    g.add_node("initial", initial)
    g.add_edge(START, "initial")
    g.add_conditional_edges("initial", after_research)
    for name, fn in [("linkedin", linkedin_writer), ("blog", blog_writer)]:
        g.add_node(name + "_flow", wrap(name, fn))
        g.add_edge(name + "_flow", END)
    return g.compile()
