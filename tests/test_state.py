import unittest

from demo import run
from state import editor_route, empty_content, reviewed, writer_update


class StateTests(unittest.TestCase):
    def test_parallel(self):
        s = run()
        self.assertEqual(len(s["metrics"]), 2)
        self.assertEqual({m["branch"] for m in s["metrics"]}, {"linkedin", "blog"})
        self.assertNotEqual(s["linkedin"]["draft"], s["blog"]["draft"])
        self.assertIsNot(s["linkedin"]["history"], s["blog"]["history"])

    def test_revision_limit(self):
        b = empty_content()
        for v in range(1, 5):
            b = writer_update(b, str(v))
            self.assertIsNone(b["review"])
            self.assertIsNone(b["plan"])
            b = reviewed(
                b,
                {
                    "version": v,
                    "score": 95,
                    "approved": True,
                    "facts_passed": False,
                    "issues": ["Unsupported claim"],
                },
            )
            if v < 4:
                self.assertEqual(b["status"], "edit")
                b["plan"] = {
                    "action": "revise",
                    "instructions": ["Remove claim"],
                    "queries": [],
                }
        self.assertEqual(b["status"], "unapproved")
        self.assertEqual(len(b["history"]), 3)
        with self.assertRaises(ValueError):
            writer_update(b, "5")

    def test_review(self):
        b = writer_update(empty_content(), "draft")
        r = {
            "version": 1,
            "score": 85,
            "facts_passed": True,
            "approved": True,
            "issues": [],
        }
        self.assertEqual(reviewed(b, r)["status"], "approved")
        with self.assertRaises(ValueError):
            reviewed(b, {**r, "version": 0})

    def test_research_limit(self):
        b = empty_content()
        b.update(
            status="edit",
            plan={"action": "research", "queries": ["evidence"], "instructions": []},
        )
        self.assertEqual(editor_route(b), "research")
        self.assertEqual(editor_route({**b, "extra_searches": 1}), "unapproved")
