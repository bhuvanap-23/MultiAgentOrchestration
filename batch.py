"""Run paired experiments sequentially. Missing measurements never become zeros."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean, median
from uuid import uuid4

from main import run, save


def summarize(reports):
    result = {"statuses": dict(Counter(r["status"] for r in reports))}
    for method in ("pipeline", "single", "single_with_evidence"):
        successful = [
            r for r in reports if r["status"] == "approved" and "evaluation" in r
        ]
        times = sorted(r[method]["metrics"]["wall_ms"] for r in successful)
        if not times:
            continue
        summary = {
            "n": len(times),
            "median_ms": median(times),
            "p95_ms": times[math.ceil(0.95 * len(times)) - 1],
        }
        for key in ("total_tokens", "cost_usd"):
            values = [r[method]["metrics"][key] for r in successful]
            summary["mean_" + key] = mean(values) if None not in values else None
        for p in ("blog", "linkedin"):
            values = [
                r["evaluation"]["result"][p][method]["weighted"] for r in successful
            ]
            summary[p + "_mean"] = mean(values)
            if method != "pipeline":
                changes = [
                    r["evaluation"]["result"][p]["pipeline"]["weighted"] - v
                    for r, v in zip(successful, values, strict=True)
                ]
                summary[p + "_pipeline_gain_points"] = mean(changes)
        result[method] = summary
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("ideas", type=Path)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    ideas = [
        x.strip()
        for x in args.ideas.read_text(encoding="utf8").splitlines()
        if x.strip()
    ]
    if args.repeat < 1 or not ideas:
        parser.error("Supply ideas and a positive repeat count")
    reports = []
    for idea in ideas:
        for _ in range(args.repeat):
            report = run(
                {
                    "idea": idea,
                    "audience": "Software engineers",
                    "tone": "Professional and conversational",
                    "word_limits": {"linkedin": 200, "blog": 1200},
                },
                not args.live,
                True,
            )
            save(report)
            reports.append(report)
    path = Path("runs") / ("batch-" + str(uuid4()) + ".json")
    path.write_text(
        json.dumps(
            {
                "mode": reports[0]["mode"],
                "runs": [r["run_id"] for r in reports],
                "summary": summarize(reports),
            },
            indent=2,
        )
    )
    print(path)
