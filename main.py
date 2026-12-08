import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart

logging.basicConfig(level=logging.INFO)
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("⚠️ لم يتم العثور على BOT_TOKEN في متغيرات البيئة!")

async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def cmd_start(message: types.Message):
        await message.answer(
            f"أهلاً بك يا {message.from_user.first_name} في SAQER AI! 🦅\n"
            "البوت يعمل الآن من السحابة (Render) بشكل مستقر."
        )

    @dp.message()
    async def echo_handler(message: types.Message):
        await message.answer(
            f"سمعتك تقول: {message.text}\n"
            "(هذا رد من السحابة - SAQER AI)"
        )

    logging.info("✅ البوت يعمل الآن... اذهب إلى تيليجرام وأرسل /start")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
