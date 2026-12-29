"""Authentication, user profile, passkey, and guardian schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    bank_customer_id: str
    role: Literal["citizen", "bank_agent", "bank_admin"]
    employee_id: str | None = None
    department: str | None = None
    bank_name: str
    safety_score: int
    xp_points: int
    streak_days: int
    created_at: datetime

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=4, max_length=128)


class DemoLoginRequest(BaseModel):
    role: Literal["citizen", "bank_agent", "bank_admin"] = "citizen"


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PinVerifyRequest(BaseModel):
    """Validates CanaryVault's own vault app-lock PIN (never a UPI/ATM PIN)."""

    pin: str = Field(pattern=r"^\d{4,6}$", description="CanaryVault app-lock PIN only")
    client_platform: Literal["web", "mobile"] = "mobile"


class PinVerifyResponse(BaseModel):
    mode: Literal["vault", "decoy", "invalid"]
    unlocked: bool
    message: str


class PasskeyRegisterOptionsResponse(BaseModel):
    options: dict[str, Any]


class PasskeyRegisterVerifyRequest(BaseModel):
    challenge: str
    credential_id: str
    public_key: str
    device_label: str = "Browser Passkey"


class PasskeyLoginOptionsRequest(BaseModel):
    email: str | None = None


class PasskeyLoginVerifyRequest(BaseModel):
    challenge: str
    credential_id: str
    simulated_demo: bool = False


class GuardianCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=8, max_length=32)
    email: EmailStr
    relationship_label: str = Field(default="Family", max_length=64)
    is_primary: bool = True


class GuardianOut(BaseModel):
    id: str
    name: str
    phone: str
    email: str
    relationship_label: str
    is_primary: bool
    created_at: datetime

    model_config = {"from_attributes": True}
