import os
import asyncio
import logging
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder

logging.basicConfig(level=logging.INFO)
BOT_TOKEN = os.getenv("BOT_TOKEN")

# --- سيرفر وهمي لإرضاء Render (يجب أن يكون البوت يستمع على منفذ) ---
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    logging.info(f"✅ السيرفر الوهمي يعمل على المنفذ {port}")
    server.serve_forever()

# --- واجهة الأزرار ---
def get_main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="🤖 الذكاء الاصطناعي", callback_data="ai_service")
    builder.button(text="💰 شبكة الإعلانات", callback_data="ads_service")
    builder.button(text="🛡️ إدارة المجموعات", callback_data="group_service")
    builder.button(text="📩 الدعم الفني", callback_data="support_service")
    builder.button(text="👤 حسابي", callback_data="profile")
    builder.adjust(2, 2, 1)
    return builder.as_markup()

async def main():
    # تشغيل السيرفر الوهمي في الخلفية
    threading.Thread(target=run_health_server, daemon=True).start()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def cmd_start(message: types.Message):
        welcome_text = (
            f"أهلاً بك يا {message.from_user.first_name} في منصة **SAQER AI**! 🦅\n\n"
            "ذكاء يجمع الخدمات، وإعلان يصنع الفرص.\n\n"
            "الرجاء اختيار الخدمة المطلوبة من القائمة أدناه:"
        )
        await message.answer(welcome_text, reply_markup=get_main_menu(), parse_mode="Markdown")

    @dp.callback_query()
    async def handle_callbacks(callback: types.CallbackQuery):
        if callback.data == "ai_service":
            await callback.message.answer("🤖 **قسم الذكاء الاصطناعي**\n\nهنا سنقوم بربط ChatGPT أو Gemini لاحقاً.")
        elif callback.data == "ads_service":
            await callback.message.answer("💰 **شبكة الإعلانات**\n\nسوق الإعلانات قادم قريباً.")
        elif callback.data == "group_service":
            await callback.message.answer("🛡️ **إدارة المجموعات**\n\nهذه الميزة ستتوفر قريباً.")
        elif callback.data == "support_service":
            await callback.message.answer("📩 **الدعم الفني**\n\nتم تسجيل طلبك، وسيتم الرد عليك قريباً.")
        elif callback.data == "profile":
            await callback.message.answer(f"👤 **حسابك**\n\nالاسم: {callback.from_user.first_name}\nالمعرف: @{callback.from_user.username if callback.from_user.username else 'غير متوفر'}")
        else:
            await callback.message.answer(f"لقد اخترت: {callback.data}")
        
        await callback.answer()

    logging.info("✅ البوت يعمل الآن بقوائمه التفاعلية...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
