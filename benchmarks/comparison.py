from functools import partial
from time import perf_counter

from benchmarks.baseline import baseline
from benchmarks.evaluator import evaluate
from provider import Provider


def measure(api, fn):
    start = perf_counter()
    try:
        result = fn()
        return {"result": result, "metrics": api.meter.summary(perf_counter() - start)}
    except Exception as exc:  # noqa: BLE001
        return {
            "error": type(exc).__name__,
            "metrics": api.meter.summary(perf_counter() - start),
        }


def compare(report, offline):
    state = report["pipeline"]["result"]
    brief = state["brief"]
    for label, context in [
        ("single", None),
        ("single_with_evidence", state["evidence"]),
    ]:
        api = Provider(offline)
        report[label] = measure(api, partial(baseline, api, brief, context))
    judge = Provider(offline)

    def grade():
        results = {}
        for p in ("blog", "linkedin"):
            candidates = {
                k: report[k]["result"][p]
                for k in ("single", "single_with_evidence")
                if "result" in report[k]
            }
            if state[p]["status"] == "approved":
                candidates["pipeline"] = state[p]["draft"]
            results[p] = evaluate(
                judge,
                brief,
                state["evidence"] + state[p]["extra_evidence"],
                candidates,
                p,
            )
        return results

    report["evaluation"] = measure(judge, grade)
    if offline:
        return
    report["differences"] = {}
    for label in ("single", "single_with_evidence"):
        if "error" in report[label]:
            continue
        diff = {}
        for key in ("total_tokens", "cost_usd", "wall_ms"):
            a, b = report[label]["metrics"][key], report["pipeline"]["metrics"][key]
            diff[key + "_ratio"] = round(b / a, 3) if a and b is not None else None
        for p, scores in report["evaluation"].get("result", {}).items():
            if "pipeline" in scores and label in scores:
                diff[p + "_point_change"] = round(
                    scores["pipeline"]["weighted"] - scores[label]["weighted"], 2
                )
        report["differences"][label] = diff
