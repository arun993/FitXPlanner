"""Delete expired guest accounts and all their data, old rate-limit events and deleted
conversations.

New guest sign-ups already remove expired guests. On Vercel, the daily cron job in
vercel.json calls GET /api/v1/internal/cleanup. Elsewhere, run this from cron:

    python -m app.database.cleanup_guests
"""

import logging

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.session import get_session_factory
from app.services.maintenance_service import CleanupReport, run_cleanup

logger = logging.getLogger(__name__)


def main() -> CleanupReport:
    settings = get_settings()
    configure_logging(settings.log_level)
    with get_session_factory()() as db:
        report = run_cleanup(db, settings)
    logger.info(
        "Clean-up: %d guest account(s) older than %d days, %d rate-limit events, "
        "%d deleted messages",
        report.guests_deleted,
        settings.guest_account_days,
        report.rate_limit_events_deleted,
        report.cleared_messages_deleted,
    )
    return report


if __name__ == "__main__":
    main()
