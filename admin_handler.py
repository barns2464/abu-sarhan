from aiogram import types, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
import database
import config

# --- دالة بناء لوحة التحكم الرئيسية ---
def get_admin_menu():
    b = InlineKeyboardBuilder()
    for btn in config.ADMIN_MENU:
        b.button(text=btn['text'], callback_data=btn['callback'])
    b.adjust(2, 2, 1) # ترتيب الأزرار (صفين، ثم صفين، ثم زر واحد)
    return b.as_markup()

# --- دالة الإعداد (يتم استدعاؤها من main.py تلقائياً) ---
async def setup(dp, bot):
    
    # 1. الدخول للوحة التحكم عبر الأمر /admin
    @dp.message(F.text == "/admin")
    async def open_admin_panel(message: types.Message):
        if message.from_user.id != config.ADMIN_ID:
            await message.answer("⛔ عذراً، هذا الأمر مخصص للإدارة فقط.")
            return
        
        text = (
            "👑 **مرحباً بك في لوحة تحكم SAQER AI**\n\n"
            "من هنا يمكنك إدارة المنصة بالكامل، ومتابعة كل قسم.\n"
            "👇 **اختر القسم الذي تريد مراجعته:**"
        )
        await message.answer(text, reply_markup=get_admin_menu(), parse_mode="Markdown")

    # 2. معالجة ضغطات أزرار لوحة التحكم
    @dp.callback_query(F.data.startswith("admin_"))
    async def handle_admin_callbacks(callback: types.CallbackQuery):
        # حماية إضافية: التأكد من أن الضاغط هو المدير
        if callback.from_user.id != config.ADMIN_ID:
            await callback.answer("⛔ غير مصرح لك بالدخول.", show_alert=True)
            return

        # --- قسم الإحصائيات العامة ---
        if callback.data == "admin_stats":
            async with database.aiosqlite.connect(database.DB_NAME) as db:
                async with db.execute("SELECT COUNT(*) FROM users") as c: users_count = (await c.fetchone())[0]
                async with db.execute("SELECT COUNT(*) FROM ads") as c: ads_count = (await c.fetchone())[0]
                async with db.execute("SELECT COUNT(*) FROM ads WHERE status = 'pending_payment'") as c: pending_ads = (await c.fetchone())[0]
            
            text = (
                f"📊 **الإحصائيات العامة للمنصة**\n\n"
                f"👥 **إجمالي المستخدمين:** {users_count}\n"
                f"📢 **إجمالي الإعلانات:** {ads_count}\n"
                f"⏳ **إعلانات قيد المراجعة:** {pending_ads}\n\n"
                f"*(ملاحظة: يتم تحديث هذه الأرقام مباشرة من قاعدة البيانات).*"
            )
            
            b = InlineKeyboardBuilder()
            b.button(text="🔄 تحديث الإحصائيات", callback_data="admin_stats")
            b.button(text="🔙 رجوع للوحة التحكم", callback_data="admin_home")
            b.adjust(1, 1)
            
            await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")

        # --- قسم إدارة الإعلانات ---
        elif callback.data == "admin_ads":
            text = (
                "📢 **إدارة الإعلانات**\n\n"
                "هنا ستظهر لك الإعلانات المعلقة (التي تنتظر الدفع أو الموافقة).\n"
                "حالياً، يتم إرسال الإعلانات إليك مباشرة عند إرسال المستخدم للإيصال."
            )
            b = InlineKeyboardBuilder()
            b.button(text="🔙 رجوع للوحة التحكم", callback_data="admin_home")
            await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")

        # --- قسم إدارة المستخدمين ---
        elif callback.data == "admin_users":
            text = (
                "👥 **إدارة المستخدمين**\n\n"
                "سيتم إضافة خيارات هنا للبحث عن مستخدم، حظره، أو تعديل نقاطه."
            )
            b = InlineKeyboardBuilder()
            b.button(text="🔙 رجوع للوحة التحكم", callback_data="admin_home")
            await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")

        # --- قسم إعدادات البوت ---
        elif callback.data == "admin_settings":
            text = (
                "⚙️ **إعدادات البوت**\n\n"
                "من هنا يمكنك لاحقاً تعديل:\n"
                "• رسائل الترحيب.\n"
                "• قنوات الاشتراك الإجباري.\n"
                "• أسعار الإعلانات."
            )
            b = InlineKeyboardBuilder()
            b.button(text="🔙 رجوع للوحة التحكم", callback_data="admin_home")
            await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")

        # --- العودة للوحة التحكم الرئيسية ---
        elif callback.data == "admin_home":
            text = "👑 **لوحة تحكم SAQER AI**\n\nاختر القسم الذي تريد مراجعته:"
            await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="Markdown")

        await callback.answer()
