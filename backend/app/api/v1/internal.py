"""Endpoints for the hosting platform, not for the app: the daily clean-up run by Vercel Cron.

Vercel Cron calls the path in vercel.json with "Authorization: Bearer <CRON_SECRET>". Without
a CRON_SECRET of at least 16 characters, or with a wrong one, the endpoint does not exist.
"""

import hmac

from fastapi import APIRouter, Request

from app.api.deps import DbSession, SettingsDep
from app.core.exceptions import NotFoundError
from app.services.maintenance_service import run_cleanup

router = APIRouter(prefix="/internal", tags=["internal"], include_in_schema=False)


@router.get("/cleanup")
def cleanup(request: Request, db: DbSession, settings: SettingsDep) -> dict[str, int]:
    given = request.headers.get("authorization", "")
    secret = settings.cron_secret.get_secret_value() if settings.cron_secret else ""
    if not settings.cron_enabled or not hmac.compare_digest(
        given.encode(), f"Bearer {secret}".encode()
    ):
        raise NotFoundError("Not Found")
    return run_cleanup(db, settings).as_dict()
