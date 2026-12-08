import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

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

# --- دالة التشغيل الرئيسية ---
async def main():
    # تشغيل السيرفر الوهمي
    threading.Thread(target=run_health_server, daemon=True).start()
    
    # تهيئة قاعدة البيانات
    await database.init_db()

    bot = Bot(token=config.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # هنا سنستدعي الأقسام لاحقاً
    # from handlers import start_handler, ads_handler ...
    # dp.include_router(...)

    logging.info("✅ SAQER AI يعمل الآن...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
