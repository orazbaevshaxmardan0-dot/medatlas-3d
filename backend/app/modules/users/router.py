"""/me endpoints (OpenAPI tag `me`)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.core.deps import CurrentUser, SessionDep, SettingsDep
from app.modules.audit.service import record
from app.modules.users import account
from app.modules.users.schemas import UserOut, UserUpdate

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=UserOut)
async def get_me(user: CurrentUser) -> UserOut:
    return UserOut.of(user)


@router.patch("", response_model=UserOut)
async def update_me(
    body: UserUpdate,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
) -> UserOut:
    changes = body.model_dump(exclude_unset=True)
    for field in ("full_name", "locale", "onboarding_completed"):
        if field in changes and changes[field] is None:
            del changes[field]  # not nullable
    for field, value in changes.items():
        setattr(user, field, value)
    if changes:
        record(
            session,
            settings,
            request,
            action="user.update_profile",
            entity_type="user",
            entity_id=user.id,
            actor_id=user.id,
            diff={"fields": sorted(changes)},
        )
        await session.commit()
        await session.refresh(user)
    return UserOut.of(user)


class DeleteAccount(BaseModel):
    model_config = ConfigDict(extra="forbid")  # no whitespace stripping: passwords stay exact

    password: str = Field(min_length=1, max_length=128)


@router.delete("", status_code=204)
async def delete_me(
    body: DeleteAccount,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
) -> Response:
    await account.delete_account(session, settings, request, user, body.password)
    response = Response(status_code=204)
    response.delete_cookie("ma_refresh", path="/api/v1/auth")
    return response


@router.get("/export")
async def export_me(user: CurrentUser, session: SessionDep) -> JSONResponse:
    data: dict[str, Any] = await account.export_data(session, user)
    return JSONResponse(
        data,
        headers={"Content-Disposition": 'attachment; filename="medatlas-export.json"'},
    )
