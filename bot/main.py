import asyncio
import logging

from aiogram import Bot, Dispatcher

from .config import settings
from .database import db
from .handlers import actions, channels, create_post, start
from .scheduler import scheduler_loop

logging.basicConfig(level=logging.INFO)


async def main():
    bot = Bot(token=settings.bot_token)
    dp = Dispatcher()
    dp.include_router(start.router)
    dp.include_router(channels.router)
    dp.include_router(create_post.router)
    dp.include_router(actions.router)

    await db.connect()
    asyncio.create_task(scheduler_loop(bot))
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    await db.close()


if __name__ == "__main__":
    asyncio.run(main())
