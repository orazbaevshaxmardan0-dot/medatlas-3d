"""3D model endpoints (OpenAPI tag `models`)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path

from app.core.deps import OptionalUser, SessionDep, SettingsDep
from app.core.locale import LocaleDep
from app.modules.models3d import service
from app.modules.models3d.schemas import Model3DDetail, Model3DSummary

router = APIRouter(prefix="/models", tags=["models"])


@router.get("", response_model=list[Model3DSummary])
async def list_models(session: SessionDep, locale: LocaleDep) -> list[Model3DSummary]:
    return await service.list_models(session, locale)


@router.get("/{model_code}", response_model=Model3DDetail)
async def get_model(
    model_code: Annotated[str, Path(pattern=r"^[a-z0-9_]{1,50}$")],
    session: SessionDep,
    settings: SettingsDep,
    user: OptionalUser,
    locale: LocaleDep,
) -> Model3DDetail:
    """Guests may load only models marked `is_demo_allowed`; others need a token."""
    return await service.get_model(session, settings, model_code, locale, user)
