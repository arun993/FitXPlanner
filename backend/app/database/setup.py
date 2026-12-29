"""Prepare a database for FitPlanner: apply migrations, then load the food catalog and the
exercise library. Safe to run again; each step only applies what changed.

Docker runs these steps on every start. On Vercel, run this once from your computer
against the hosted database (and again after an update that adds a migration):

    DATABASE_URL=<your Neon URL> python -m app.database.setup
"""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config

from app.core.config import DatabaseSettings
from app.core.logging import configure_logging
from app.database import seed_exercises, seed_foods

logger = logging.getLogger(__name__)
BACKEND = Path(__file__).resolve().parents[2]


def main() -> None:
    configure_logging("INFO")
    url = DatabaseSettings().database_url
    logger.info("Setting up the database at %s", url.split("@")[-1].split("?")[0])
    command.upgrade(Config(str(BACKEND / "alembic.ini")), "head")
    configure_logging("INFO")  # alembic.ini sets its own log levels
    logger.info("Migrations applied")
    seed_foods.main()
    seed_exercises.main()
    logger.info("Done")


if __name__ == "__main__":
    main()
