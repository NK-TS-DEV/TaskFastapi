from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from app.user.schemas import UserCreate, UserUpdate
from app.user.models import User

class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session


    async def get_user(self, user_id: int)-> User | None:
        smth = select(User).where(User.id == user_id)
        result = await self.session.execute(smth)
        return result.scalar_one_or_none()

    async def create_user(self, user: UserCreate)-> User | None:
        new_user = User(username=user.username, email=user.email)
        self.session.add(new_user)

        await self.session.commit()
        await self.session.refresh(new_user)
        return new_user

    async def update_user(self, user_id: int, data: UserUpdate)-> User | None:
        values = data.model_dump(exclude_unset=True)
        if not values:
            return await self.get_user(user_id)

        smth = update(User).where(User.id == user_id).values(**values).returning(User)

        result = await self.session.execute(smth)
        await self.session.commit()

        return result.scalar_one_or_none()

    async def delete_user(self, user_id: int) -> bool:
        user = await self.get_user(user_id)  # SELECT
        if user is None:
            return False

        await self.session.delete(user)
        await self.session.commit()
        return True