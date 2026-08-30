import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand
from aiogram.filters import CommandStart

from .config import load_settings
from .db import Database
from .handlers import router

async def main():
    logging.basicConfig(level=logging.INFO)
    settings = load_settings()
    db = Database(settings.db_path)
    await db.connect()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Simple dependency injection for handlers.
    dp["db"] = db
    dp["settings"] = settings

    dp.include_router(router)

    await bot.set_my_commands([
        BotCommand(command="start", description="Открыть поддержку"),
        BotCommand(command="cancel", description="Отменить действие"),
    ])

    try:
        await dp.start_polling(bot)
    finally:
        await db.close()
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
