"""Grant a role to an existing account (bootstrap the first admin/reviewer).

python -m app.modules.users.grant user@example.com admin
"""

from __future__ import annotations

import argparse
import asyncio

from sqlalchemy import select

from app.core.config import get_settings
from app.core.db import create_engine, create_session_factory
from app.modules.audit.service import record
from app.modules.users.models import Role, User, UserRole

ROLES = ("student", "teacher", "content_reviewer", "admin")


async def grant(email: str, role: str) -> int:
    settings = get_settings()
    engine = create_engine(settings)
    try:
        async with create_session_factory(engine)() as session:
            user = await session.scalar(
                select(User).where(User.email == email.lower(), User.deleted_at.is_(None))
            )
            if user is None:
                print(f"ERROR no active account for {email}")
                return 1
            role_row = await session.scalar(select(Role).where(Role.code == role))
            assert role_row is not None
            if role not in user.roles:
                user.user_roles.append(UserRole(role_id=role_row.id))
                record(
                    session,
                    settings,
                    None,
                    action="user.grant_role_cli",
                    entity_type="user",
                    entity_id=user.id,
                    diff={"role": role},
                )
                await session.commit()
            print(f"{email}: {', '.join(sorted({*user.roles, role}))}")
    finally:
        await engine.dispose()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    parser.add_argument("role", choices=ROLES)
    args = parser.parse_args()
    raise SystemExit(asyncio.run(grant(args.email, args.role)))
