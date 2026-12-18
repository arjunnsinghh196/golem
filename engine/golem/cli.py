"""Shared plumbing for the command-line tools.

`cli_entry` wraps a module's `main` so a deliberate engine error (`GolemError`) prints a clean
one-line message and exits non-zero, instead of dumping a traceback. It works for both
`python -m golem.<tool>` and the installed console scripts (they call the same wrapped `main`).
"""

from __future__ import annotations

import functools
import sys
from collections.abc import Callable

from golem.errors import GolemError

# The CLIs' main() takes an optional argv and may be called with no arguments (python -m ...)
# or one (tests). Callable[..., int] allows both at the call sites.
Main = Callable[..., int]


def utf8_console() -> None:
    """Print amounts like ₹12,34,567 on a Windows console, whose default code page can't encode them."""
    for stream in (sys.stdout, sys.stderr):
        enc = (getattr(stream, "encoding", "") or "").lower().replace("-", "")
        if enc != "utf8" and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def cli_entry(main: Main) -> Main:
    @functools.wraps(main)
    def wrapper(argv: list[str] | None = None) -> int:
        utf8_console()
        try:
            return main(argv)
        except GolemError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
    return wrapper
