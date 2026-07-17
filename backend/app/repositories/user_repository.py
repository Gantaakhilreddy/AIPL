import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import User, Role, RefreshToken


class UserRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_email(self, email: str) -> User | None:
        stmt = (
            select(User)
            .options(selectinload(User.roles))
            .where(User.email == email)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        stmt = (
            select(User)
            .options(selectinload(User.roles))
            .where(User.id == user_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        email: str,
        hashed_password: str | None,
        full_name: str | None,
        role_name: str = "user",
    ) -> User:

        # Get or create role
        role_stmt = select(Role).where(Role.name == role_name)
        role = (await self.db.execute(role_stmt)).scalar_one_or_none()

        if role is None:
            role = Role(name=role_name)
            self.db.add(role)
            await self.db.flush()

        # Create user
        user = User(
            email=email,
            hashed_password=hashed_password,
            full_name=full_name,
        )

        user.roles.append(role)

        self.db.add(user)

        await self.db.commit()

        # IMPORTANT:
        # Query the user again with roles eagerly loaded.
        stmt = (
            select(User)
            .options(selectinload(User.roles))
            .where(User.id == user.id)
        )

        result = await self.db.execute(stmt)

        return result.scalar_one()

    async def set_verified(self, user: User):
        user.is_verified = True
        await self.db.commit()

    async def update_password(self, user: User, hashed_password: str):
        user.hashed_password = hashed_password
        await self.db.commit()

    async def save_refresh_token(
        self,
        user_id: uuid.UUID,
        token_hash: str,
        expires_at,
    ):
        rt = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        self.db.add(rt)
        await self.db.commit()

    async def get_refresh_token(self, token_hash: str) -> RefreshToken | None:
        stmt = select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked.is_(False),
        )

        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def revoke_refresh_token(self, rt: RefreshToken):
        rt.revoked = True
        await self.db.commit()