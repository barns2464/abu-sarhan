import os
import asyncio
import logging
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import aiosqlite

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

logging.basicConfig(level=logging.INFO)
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 799886198 # تأكد أن هذا هو معرفك الصحيح

# --- سيرفر وهمي لـ Render ---
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"OK")
def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), HealthHandler).serve_forever()

# --- قاعدة البيانات ---
async def init_db():
    async with aiosqlite.connect("saqer.db") as db:
        await db.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, first_name TEXT)")
        await db.execute("CREATE TABLE IF NOT EXISTS ads (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, text TEXT, status TEXT DEFAULT 'pending')")
        await db.execute("CREATE TABLE IF NOT EXISTS tickets (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, message TEXT, status TEXT DEFAULT 'open')")
        await db.commit()

async def add_user(uid, fname):
    async with aiosqlite.connect("saqer.db") as db:
        await db.execute("INSERT OR IGNORE INTO users (user_id, first_name) VALUES (?, ?)", (uid, fname))
        await db.commit()

# --- الحالات (FSM) ---
class BotStates(StatesGroup):
    ai_chat = State()
    ad_text = State()
    support_msg = State()
    admin_reply = State()

# --- لوحات المفاتيح ---
def get_main_menu():
    b = InlineKeyboardBuilder()
    b.button(text="🤖 الذكاء الاصطناعي", callback_data="ai_service")
    b.button(text="💰 شبكة الإعلانات", callback_data="ads_service")
    b.button(text="🛡️ إدارة المجموعات", callback_data="group_service")
    b.button(text="📩 الدعم الفني", callback_data="support_service")
    b.button(text="👤 حسابي", callback_data="profile")
    b.adjust(2, 2, 1)
    return b.as_markup()

def get_back_button():
    b = InlineKeyboardBuilder()
    b.button(text="🔙 رجوع", callback_data="main_menu")
    return b.as_markup()

def get_ads_menu():
    b = InlineKeyboardBuilder()
    b.button(text="📝 إضافة إعلان", callback_data="add_ad")
    b.button(text="📊 إحصائيات", callback_data="ad_stats")
    b.button(text="🔙 رجوع", callback_data="main_menu")
    b.adjust(1, 1, 1)
    return b.as_markup()

def get_admin_ad_buttons(ad_id):
    b = InlineKeyboardBuilder()
    b.button(text="✅ قبول ونشر", callback_data=f"approve_ad_{ad_id}")
    b.button(text="❌ رفض", callback_data=f"reject_ad_{ad_id}")
    return b.as_markup()

# --- الدوال الرئيسية ---
async def main():
    threading.Thread(target=run_health_server, daemon=True).start()
    await init_db()
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def cmd_start(message: types.Message):
        await add_user(message.from_user.id, message.from_user.first_name)
        await message.answer(f"أهلاً بك يا {message.from_user.first_name} في **SAQER AI**! 🦅\nاختر من القائمة:", reply_markup=get_main_menu(), parse_mode="Markdown")

    # --- أوامر الإدارة ---
    @dp.message(Command("stats"))
    async def cmd_stats(message: types.Message):
        if message.from_user.id != ADMIN_ID: return
        async with aiosqlite.connect("saqer.db") as db:
            async with db.execute("SELECT COUNT(*) FROM users") as c: u = (await c.fetchone())[0]
            async with db.execute("SELECT COUNT(*) FROM ads") as c: a = (await c.fetchone())[0]
            async with db.execute("SELECT COUNT(*) FROM tickets") as c: t = (await c.fetchone())[0]
        await message.answer(f"📊 **إحصائيات المنصة**\n\n👥 المستخدمين: {u}\n📢 الإعلانات: {a}\n📩 التذاكر: {t}")

    @dp.message(Command("broadcast"))
    async def cmd_broadcast(message: types.Message):
        if message.from_user.id != ADMIN_ID: return
        text = message.text.replace("/broadcast", "").strip()
        if not text: return
        async with aiosqlite.connect("saqer.db") as db:
            async with db.execute("SELECT user_id FROM users") as c: users = await c.fetchall()
        success = 0
        for u in users:
            try: await bot.send_message(u[0], text); success += 1; await asyncio.sleep(0.05)
            except: pass
        await message.answer(f"✅ تم الإرسال لـ {success} مستخدم.")

    # --- معالج الأزرار ---
    @dp.callback_query()
    async def handle_callbacks(callback: types.CallbackQuery, state: FSMContext):
        await state.clear()
        
        if callback.data == "main_menu":
            await callback.message.edit_text("اختر من القائمة:", reply_markup=get_main_menu())
        elif callback.data == "ai_service":
            await state.set_state(BotStates.ai_chat)
            await callback.message.edit_text("🤖 **الذكاء الاصطناعي**\n\nأرسل سؤالك الآن:", reply_markup=get_back_button())
        elif callback.data == "ads_service":
            await callback.message.edit_text("💰 **شبكة الإعلانات**\n\nمرحباً بك في السوق:", reply_markup=get_ads_menu())
        elif callback.data == "add_ad":
            await state.set_state(BotStates.ad_text)
            await callback.message.edit_text("📝 أرسل نص الإعلان الآن:", reply_markup=get_back_button())
        elif callback.data == "ad_stats":
            await callback.message.edit_text("📊 **إحصائيات الإعلانات**\n\nلا توجد حملات نشطة.", reply_markup=get_ads_menu())
        elif callback.data == "group_service":
            await callback.message.edit_text("🛡️ **إدارة المجموعات**\n\nأضف البوت لمجموعتك.", reply_markup=get_back_button())
        elif callback.data == "support_service":
            await state.set_state(BotStates.support_msg)
            await callback.message.edit_text("📩 **الدعم الفني**\n\nاكتب رسالتك:", reply_markup=get_back_button())
        elif callback.data == "profile":
            await callback.message.edit_text(f"👤 **حسابك**\n\nالاسم: {callback.from_user.first_name}\nID: {callback.from_user.id}", reply_markup=get_back_button())
        
        # أوامر الإدارة (قبول/رفض الإعلانات)
        elif callback.data.startswith("approve_ad_"):
            if callback.from_user.id != ADMIN_ID: return
            ad_id = callback.data.split("_")[2]
            async with aiosqlite.connect("saqer.db") as db:
                await db.execute("UPDATE ads SET status = 'approved' WHERE id = ?", (ad_id,))
                await db.commit()
            await callback.message.edit_text("✅ تم قبول الإعلان ونشره.")
        elif callback.data.startswith("reject_ad_"):
            if callback.from_user.id != ADMIN_ID: return
            await callback.message.edit_text("❌ تم رفض الإعلان.")

        await callback.answer()

    # --- استقبال النصوص (بناءً على الحالة) ---
    @dp.message(BotStates.ai_chat)
    async def process_ai(message: types.Message, state: FSMContext):
        await message.answer("🧠 (قريباً سيتم ربط الذكاء الاصطناعي هنا)", reply_markup=get_main_menu())
        await state.clear()

    @dp.message(BotStates.ad_text)
    async def process_ad(message: types.Message, state: FSMContext):
        await state.clear()
        async with aiosqlite.connect("saqer.db") as db:
            cursor = await db.execute("INSERT INTO ads (user_id, text) VALUES (?, ?)", (message.from_user.id, message.text))
            ad_id = cursor.lastrowid
            await db.commit()
        await message.answer("✅ تم استلام إعلانك! جاري المراجعة.", reply_markup=get_main_menu())
        # إرسال للمدير مع أزرار
        await bot.send_message(ADMIN_ID, f"📢 **إعلان جديد** من {message.from_user.first_name}:\n\n{message.text}", reply_markup=get_admin_ad_buttons(ad_id))

    @dp.message(BotStates.support_msg)
    async def process_support(message: types.Message, state: FSMContext):
        await state.clear()
        async with aiosqlite.connect("saqer.db") as db:
            await db.execute("INSERT INTO tickets (user_id, message) VALUES (?, ?)", (message.from_user.id, message.text))
            await db.commit()
        await message.answer("✅ تم تسجيل رسالتك.", reply_markup=get_main_menu())
        await bot.send_message(ADMIN_ID, f"📩 **تذكرة جديدة** من {message.from_user.first_name}:\n\n{message.text}")

    logging.info("✅ البوت يعمل بكامل أقسامه...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
