"""Logging for the engine, set up in one place.

The engine is a library: it never configures logging at import time (that's the application's call),
it only gets loggers under the ``golem`` namespace and attaches a ``NullHandler`` so importing it
is silent. An application — the web API, a CLI, a worker — calls :func:`configure_logging` once to
turn on output, as text (for a person) or JSON lines (for a log pipeline), at the configured level.

    from golem.log import get_logger
    log = get_logger(__name__)
    log.info("read %d documents", n)
"""

from __future__ import annotations

import json
import logging
import sys

from golem.config import Settings, get_settings

ROOT = "golem"

# Fields the stdlib puts on every record; anything else a caller passed via `extra=` is app data
# and goes into the JSON line.
_STD = set(logging.makeLogRecord({}).__dict__) | {"message", "asctime", "taskName"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data: dict[str, object] = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key not in _STD and not key.startswith("_"):
                data[key] = value
        if record.exc_info:
            data["exc"] = self.formatException(record.exc_info)
        return json.dumps(data, default=str)


def get_logger(name: str = ROOT) -> logging.Logger:
    """A logger under the ``golem`` namespace. Pass ``__name__`` from a module."""
    if name == ROOT or name.startswith(ROOT + "."):
        return logging.getLogger(name)
    return logging.getLogger(f"{ROOT}.{name}")


def configure_logging(settings: Settings | None = None) -> None:
    """Send the engine's logs to stderr, once. Safe to call again (replaces the handler)."""
    s = settings or get_settings()
    handler = logging.StreamHandler(sys.stderr)
    if s.log_format == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter(
            "%(asctime)s %(levelname)-7s %(name)s: %(message)s", "%H:%M:%S"))
    root = logging.getLogger(ROOT)
    root.handlers = [handler]   # replace any NullHandler or a prior configure
    root.setLevel(s.log_level)
    root.propagate = False      # don't double-log through the Python root logger
