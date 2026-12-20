import json
import os
import unittest
from unittest.mock import patch

import httpx
from openai import OpenAI

from agents.linkedin_writer import Draft
from benchmarks.comparison import measure
from provider import Provider


def fake_openai(req):
    body = json.loads(req.content)
    assert body["text"]["format"]["type"] == "json_schema"
    return httpx.Response(
        200,
        json={
            "id": "resp_1",
            "created_at": 1,
            "object": "response",
            "status": "completed",
            "model": "gpt-4.1-mini",
            "output": [
                {
                    "id": "msg_1",
                    "type": "message",
                    "role": "assistant",
                    "status": "completed",
                    "content": [
                        {
                            "type": "output_text",
                            "annotations": [],
                            "text": json.dumps({"text": "Draft"}),
                        }
                    ],
                }
            ],
            "usage": {
                "input_tokens": 100,
                "input_tokens_details": {"cached_tokens": 10},
                "output_tokens": 20,
                "output_tokens_details": {"reasoning_tokens": 0},
                "total_tokens": 120,
            },
        },
    )


class ProviderTests(unittest.TestCase):
    @patch.dict(
        os.environ,
        {
            "OPENAI_API_KEY": "fake",
            "INPUT_RATE": "1",
            "CACHED_RATE": "0.5",
            "OUTPUT_RATE": "2",
        },
    )
    def test_sdk(self):
        api = Provider()
        api.offline = False
        with OpenAI(
            http_client=httpx.Client(transport=httpx.MockTransport(fake_openai))
        ) as client:
            api.client = client
            r = measure(api, lambda: api.ask("writer", "blog", "Write", {}, Draft, {}))
        self.assertEqual(r["result"]["text"], "Draft")
        self.assertEqual(r["metrics"]["total_tokens"], 120)
        self.assertAlmostEqual(r["metrics"]["cost_usd"], 0.000135)

    @patch.dict(os.environ, {"TAVILY_API_KEY": "fake"})
    @patch("provider.httpx.post")
    def test_search(self, post):
        api = Provider()
        api.offline = False
        post.return_value.json.return_value = {
            "results": [{"content": "snippet", "url": "https://example.org"}]
        }
        self.assertEqual(api.search("query", "blog")[0]["excerpt"], "snippet")
        post.side_effect = TimeoutError()
        r = measure(api, lambda: api.search("query", "blog"))
        self.assertEqual(r["error"], "TimeoutError")
        self.assertEqual(r["metrics"]["events"][-1]["status"], "failed")
