import os
import asyncio
import logging
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import aiosqlite

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.utils.keyboard import InlineKeyboardBuilder

logging.basicConfig(level=logging.INFO)
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 799886198  # الـ ID الخاص بك

# --- سيرفر وهمي لإرضاء Render ---
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()

# --- إعداد قاعدة البيانات ---
async def init_db():
    async with aiosqlite.connect("saqer.db") as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                first_name TEXT,
                username TEXT,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

async def add_user(user_id, first_name, username):
    async with aiosqlite.connect("saqer.db") as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, first_name, username) VALUES (?, ?, ?)",
            (user_id, first_name, username)
        )
        await db.commit()

# --- واجهة الأزرار الرئيسية ---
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
    # تشغيل السيرفر الوهمي
    threading.Thread(target=run_health_server, daemon=True).start()
    
    # تهيئة قاعدة البيانات
    await init_db()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def cmd_start(message: types.Message):
        # حفظ المستخدم في قاعدة البيانات
        await add_user(message.from_user.id, message.from_user.first_name, message.from_user.username)
        
        welcome_text = (
            f"أهلاً بك يا {message.from_user.first_name} في منصة **SAQER AI**! 🦅\n\n"
            "ذكاء يجمع الخدمات، وإعلان يصنع الفرص.\n\n"
            "الرجاء اختيار الخدمة المطلوبة من القائمة أدناه:"
        )
        await message.answer(welcome_text, reply_markup=get_main_menu(), parse_mode="Markdown")

    # --- أوامر الإدارة ---
    @dp.message(Command("stats"))
    async def cmd_stats(message: types.Message):
        if message.from_user.id != ADMIN_ID:
            return
        
        async with aiosqlite.connect("saqer.db") as db:
            async with db.execute("SELECT COUNT(*) FROM users") as cursor:
                count = await cursor.fetchone()
        
        await message.answer(f"📊 **إحصائيات البوت**\n\nعدد المستخدمين: {count[0]}")

    @dp.message(Command("broadcast"))
    async def cmd_broadcast(message: types.Message):
        if message.from_user.id != ADMIN_ID:
            return
        
        text_to_send = message.text.replace("/broadcast", "").strip()
        if not text_to_send:
            await message.answer("⚠️ يرجى كتابة الرسالة بعد الأمر. مثال:\n`/broadcast مرحباً بالجميع`", parse_mode="Markdown")
            return

        await message.answer("⏳ جاري إرسال الرسائل الجماعية...")
        
        async with aiosqlite.connect("saqer.db") as db:
            async with db.execute("SELECT user_id FROM users") as cursor:
                users = await cursor.fetchall()
        
        success = 0
        for user in users:
            try:
                await bot.send_message(chat_id=user[0], text=text_to_send)
                success += 1
                await asyncio.sleep(0.05)
            except Exception:
                pass
        
        await message.answer(f"✅ تم إرسال الرسالة إلى {success} مستخدم.")

    # --- معالج الأزرار (محدث لمنع تراكم الرسائل) ---
    @dp.callback_query()
    async def handle_callbacks(callback: types.CallbackQuery):
        # إضافة زر "رجوع" للقائمة الرئيسية
        back_builder = InlineKeyboardBuilder()
        back_builder.button(text="🔙 رجوع للقائمة الرئيسية", callback_data="main_menu")

        if callback.data == "ai_service":
            await callback.message.edit_text(
                "🤖 **قسم الذكاء الاصطناعي**\n\nهنا سنقوم بربط ChatGPT أو Gemini لاحقاً.", 
                reply_markup=back_builder.as_markup(), 
                parse_mode="Markdown"
            )
        elif callback.data == "ads_service":
            await callback.message.edit_text(
                "💰 **شبكة الإعلانات**\n\nسوق الإعلانات قادم قريباً.", 
                reply_markup=back_builder.as_markup(),
                parse_mode="Markdown"
            )
        elif callback.data == "group_service":
            await callback.message.edit_text(
                "🛡️ **إدارة المجموعات**\n\nهذه الميزة ستتوفر قريباً.", 
                reply_markup=back_builder.as_markup(),
                parse_mode="Markdown"
            )
        elif callback.data == "support_service":
            await callback.message.edit_text(
                "📩 **الدعم الفني**\n\nتم تسجيل طلبك، وسيتم الرد عليك قريباً.", 
                reply_markup=back_builder.as_markup(),
                parse_mode="Markdown"
            )
        elif callback.data == "profile":
            profile_text = (
                f"👤 **حسابك**\n\n"
                f"الاسم: {callback.from_user.first_name}\n"
                f"المعرف: @{callback.from_user.username if callback.from_user.username else 'غير متوفر'}\n"
                f"ID: {callback.from_user.id}"
            )
            await callback.message.edit_text(profile_text, reply_markup=back_builder.as_markup(), parse_mode="Markdown")
            
        elif callback.data == "main_menu":
            welcome_text = (
                f"أهلاً بك يا {callback.from_user.first_name} في منصة **SAQER AI**! 🦅\n\n"
                "ذكاء يجمع الخدمات، وإعلان يصنع الفرص.\n\n"
                "الرجاء اختيار الخدمة المطلوبة من القائمة أدناه:"
            )
            await callback.message.edit_text(welcome_text, reply_markup=get_main_menu(), parse_mode="Markdown")
        
        await callback.answer()

    logging.info("✅ البوت يعمل مع نظام الإدارة، قاعدة البيانات، والواجهة التفاعلية النظيفة...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
