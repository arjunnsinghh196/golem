"""Golem engine: grounded guidance for claims work."""

import logging

# Library best practice: attach a no-op handler so importing the engine is silent. An application
# turns logging on with golem.log.configure_logging().
logging.getLogger("golem").addHandler(logging.NullHandler())
