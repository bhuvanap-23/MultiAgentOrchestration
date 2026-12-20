"""Offline state demonstration. All content and metrics are fixtures."""

from langgraph.graph import END, START, StateGraph

from state import PipelineState, initialize, writer_update


def fixture_writer(platform):
    def write(state):
        branch = writer_update(state[platform], f"Sample {platform} draft")
        metric = {
            "call_id": platform,
            "agent": f"{platform}_writer",
            "branch": platform,
            "latency_ms": 0.0,
            "input_tokens": None,
            "output_tokens": None,
            "cost_usd": None,
        }
        return {platform: branch, "metrics": [metric]}

    return write


def run():
    graph = StateGraph(PipelineState)
    graph.add_node("research", lambda s: {"valid": True, "evidence": []})
    graph.add_edge(START, "research")
    for name in ("linkedin", "blog"):
        graph.add_node(name + "_writer", fixture_writer(name))
        graph.add_edge("research", name + "_writer")
        graph.add_edge(name + "_writer", END)
    brief = {
        "idea": "AI for software testing",
        "audience": "Developers",
        "tone": "Practical",
        "word_limits": {"linkedin": 200, "blog": 1200},
    }
    return graph.compile().invoke(initialize(brief, "example"))


if __name__ == "__main__":
    from pprint import pprint

    pprint(run())
