"""Locale resolution (SRS BE-05): ?locale → Accept-Language → user setting → uz."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import Depends, Query, Request

from app.core.deps import OptionalUser

LocaleCode = Literal["uz", "en", "ru", "kaa"]
SUPPORTED: tuple[LocaleCode, ...] = ("uz", "en", "ru", "kaa")
DEFAULT: LocaleCode = "uz"


def parse_accept_language(header: str | None) -> LocaleCode | None:
    if not header:
        return None
    ranked: list[tuple[float, str]] = []
    for part in header.split(","):
        lang, _, params = part.strip().partition(";")
        q = 1.0
        if params.strip().startswith("q="):
            try:
                q = float(params.strip()[2:])
            except ValueError:
                q = 0.0
        ranked.append((q, lang.strip().lower().split("-")[0]))
    for q, lang in sorted(ranked, key=lambda item: -item[0]):
        if q > 0 and lang in SUPPORTED:
            return lang
    return None


async def resolve_locale(
    request: Request,
    user: OptionalUser,
    locale: Annotated[LocaleCode | None, Query()] = None,
) -> LocaleCode:
    if locale:
        return locale
    from_header = parse_accept_language(request.headers.get("accept-language"))
    if from_header:
        return from_header
    if user is not None and user.locale in SUPPORTED:
        return user.locale
    return DEFAULT


LocaleDep = Annotated[LocaleCode, Depends(resolve_locale)]
