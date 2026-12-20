from langgraph.graph import END

from state import editor_route


def after_research(state):
    return ["linkedin_flow", "blog_flow"] if state["valid"] else END


def after_review(state):
    return "editor" if state["content"]["status"] == "edit" else END


def after_editor(state):
    return editor_route(state["content"])
