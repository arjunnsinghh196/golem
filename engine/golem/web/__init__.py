"""The workbench: a thin web layer over the engine (Achievement 4).

The server here decides nothing; it serializes what ``golem.workfile`` and the other engines
already produce and records the adjuster's call through ``golem.audit``. All coverage, deadline
and payout logic stays in Python, exactly as the CLI runs it.
"""
