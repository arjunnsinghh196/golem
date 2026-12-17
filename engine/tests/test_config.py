"""config, errors, logging and the CLI wrapper: the plumbing workstream 2 added."""

import json
import logging
import unittest
from io import StringIO
from pathlib import Path
from unittest import mock

from golem.cli import cli_entry
from golem.config import (
    DEFAULT_ANTHROPIC_MODEL,
    DEFAULT_AUDIT_LOG,
    DEFAULT_GROQ_MODEL,
    Settings,
    get_settings,
)
from golem.errors import (
    ConfigError,
    DataError,
    ExtractionError,
    GolemError,
    GroqError,
    ProviderError,
)
from golem.log import JsonFormatter, configure_logging, get_logger


class SettingsDefaults(unittest.TestCase):
    def test_defaults_when_nothing_is_set(self):
        s = Settings.from_env({})
        self.assertIsNone(s.llm_provider)
        self.assertIsNone(s.groq_api_key)
        self.assertEqual(s.groq_model, DEFAULT_GROQ_MODEL)
        self.assertEqual(s.anthropic_model, DEFAULT_ANTHROPIC_MODEL)
        self.assertEqual(s.groq_max_retries, 5)
        self.assertEqual(s.groq_max_wait, 65.0)
        self.assertEqual(s.log_level, "INFO")
        self.assertEqual(s.log_format, "text")
        self.assertEqual(s.audit_log, DEFAULT_AUDIT_LOG)

    def test_blank_values_fall_back_to_defaults(self):
        # An empty string is as good as unset (a common shell slip).
        s = Settings.from_env({"GOLEM_GROQ_MODEL": "", "GOLEM_LLM": ""})
        self.assertEqual(s.groq_model, DEFAULT_GROQ_MODEL)
        self.assertIsNone(s.llm_provider)

    def test_overrides(self):
        s = Settings.from_env({
            "GOLEM_LLM": "groq",
            "GROQ_API_KEY": "k",
            "GOLEM_GROQ_MODEL": "some/model",
            "GOLEM_GROQ_MAX_RETRIES": "2",
            "GOLEM_GROQ_MAX_WAIT": "10",
            "GOLEM_LOG_LEVEL": "debug",
            "GOLEM_LOG_FORMAT": "JSON",
            "GOLEM_AUDIT_LOG": "/tmp/a.jsonl",
        })
        self.assertEqual(s.llm_provider, "groq")
        self.assertEqual(s.groq_api_key, "k")
        self.assertEqual(s.groq_model, "some/model")
        self.assertEqual(s.groq_max_retries, 2)
        self.assertEqual(s.groq_max_wait, 10.0)
        self.assertEqual(s.log_level, "DEBUG")        # normalised to upper
        self.assertEqual(s.log_format, "json")        # normalised to lower
        self.assertEqual(s.audit_log, Path("/tmp/a.jsonl"))

    def test_bad_number_is_a_config_error(self):
        with self.assertRaises(ConfigError):
            Settings.from_env({"GOLEM_GROQ_MAX_RETRIES": "lots"})

    def test_get_settings_reads_fresh(self):
        with mock.patch.dict("os.environ", {"GOLEM_GROQ_MODEL": "first"}, clear=True):
            self.assertEqual(get_settings().groq_model, "first")
        with mock.patch.dict("os.environ", {"GOLEM_GROQ_MODEL": "second"}, clear=True):
            self.assertEqual(get_settings().groq_model, "second")


class ErrorHierarchy(unittest.TestCase):
    def test_every_error_is_a_golem_error(self):
        for cls in (ConfigError, DataError, ProviderError, ExtractionError, GroqError):
            self.assertTrue(issubclass(cls, GolemError))

    def test_groq_error_is_an_extraction_and_provider_error(self):
        self.assertTrue(issubclass(GroqError, ExtractionError))
        self.assertTrue(issubclass(ExtractionError, ProviderError))

    def test_groq_error_carries_status_and_message(self):
        e = GroqError(429, "rate limited")
        self.assertEqual(e.status, 429)
        self.assertIn("429", str(e))
        self.assertIn("rate limited", str(e))

    def test_facts_still_exports_the_error_types(self):
        # baseline.py and tests import these from the engine's public surfaces.
        from golem.reason import facts
        self.assertIs(facts.ExtractionError, ExtractionError)
        self.assertIs(facts.GroqError, GroqError)


class CliWrapper(unittest.TestCase):
    def test_passes_through_a_return_code(self):
        @cli_entry
        def main(argv=None):
            return 0
        self.assertEqual(main([]), 0)

    def test_catches_golem_error_and_returns_two(self):
        @cli_entry
        def main(argv=None):
            raise DataError("needs documents_dir")
        with mock.patch("sys.stderr", new_callable=StringIO) as err:
            self.assertEqual(main([]), 2)
        self.assertIn("needs documents_dir", err.getvalue())

    def test_lets_other_errors_propagate(self):
        @cli_entry
        def main(argv=None):
            raise ValueError("a real bug")
        with self.assertRaises(ValueError):
            main([])


class Logging(unittest.TestCase):
    def test_get_logger_namespaces_under_golem(self):
        self.assertEqual(get_logger("golem.reason.facts").name, "golem.reason.facts")
        self.assertEqual(get_logger("mymod").name, "golem.mymod")
        self.assertEqual(get_logger().name, "golem")

    def test_json_formatter_emits_one_json_object(self):
        rec = logging.makeLogRecord({"name": "golem.x", "levelname": "INFO",
                                     "msg": "read %d", "args": (3,)})
        line = JsonFormatter().format(rec)
        data = json.loads(line)
        self.assertEqual(data["msg"], "read 3")
        self.assertEqual(data["level"], "INFO")
        self.assertEqual(data["logger"], "golem.x")

    def test_configure_logging_is_idempotent(self):
        try:
            configure_logging(Settings.from_env({"GOLEM_LOG_LEVEL": "WARNING"}))
            configure_logging(Settings.from_env({"GOLEM_LOG_LEVEL": "WARNING"}))
            root = logging.getLogger("golem")
            self.assertEqual(len(root.handlers), 1)   # replaced, not stacked
            self.assertEqual(root.level, logging.WARNING)
        finally:
            # leave the engine logger silent again for other tests
            root = logging.getLogger("golem")
            root.handlers = [logging.NullHandler()]
            root.setLevel(logging.NOTSET)
            root.propagate = True


if __name__ == "__main__":
    unittest.main()
