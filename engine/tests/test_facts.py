"""Fact extraction, tested with a stand-in for the model. The live model is checked separately
against practice claims; these tests check everything around it: the request, the quote check,
disagreements, refusals and the hand-off to the coverage walk."""

import json
import unittest
from pathlib import Path
from types import SimpleNamespace

from golem.reason.coverage import CAUSES, walk_claim_file
from golem.reason.facts import (FACTS, ExtractionError, check, extract, load_documents, quote_found,
                                request, schema)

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
            extract(ROOF_DOCS, FakeClient(stop_reason="refusal"))

    def test_cut_off(self):
        with self.assertRaises(ExtractionError):
            extract(ROOF_DOCS, FakeClient(ROOF_ANSWER, stop_reason="max_tokens"))


class EndToEnd(unittest.TestCase):
    def test_storm_claim_that_is_really_a_worn_roof(self):
        client = FakeClient(ROOF_ANSWER)
        w, ex = walk_claim_file(ROOF, from_documents=True, client=client)
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(ex.rejected, [])
        self.assertEqual(ex.values()["cause"], "roof_wear")
        self.assertEqual(len(ex.conflicts), 1)
        self.assertEqual(w.verdict, "not_covered")

    def test_facts_typed_into_the_claim_win(self):
        # The rain claim's file already says cause: rain and wind_opening: true.
        path = ENGINE / "data" / "claims" / "examples" / "tx-rain-tfpa-001.yaml"
        wrong = blank() | {"cause": fact("roof_wear", "02-field-inspection.txt", "about 12 years old")}
        w, _ = walk_claim_file(path, from_documents=True, client=FakeClient(wrong))
        self.assertEqual(w.verdict, "covered")


if __name__ == "__main__":
    unittest.main()
