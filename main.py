import asyncio
import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, CommandObject
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.keyboard import InlineKeyboardBuilder

import config
import database

logging.basicConfig(level=logging.INFO)

# --- سيرفر وهمي لـ Render ---
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"OK")
def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), HealthHandler).serve_forever()

# --- القائمة الرئيسية ---
def get_main_menu():
    b = InlineKeyboardBuilder()
    b.button(text="🤖 الذكاء الاصطناعي", callback_data="ai_service")
    b.button(text="💰 شبكة الإعلانات", callback_data="ads_service")
    b.button(text="🛡️ إدارة المجموعات", callback_data="group_service")
    b.button(text="📩 الدعم الفني", callback_data="support_service")
    b.button(text="🔗 الإحالات والنقاط", callback_data="referral_service")
    b.button(text="🎮 الألعاب", callback_data="games_service")
    b.button(text="🎉 الفعاليات", callback_data="events_service")
    b.button(text="🔔 الاشتراك الإجباري", callback_data="forcesub_service")
    b.button(text="👨‍💻 تواصل مع المطور", callback_data="contact_dev")
    b.button(text="👤 حسابي", callback_data="profile")
    b.adjust(2, 2, 2, 2, 1, 1)
    return b.as_markup()

def get_back_button():
    b = InlineKeyboardBuilder()
    b.button(text="🔙 رجوع للقائمة الرئيسية", callback_data="main_menu")
    return b.as_markup()

# --- دالة تحديث وصف البوت (تظهر في صفحة البوت ونتائج البحث) ---
async def update_bot_description(bot: Bot):
    try:
        async with database.aiosqlite.connect(database.DB_NAME) as db:
            async with db.execute("SELECT COUNT(*) FROM users") as c: users = (await c.fetchone())[0]
            async with db.execute("SELECT SUM(referrals) FROM users") as c: refs = (await c.fetchone())[0] or 0
        
        description = f"🦅 منصة SAQER AI | 👥 المستخدمين: {users} | 🔗 الإحالات: {refs}\n💰 إعلانات | 🤖 ذكاء اصطناعي | 🔗 نقاط"
        await bot.set_my_description(description=description)
        logging.info("✅ تم تحديث وصف البوت.")
    except Exception as e:
        logging.error(f"❌ فشل تحديث الوصف: {e}")

# --- نص الترحيب الجذاب ---
WELCOME_TEXT = (
    "🦅 **أهلاً بك في منصة SAQER AI!**\n\n"
    "✨ *ذكاء يجمع الخدمات، وإعلان يصنع الفرص.*\n\n"
    "🚀 **ماذا يمكنك أن تفعل هنا؟**\n"
    "• 💰 **شبكة إعلانات** متكاملة تنشر إعلانك للآلاف.\n"
    "• 🤖 **ذكاء اصطناعي** يجيب على أسئلتك ويكتب لك.\n"
    "• 🎁 **اجمع النقاط** من دعوة أصدقائك، واحصل على إعلانك الأول مجاناً!\n"
    "• 🛡️ **أدوات إدارة** متطورة لمجموعاتك وقنواتك.\n\n"
    "👇 **اختر الخدمة التي تريدها من القائمة أدناه:**"
)

# --- دالة التشغيل الرئيسية ---
async def main():
    threading.Thread(target=run_health_server, daemon=True).start()
    await database.init_db()

    bot = Bot(token=config.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # تحديث وصف البوت عند التشغيل
    await update_bot_description(bot)

    @dp.message(CommandStart())
    async def cmd_start(message: types.Message, command: CommandObject):
        ref_by = None
        if command.args and command.args.startswith("ref_"):
            try: ref_by = int(command.args.split("_")[1])
            except: pass
        
        await database.add_user(message.from_user.id, message.from_user.first_name, message.from_user.username, ref_by=ref_by)
        # تحديث الوصف بعد تسجيل مستخدم جديد
        await update_bot_description(bot)
        
        await message.answer(WELCOME_TEXT, reply_markup=get_main_menu(), parse_mode="Markdown")

    @dp.callback_query()
    async def handle_callbacks(callback: types.CallbackQuery):
        if callback.data == "main_menu":
            try:
                await callback.message.edit_text(WELCOME_TEXT, reply_markup=get_main_menu(), parse_mode="Markdown")
            except Exception:
                await callback.message.answer(WELCOME_TEXT, reply_markup=get_main_menu(), parse_mode="Markdown")
            return

        titles = {
            "ai_service": "🤖 **الذكاء الاصطناعي**\n\n(قيد التطوير - قريباً جداً)",
            "ads_service": "💰 **شبكة الإعلانات**\n\n(قيد التطوير - قريباً جداً)",
            "group_service": "🛡️ **إدارة المجموعات**\n\n(قيد التطوير - قريباً جداً)",
            "support_service": "📩 **الدعم الفني**\n\n(قيد التطوير - قريباً جداً)",
            "games_service": "🎮 **الألعاب**\n\n(قيد التطوير - قريباً جداً)",
            "events_service": "🎉 **الفعاليات**\n\n(قيد التطوير - قريباً جداً)",
            "forcesub_service": "🔔 **الاشتراك الإجباري**\n\n(قيد التطوير - قريباً جداً)",
            "contact_dev": f"👨‍💻 **تواصل مع المطور**\n\n{config.DEV_NAME}\nمعرف: {config.DEV_ID}"
        }

        if callback.data in titles:
            await callback.message.edit_text(titles[callback.data], reply_markup=get_back_button(), parse_mode="Markdown")
        elif callback.data == "referral_service":
            from referral_handler import show_referral_menu
            bot_username = (await bot.get_me()).username
            await show_referral_menu(callback.message, bot_username, callback.from_user.id)
        elif callback.data == "profile":
            async with database.aiosqlite.connect(database.DB_NAME) as db:
                async with db.execute("SELECT points, referrals FROM users WHERE user_id = ?", (callback.from_user.id,)) as cursor:
                    res = await cursor.fetchone()
                    points = res[0] if res else 0
                    referrals = res[1] if res else 0
            profile_text = f"👤 **حسابك**\n\nالاسم: {callback.from_user.first_name}\nID: {callback.from_user.id}\n💰 النقاط: {points}\n👥 الإحالات: {referrals}"
            await callback.message.edit_text(profile_text, reply_markup=get_back_button(), parse_mode="Markdown")
        
        await callback.answer()

    logging.info("✅ SAQER AI يعمل الآن مع كل الأقسام والإحصائيات...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
