#!/usr/bin/env python3
"""
Seed an admin user in the PacketFive LMS database.

Usage:
    python scripts/seed_admin.py
    python scripts/seed_admin.py --username admin --email admin@hicain.io --password s3cr3t

Requires DATABASE_URL to be set (or defaults to SQLite for dev).
"""

import argparse
import asyncio
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.models import User, UserRole
from app.services.auth import hash_password


async def seed(username: str, email: str, password: str) -> None:
    engine = create_async_engine(settings.database_url, echo=False)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with Session() as session:
        # Check if user already exists
        result = await session.execute(select(User).where(User.username == username))
        user = result.scalar_one_or_none()

        if user:
            print(f"[info] User '{username}' already exists (id={user.id}). Promoting to admin.")
            user.role = UserRole.admin
            user.email_verified = True
            user.is_active = True
            await session.commit()
            print(f"[ok] '{username}' is now an admin.")
        else:
            import uuid
            new_user = User(
                id=str(uuid.uuid4()),
                username=username,
                email=email,
                password_hash=hash_password(password),
                role=UserRole.admin,
                email_verified=True,
                is_active=True,
            )
            session.add(new_user)
            await session.commit()
            print(f"[ok] Admin user created: username='{username}' email='{email}' id={new_user.id}")

    await engine.dispose()


def main() -> None:
    p = argparse.ArgumentParser(description="Seed a PacketFive LMS admin user.")
    p.add_argument("--username", default="admin")
    p.add_argument("--email", default="admin@hicain.io")
    p.add_argument("--password", default=None)
    args = p.parse_args()

    password = args.password
    if not password:
        password = getpass.getpass(f"Password for '{args.username}': ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("[error] Passwords do not match.")
            sys.exit(1)

    asyncio.run(seed(args.username, args.email, password))


if __name__ == "__main__":
    main()
