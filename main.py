import argparse
import json
from pathlib import Path
from uuid import uuid4

from benchmarks.comparison import compare, measure
from config import MODEL, require_keys
from graph import build_graph
from provider import Provider
from state import initialize


def run(brief, offline=True, benchmark=False):
    if not offline:
        require_keys()
    api = Provider(offline)
    initial = initialize(brief, str(uuid4()))
    graph = build_graph(api)
    report = {
        "mode": "fixtures" if offline else "live",
        "model": None if offline else MODEL,
        "experiment_id": initial["experiment_id"],
        "run_id": initial["run_id"],
        "brief": brief,
        "pipeline": measure(api, lambda: graph.invoke(initial)),
    }
    state = report["pipeline"].get("result")
    if not state:
        report["status"] = "failed"
    elif not state["valid"]:
        report["status"] = "invalid"
    else:
        report["outputs"] = {
            p: state[p]["draft"]
            for p in ("linkedin", "blog")
            if state[p]["status"] == "approved"
        }
        report["status"] = "approved" if len(report["outputs"]) == 2 else "incomplete"
        if benchmark:
            compare(report, offline)
            if any(
                "error" in report[k]
                for k in ("single", "single_with_evidence", "evaluation")
            ):
                report["status"] = "benchmark_failed"
    return report


def save(report):
    directory = Path("runs") / report["run_id"]
    directory.mkdir(parents=True)
    (directory / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8"
    )
    for platform, text in report.get("outputs", {}).items():
        (directory / (platform + ".md")).write_text(text, encoding="utf8")
    return directory


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--idea", default="How AI agents automate software testing")
    parser.add_argument("--audience", default="Software engineers")
    parser.add_argument("--tone", default="Professional and conversational")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    brief = {
        "idea": args.idea,
        "audience": args.audience,
        "tone": args.tone,
        "word_limits": {"linkedin": 200, "blog": 1200},
    }
    report = run(brief, not args.live, args.benchmark)
    directory = save(report)
    print(report["mode"], report["status"], directory)
    for label in ("pipeline", "single", "single_with_evidence", "evaluation"):
        if label in report:
            part = report[label]
            print(
                label,
                part.get("error", ""),
                {k: v for k, v in part["metrics"].items() if k != "events"},
            )
    if "differences" in report:
        print(report["differences"])
    if report["status"] in ("failed", "benchmark_failed"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
