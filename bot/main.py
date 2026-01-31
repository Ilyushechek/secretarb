"""
main.py
=======
Точка входа в приложение Telegram-бота Secretariat.
"""

import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from handlers import (
    logout,
    start,
    registration,
    login,
    password_reset,
    chat,
    service_record,
    calendar,
    completion,
    cancellation,
    expenses,
    statistics
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())


async def main():
    dp.include_router(logout.router)
    dp.include_router(start.router)
    dp.include_router(registration.router)
    dp.include_router(login.router)
    dp.include_router(password_reset.router)
    dp.include_router(chat.router)
    dp.include_router(service_record.router)
    dp.include_router(calendar.router)
    dp.include_router(completion.router)
    dp.include_router(cancellation.router)
    dp.include_router(expenses.router)
    dp.include_router(statistics.router)
    
    logger.info("Бот запускается...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())