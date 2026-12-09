import asyncio
import logging
import os
import threading
import importlib
import pkgutil
from http.server import BaseHTTPRequestHandler, HTTPServer

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, CommandObject
from aiogram.fsm.storage.memory import MemoryStorage

import config
import database
import menu

logging.basicConfig(level=logging.INFO)

# --- سيرفر وهمي لـ Render ---
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"OK")
def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), HealthHandler).serve_forever()

async def update_bot_description(bot: Bot):
    try:
        async with database.aiosqlite.connect(database.DB_NAME) as db:
            async with db.execute("SELECT COUNT(*) FROM users") as c: users = (await c.fetchone())[0]
        await bot.set_my_description(description=f"🦅 SAQER AI | 👥 المستخدمين: {users}")
    except: pass

async def main():
    threading.Thread(target=run_health_server, daemon=True).start()
    await database.init_db()

    bot = Bot(token=config.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    await update_bot_description(bot)

    # --- 1. التحميل التلقائي لكل الأقسام (Modules) ---
    # سيقوم بالبحث داخل مجلد modules عن أي ملف ينتهي بـ _main.py
    import modules # تأكد من وجود مجلد modules وبه ملف __init__.py فارغ
    
    for _, module_name, _ in pkgutil.walk_packages(modules.__path__, modules.__name__ + '.'):
        if module_name.endswith('_main'):
            try:
                module = importlib.import_module(module_name)
                if hasattr(module, 'setup'):
                    await module.setup(dp, bot)
                    logging.info(f"✅ تم تحميل: {module_name}")
            except Exception as e:
                logging.error(f"❌ خطأ في {module_name}: {e}")

    # --- 2. الأوامر الأساسية ---
    @dp.message(CommandStart())
    async def cmd_start(message: types.Message, command: CommandObject):
        ref_by = None
        if command.args and command.args.startswith("ref_"):
            try: ref_by = int(command.args.split("_")[1])
            except: pass
        
        await database.add_user(message.from_user.id, message.from_user.first_name, message.from_user.username, ref_by=ref_by)
        await message.answer(menu.WELCOME_TEXT, reply_markup=menu.get_main_menu(), parse_mode="Markdown")

    @dp.callback_query(F.data == "main_menu")
    async def back_to_main(callback: types.CallbackQuery):
        try:
            await callback.message.edit_text(menu.WELCOME_TEXT, reply_markup=menu.get_main_menu(), parse_mode="Markdown")
        except:
            await callback.message.answer(menu.WELCOME_TEXT, reply_markup=menu.get_main_menu(), parse_mode="Markdown")
        await callback.answer()

    logging.info("✅ SAQER AI يعمل الآن...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
