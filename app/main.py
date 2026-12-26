import asyncio
import logging

from aiogram import Bot, Dispatcher

from app.bot.handlers.echo import router as echo_router
from app.config import load_settings

logging.basicConfig(level=logging.INFO)


async def main():
    settings = load_settings()
    bot = Bot(token=settings.bot_token.get_secret_value())
    dp = Dispatcher()
    dp.include_router(echo_router)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
