"""Fact extraction, tested with a stand-in for the model. The live model is checked separately
against practice claims; these tests check everything around it: the request, the quote check,
disagreements, refusals and the hand-off to the coverage walk."""

import io
import json
import os
import unittest
import urllib.error
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from golem.errors import ConfigError
from golem.reason.coverage import CAUSES, walk_claim_file
from golem.reason.facts import (
    FACTS,
    ExtractionError,
    GroqError,
    _retry_after_seconds,
    check,
    extract,
    groq_post,
    groq_request,
    groq_schema,
    load_documents,
    provider_name,
    quote_found,
    request,
    schema,
)

ENGINE = Path(__file__).resolve().parent.parent
ROOF = ENGINE / "data" / "claims" / "examples" / "tx-roof-tfpa-001.yaml"
ROOF_DOCS = load_documents(ROOF.parent / "tx-roof-tfpa-001")


def blank():
    return {n: {"value": None, "document": None, "quote": None} for n, _, _ in FACTS} | {"conflicts": []}


def fact(value, doc, quote):
    return {"value": value, "document": doc, "quote": quote}


# What a careful reader should record for the roof claim.
ROOF_ANSWER = blank() | {
    "cause": fact("roof_wear", "02-field-inspection.txt",
                  "Flashing at the living room chimney is rusted through"),
    "sudden": fact(False, "02-field-inspection.txt",
                   "suggests repeated leaks over a long period rather than one event"),
    "wind_opening": fact(False, "02-field-inspection.txt", "No opening made by wind or hail found."),
    "damaged": fact(["dwelling"], "01-fnol.txt", "living room ceiling stain, some peeling paint"),
    "vacant_days": fact(0, "02-field-inspection.txt", "Home is occupied."),
    "mold": fact(True, "02-field-inspection.txt", "Black spotting on the drywall consistent with mold"),
    "conflicts": [{
        "fact": "cause",
        "what": "Policyholder reports storm damage; inspection finds wear and rusted flashing, light wind that day.",
        "quotes": ["The storm on May 3 damaged our roof", "gusts under 25 mph"],
    }],
}


class FakeClient:
    def __init__(self, answer=None, stop_reason="end_turn"):
        self.answer, self.stop_reason, self.calls = answer, stop_reason, []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        content = [] if self.answer is None else [SimpleNamespace(type="text", text=json.dumps(self.answer))]
        return SimpleNamespace(stop_reason=self.stop_reason, content=content)


class Request(unittest.TestCase):
    def test_request_shape(self):
        r = request(ROOF_DOCS)
        self.assertEqual(r["model"], "claude-opus-5-5")
        self.assertEqual(r["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(r["fallbacks"], "default")
        texts = [b["text"] for b in r["messages"][0]["content"]]
        self.assertTrue(texts[0].startswith('<document name="01-fnol.txt">'))
        self.assertNotIn("thinking", r)            # always on for this model; can't be disabled

    def test_schema_covers_every_cause_and_requires_every_field(self):
        s = schema()
        self.assertEqual(set(s["required"]), {n for n, _, _ in FACTS} | {"conflicts"})
        cause_enum = s["properties"]["cause"]["properties"]["value"]["anyOf"][0]["enum"]
        self.assertEqual(set(cause_enum), CAUSES)
        self.assertFalse(s["additionalProperties"])


class Quotes(unittest.TestCase):
    def test_quote_matching_ignores_spacing_case_and_curly_quotes(self):
        text = 'Caller states:  “We heard a loud\nbang on the roof.”'
        self.assertTrue(quote_found('"we heard a loud bang on the roof"', text))
        self.assertFalse(quote_found("We heard a loud crash on the roof", text))
        self.assertFalse(quote_found("roof", text))   # too short to prove anything

    def test_made_up_quote_is_dropped(self):
        raw = blank() | {"mold": fact(True, "02-field-inspection.txt", "Extensive mold throughout the attic")}
        ex = check(raw, ROOF_DOCS)
        self.assertNotIn("mold", ex.facts)
        self.assertIn("mold", ex.rejected[0])

    def test_quote_from_the_wrong_document_is_dropped(self):
        raw = blank() | {"mold": fact(True, "01-fnol.txt", "Black spotting on the drywall consistent with mold")}
        self.assertNotIn("mold", check(raw, ROOF_DOCS).facts)

    def test_disputed_fact_goes_to_the_adjuster(self):
        raw = blank() | {
            "vacant_days": fact(0, "01-fnol.txt", "Is the home lived in? Yes."),
            "conflicts": [{"fact": "vacant_days", "what": "x", "quotes": []}],
        }
        ex = check(raw, ROOF_DOCS)
        self.assertNotIn("vacant_days", ex.facts)
        self.assertTrue(any("disagree" in r for r in ex.rejected))


class Responses(unittest.TestCase):
    def test_refusal(self):
        with self.assertRaises(ExtractionError):
            extract(ROOF_DOCS, FakeClient(stop_reason="refusal"), "anthropic")

    def test_cut_off(self):
        with self.assertRaises(ExtractionError):
            extract(ROOF_DOCS, FakeClient(ROOF_ANSWER, stop_reason="max_tokens"), "anthropic")


class EndToEnd(unittest.TestCase):
    def test_storm_claim_that_is_really_a_worn_roof(self):
        client = FakeClient(ROOF_ANSWER)
        w, ex = walk_claim_file(ROOF, from_documents=True, client=client, provider="anthropic")
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(ex.rejected, [])
        self.assertEqual(ex.values()["cause"], "roof_wear")
        self.assertEqual(len(ex.conflicts), 1)
        self.assertEqual(w.verdict, "not_covered")

    def test_facts_typed_into_the_claim_win(self):
        # The rain claim's file already says cause: rain and wind_opening: true.
        path = ENGINE / "data" / "claims" / "examples" / "tx-rain-tfpa-001.yaml"
        wrong = blank() | {"cause": fact("roof_wear", "02-field-inspection.txt", "about 12 years old")}
        w, _ = walk_claim_file(path, from_documents=True, client=FakeClient(wrong), provider="anthropic")
        self.assertEqual(w.verdict, "covered")


class FakeGroq:
    """Stands in for the HTTP call: records request bodies, replies with canned responses."""
    def __init__(self, *replies):
        self.replies, self.calls = list(replies), []

    def __call__(self, body):
        self.calls.append(body)
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def groq_reply(answer, finish="stop"):
    return {"choices": [{"finish_reason": finish, "message": {"content": json.dumps(answer)}}]}


class Groq(unittest.TestCase):
    def test_request_shape(self):
        r = groq_request(ROOF_DOCS)
        self.assertEqual(r["model"], "openai/gpt-oss-120b")
        fmt = r["response_format"]
        self.assertEqual(fmt["type"], "json_schema")
        self.assertTrue(fmt["json_schema"]["strict"])
        self.assertEqual(r["messages"][0]["role"], "system")
        self.assertIn('<document name="02-field-inspection.txt">', r["messages"][1]["content"])

    def test_schema_uses_nullable_types_not_anyof(self):
        s = groq_schema(schema())
        self.assertNotIn("anyOf", json.dumps(s))
        cause = s["properties"]["cause"]["properties"]["value"]
        self.assertEqual(cause["type"], ["string", "null"])
        self.assertIn(None, cause["enum"])
        self.assertEqual(s["properties"]["sudden"]["properties"]["value"]["type"], ["boolean", "null"])
        self.assertEqual(s["properties"]["damaged"]["properties"]["value"]["type"], ["array", "null"])

    def test_end_to_end_with_groq(self):
        post = FakeGroq(groq_reply(ROOF_ANSWER))
        w, ex = walk_claim_file(ROOF, from_documents=True, client=post, provider="groq")
        self.assertEqual(len(post.calls), 1)
        self.assertEqual(ex.values()["cause"], "roof_wear")
        self.assertEqual(w.verdict, "not_covered")

    def test_quote_check_applies_to_groq_too(self):
        bad = blank() | {"mold": fact(True, "02-field-inspection.txt", "Mold covers the attic")}
        ex = extract(ROOF_DOCS, FakeGroq(groq_reply(bad)), "groq")
        self.assertNotIn("mold", ex.facts)

    def test_schema_rejected_retries_best_effort(self):
        post = FakeGroq(GroqError(400, "schema not supported"), groq_reply(ROOF_ANSWER))
        extract(ROOF_DOCS, post, "groq")
        self.assertEqual([c["response_format"]["json_schema"]["strict"] for c in post.calls], [True, False])

    def test_other_errors_are_not_retried(self):
        with self.assertRaises(GroqError):
            extract(ROOF_DOCS, FakeGroq(GroqError(401, "invalid key")), "groq")

    def test_cut_off_and_bad_json(self):
        with self.assertRaises(ExtractionError):
            extract(ROOF_DOCS, FakeGroq(groq_reply(ROOF_ANSWER, finish="length")), "groq")
        bad = {"choices": [{"finish_reason": "stop", "message": {"content": "not json"}}]}
        with self.assertRaises(ExtractionError):
            extract(ROOF_DOCS, FakeGroq(bad), "groq")


def _http_error(code, detail, retry_after=None):
    hdrs = Message()
    if retry_after is not None:
        hdrs["Retry-After"] = str(retry_after)
    return urllib.error.HTTPError("https://groq", code, "err", hdrs, io.BytesIO(detail.encode()))


class _OkResponse:
    def __init__(self, data): self._data = data
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return self._data


class GroqRetry(unittest.TestCase):
    def _urlopen(self, sequence):
        it = iter(sequence)
        def fake(req, timeout=None):
            x = next(it)
            if isinstance(x, Exception):
                raise x
            return _OkResponse(x)
        return fake

    def test_rate_limit_is_waited_out_then_succeeds(self):
        err = _http_error(429, '{"error":{"message":"...try again in 3s..."}}')
        ok = json.dumps(groq_reply(ROOF_ANSWER)).encode()
        slept = []
        seq = self._urlopen([err, ok])
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "x"}, clear=True), \
             mock.patch("urllib.request.urlopen", seq):
            data = groq_post(groq_request(ROOF_DOCS), sleep=slept.append)
        self.assertEqual(data["choices"][0]["finish_reason"], "stop")
        self.assertEqual(slept, [4.0])  # 3s from the message, plus one

    def test_rate_limit_gives_up_after_the_cap(self):
        errs = [_http_error(429, "slow down", retry_after=1) for _ in range(99)]
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "x"}, clear=True), \
             mock.patch("urllib.request.urlopen", self._urlopen(errs)):
            with self.assertRaises(GroqError) as cm:
                groq_post(groq_request(ROOF_DOCS), sleep=lambda s: None)
        self.assertEqual(cm.exception.status, 429)

    def test_non_429_is_not_retried(self):
        slept = []
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "x"}, clear=True), \
             mock.patch("urllib.request.urlopen", self._urlopen([_http_error(500, "boom")])):
            with self.assertRaises(GroqError):
                groq_post(groq_request(ROOF_DOCS), sleep=slept.append)
        self.assertEqual(slept, [])

    def test_retry_after_header_beats_the_message(self):
        e = _http_error(429, "try again in 3s", retry_after=10)
        self.assertEqual(_retry_after_seconds(e, "try again in 3s", 0, 65.0), 11.0)

    def test_retry_after_falls_back_to_backoff(self):
        e = _http_error(429, "no hints here")
        self.assertEqual(_retry_after_seconds(e, "no hints here", 3, 65.0), 8.0)  # 2**3


class ProviderChoice(unittest.TestCase):
    def test_only_a_groq_key_means_groq(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "x"}, clear=True):
            self.assertEqual(provider_name(), "groq")

    def test_explicit_choice_wins(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "x", "GOLEM_LLM": "anthropic"}, clear=True):
            self.assertEqual(provider_name(), "anthropic")
            self.assertEqual(provider_name("groq"), "groq")

    def test_unknown_provider(self):
        with self.assertRaises(ConfigError):
            provider_name("openai")


if __name__ == "__main__":
    unittest.main()
