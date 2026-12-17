"""Model-call usage tracking: the cost estimate, the collector, and the capture wired into the two
extract paths. Token counts are exact; cost is an estimate from the per-model price table."""

import json
import unittest
from decimal import Decimal
from types import SimpleNamespace

from golem import usage
from golem.config import get_settings
from golem.reason import facts

DOCS = {"note.txt": "supply line burst under the sink"}
ANSWER = {"facts": []}   # valid JSON; the quote check has nothing to reject


def groq_reply(prompt, completion):
    return {
        "usage": {"prompt_tokens": prompt, "completion_tokens": completion},
        "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(ANSWER)}}],
    }


class Pricing(unittest.TestCase):
    def test_cost_of_a_priced_model(self):
        # 0.15 in / 0.60 out per million tokens.
        self.assertEqual(usage.cost_of("openai/gpt-oss-120b", 1_000_000, 1_000_000), Decimal("0.750000"))
        self.assertEqual(usage.cost_of("openai/gpt-oss-120b", 1000, 200), Decimal("0.000270"))

    def test_unpriced_model_costs_zero_but_is_marked(self):
        self.assertEqual(usage.cost_of("some-unlisted-model", 1000, 1000), Decimal(0))
        self.assertFalse(usage.is_priced("some-unlisted-model"))

    def test_set_price(self):
        try:
            usage.set_price("test-model", "1.00", "2.00")
            self.assertEqual(usage.cost_of("test-model", 1_000_000, 0), Decimal("1.000000"))
        finally:
            usage.PRICES.pop("test-model", None)


class Collector(unittest.TestCase):
    def test_record_outside_a_collector_is_harmless(self):
        r = usage.record("groq", "openai/gpt-oss-120b", 10, 5)
        self.assertEqual(r.total_tokens, 15)

    def test_collect_captures_records(self):
        with usage.collect() as records:
            usage.record("groq", "openai/gpt-oss-120b", 100, 20)
            usage.record("anthropic", "claude-opus-5-5", 200, 50)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0].total_tokens, 120)
        self.assertEqual(records[1].provider, "anthropic")

    def test_collectors_do_not_leak(self):
        with usage.collect() as outer:
            usage.record("groq", "openai/gpt-oss-120b", 1, 1)
            with usage.collect() as inner:
                usage.record("groq", "openai/gpt-oss-120b", 2, 2)
            self.assertEqual(len(inner), 1)
            usage.record("groq", "openai/gpt-oss-120b", 3, 3)
        self.assertEqual(len(outer), 2)   # the inner call went to the inner collector only


class ExtractInstrumentation(unittest.TestCase):
    def test_groq_extract_records_usage(self):
        with usage.collect() as records:
            facts._extract_groq(DOCS, lambda body: groq_reply(1000, 200))
        self.assertEqual(len(records), 1)
        r = records[0]
        self.assertEqual((r.provider, r.prompt_tokens, r.completion_tokens, r.total_tokens),
                         ("groq", 1000, 200, 1200))
        self.assertEqual(r.model, get_settings().groq_model)
        self.assertEqual(r.cost_usd, usage.cost_of(r.model, 1000, 200))

    def test_anthropic_extract_records_usage(self):
        client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(
            create=lambda **kw: SimpleNamespace(
                stop_reason="end_turn",
                content=[SimpleNamespace(type="text", text=json.dumps(ANSWER))],
                usage=SimpleNamespace(input_tokens=300, output_tokens=40)))))
        with usage.collect() as records:
            facts._extract_anthropic(DOCS, client)
        self.assertEqual(len(records), 1)
        self.assertEqual((records[0].provider, records[0].prompt_tokens, records[0].completion_tokens),
                         ("anthropic", 300, 40))


if __name__ == "__main__":
    unittest.main()
