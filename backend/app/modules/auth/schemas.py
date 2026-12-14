"""Auth API schemas (OpenAPI: RegisterRequest, LoginRequest, AuthResponse, ...)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.modules.users.schemas import Locale, StrictModel, UserOut

Password = Field(min_length=10, max_length=128)


class RegisterRequest(StrictModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr = Field(max_length=254)
    password: str = Password
    locale: Locale
    accepted_terms: Literal[True]
    course_year: int | None = Field(default=None, ge=1, le=7)
    faculty: str | None = Field(default=None, max_length=120)


class LoginRequest(StrictModel):
    email: EmailStr
    password: str = Field(max_length=128)


class TokenRequest(StrictModel):
    token: str = Field(min_length=10, max_length=200)


class EmailRequest(StrictModel):
    email: EmailStr = Field(max_length=254)


class ResetPasswordRequest(StrictModel):
    token: str = Field(min_length=10, max_length=200)
    password: str = Password


class AuthResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105
    expires_in: int
    user: UserOut


class Message(BaseModel):
    message: str
