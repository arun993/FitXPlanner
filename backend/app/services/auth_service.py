"""Accounts: registration, sign-in, guest accounts, password changes and session revocation."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AuthenticationError, ConflictError, DomainValidationError
from app.core.security import AccessToken, create_access_token, hash_password, verify_password
from app.data.sample_profile import GUEST_DISPLAY_NAME, SAMPLE_PROFILE
from app.models import User, UserProfile

INVALID_CREDENTIALS = "Incorrect email or password."
EMAIL_TAKEN = "An account with this email already exists."
WRONG_CURRENT_PASSWORD = "Your current password is incorrect."


def normalize_email(email: str) -> str:
    return email.strip().lower()


def utc_now() -> datetime:
    return datetime.now(UTC)


def as_utc(value: datetime) -> datetime:
    """SQLite returns naive datetimes (stored as UTC); PostgreSQL returns aware ones."""
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value


def guest_expires_at(user: User, settings: Settings) -> datetime:
    return as_utc(user.created_at) + timedelta(days=settings.guest_account_days)


def issue_access_token(user: User, settings: Settings, now: datetime | None = None) -> AccessToken:
    now = now or utc_now()
    if user.is_guest:
        # The token is the guest's only key, so it lasts as long as the account. Whole
        # seconds: the account was created a few milliseconds before this token.
        remaining = (guest_expires_at(user, settings) - now).total_seconds()
        lifetime = timedelta(seconds=max(round(remaining), 0))
    else:
        lifetime = timedelta(minutes=settings.access_token_expire_minutes)
    return create_access_token(
        user_id=user.id,
        token_version=user.token_version,
        lifetime=lifetime,
        secret=settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
        now=now,
    )


def _email_taken_error() -> ConflictError:
    # Field-level details let the form show the message next to the email input.
    return ConflictError(EMAIL_TAKEN, details=[{"field": "body.email", "message": EMAIL_TAKEN}])


def _ensure_email_free(db: Session, email: str) -> None:
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise _email_taken_error()


def _commit_account(db: Session) -> None:
    """Commit; two requests registering the same email at once end in a conflict, not a 500."""
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _email_taken_error() from exc


def register_user(db: Session, *, full_name: str, email: str, password: str) -> User:
    email = normalize_email(email)
    _ensure_email_free(db, email)
    user = User(
        email=email,
        password_hash=hash_password(password),
        full_name=full_name,
        last_login_at=utc_now(),
    )
    db.add(user)
    _commit_account(db)
    return user


def authenticate(db: Session, *, email: str, password: str) -> User:
    """The same error for an unknown email and a wrong password, so neither is revealed."""
    user = db.scalar(select(User).where(User.email == normalize_email(email)))
    matches, upgraded_hash = verify_password(password, user.password_hash if user else None)
    if user is None or not matches or not user.is_active:
        raise AuthenticationError(INVALID_CREDENTIALS)
    if upgraded_hash:
        user.password_hash = upgraded_hash
    user.last_login_at = utc_now()
    db.commit()
    return user


def delete_expired_guests(db: Session, settings: Settings, now: datetime | None = None) -> int:
    """Delete guest accounts older than the guest lifetime; ON DELETE CASCADE removes their data.
    Returns how many accounts were deleted."""
    cutoff = (now or utc_now()) - timedelta(days=settings.guest_account_days)
    deleted = db.scalars(
        delete(User).where(User.is_guest.is_(True), User.created_at < cutoff).returning(User.id)
    ).all()
    return len(deleted)


def create_guest(db: Session, settings: Settings, now: datetime | None = None) -> User:
    """A private guest account with the editable sample profile. Expired guests are removed
    first, so cleanup happens without a scheduler (see also app/database/cleanup_guests.py)."""
    now = now or utc_now()
    delete_expired_guests(db, settings, now)
    user = User(full_name=GUEST_DISPLAY_NAME, is_guest=True, created_at=now, last_login_at=now)
    user.profile = UserProfile(**SAMPLE_PROFILE)
    db.add(user)
    db.commit()
    return user


def upgrade_guest(db: Session, user: User, *, full_name: str, email: str, password: str) -> User:
    """Give a guest account an email and password; all of its data stays."""
    if not user.is_guest:
        raise ConflictError("This account is already registered.")
    email = normalize_email(email)
    _ensure_email_free(db, email)
    user.email = email
    user.password_hash = hash_password(password)
    user.full_name = full_name
    user.is_guest = False
    user.last_login_at = utc_now()
    user.token_version += 1  # the long-lived guest token stops working
    _commit_account(db)
    return user


def change_password(db: Session, user: User, *, current_password: str, new_password: str) -> User:
    """Set a new password and sign out every other session (the caller gets a new token)."""
    if user.is_guest:
        raise ConflictError("Guest accounts have no password. Create an account first.")
    matches, _ = verify_password(current_password, user.password_hash)
    if not matches:
        # 422, not 401: a 401 would tell the client that its session has ended.
        raise DomainValidationError(
            WRONG_CURRENT_PASSWORD,
            details=[{"field": "body.current_password", "message": WRONG_CURRENT_PASSWORD}],
        )
    user.password_hash = hash_password(new_password)
    user.token_version += 1
    db.commit()
    return user


def delete_guest_account(db: Session, user: User) -> None:
    """A guest who leaves cannot come back (there is no password), so the account and its
    data are deleted at once instead of waiting for expiry."""
    if not user.is_guest:
        raise ConflictError("Only guest accounts can be deleted this way.")
    db.execute(delete(User).where(User.id == user.id))
    db.commit()


def sign_out_everywhere(db: Session, user: User) -> None:
    """Invalidate every token issued to this user so far, including the current one."""
    if user.is_guest:
        raise ConflictError(
            "A guest account cannot be signed back in. Create an account first, so you can "
            "sign in again afterwards."
        )
    user.token_version += 1
    db.commit()
