"""Logging set-up shared by the API process and command-line scripts."""

import logging
import sys


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=level,
        stream=sys.stdout,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
        force=True,
    )
    # SQL statements are controlled by DATABASE_ECHO, not by the root log level.
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
