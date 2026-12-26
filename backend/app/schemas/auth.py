"""Request and response bodies for /auth."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, model_validator

FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
# Length is what makes a password strong (NIST SP 800-63B), so there are no composition rules.
NewPassword = Annotated[str, Field(min_length=8, max_length=128)]
Email = Annotated[EmailStr, Field(max_length=255)]


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RegisterRequest(_Request):
    full_name: FullName
    email: Email
    password: NewPassword


class UpgradeGuestRequest(RegisterRequest):
    """Turns the current guest account into a registered one; all its data is kept."""


class LoginRequest(_Request):
    # Not validated as an email: a typo should fail as "incorrect email or password".
    email: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    password: Annotated[str, Field(min_length=1, max_length=128)]


class ChangePasswordRequest(_Request):
    current_password: Annotated[str, Field(min_length=1, max_length=128)]
    new_password: NewPassword

    @model_validator(mode="after")
    def _new_password_differs(self) -> "ChangePasswordRequest":
        if self.new_password == self.current_password:
            raise ValueError("Choose a new password that differs from the current one")
        return self


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="Lifetime of the access token in seconds")


class CurrentUserResponse(BaseModel):
    id: int
    email: str | None = Field(description="Null for guest accounts")
    full_name: str
    is_guest: bool
    has_profile: bool = Field(description="False until onboarding is finished")
    guest_expires_at: datetime | None = Field(
        default=None, description="Guest accounts only: when the account and its data are deleted"
    )
