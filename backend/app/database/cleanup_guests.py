"""Delete expired guest accounts and all their data.

New guest sign-ups already remove expired guests. Run this from cron (or a scheduled task) to
keep the promise even when nobody starts a guest session:

    python -m app.database.cleanup_guests
"""

import logging

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.session import get_session_factory
from app.services.auth_service import delete_expired_guests

logger = logging.getLogger(__name__)


def main() -> int:
    settings = get_settings()
    configure_logging(settings.log_level)
    with get_session_factory()() as db:
        deleted = delete_expired_guests(db, settings)
        db.commit()
    logger.info(
        "Deleted %d guest account(s) older than %d days", deleted, settings.guest_account_days
    )
    return deleted


if __name__ == "__main__":
    main()
