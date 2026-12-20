import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app
from main import run

BRIEF = {
    "idea": "AI testing",
    "audience": "developers",
    "tone": "friendly",
    "word_limits": {"linkedin": 200, "blog": 1200},
}


class GraphTests(unittest.TestCase):
    def test_benchmark(self):
        report = run(BRIEF, benchmark=True)
        s = report["pipeline"]["result"]
        self.assertEqual(report["status"], "approved")
        self.assertEqual(s["linkedin"]["version"], 2)
        self.assertEqual(s["blog"]["version"], 1)
        self.assertEqual(len(s["linkedin"]["extra_evidence"]), 1)
        self.assertFalse(s["blog"]["extra_evidence"])
        self.assertEqual(len({m["call_id"] for m in s["metrics"]}), 12)
        self.assertEqual(report["single"]["metrics"]["model_calls"], 1)
        self.assertEqual(report["evaluation"]["metrics"]["model_calls"], 6)
        self.assertIsNone(report["pipeline"]["metrics"]["total_tokens"])

    def test_invalid(self):
        r = run(dict(BRIEF, idea=" "))
        self.assertEqual(r["status"], "invalid")
        self.assertEqual(r["pipeline"]["metrics"]["model_calls"], 0)

    def test_exhaustion(self):
        r = run(dict(BRIEF, word_limits={"linkedin": 1, "blog": 1200}))
        self.assertEqual(list(r["outputs"]), ["blog"])
        b = r["pipeline"]["result"]["linkedin"]
        self.assertEqual((b["version"], b["status"]), (4, "unapproved"))

    @patch(
        "graph.edit", return_value={"action": "stop", "instructions": [], "queries": []}
    )
    def test_stop(self, _):
        self.assertEqual(run(BRIEF)["status"], "incomplete")

    def test_api(self):
        with TestClient(app) as c, patch("api.save"):
            self.assertIn("Pipeline comparison", c.get("/").text)
            self.assertEqual(
                c.post("/generate", json={"idea": "testing"}).json()["status"],
                "approved",
            )
