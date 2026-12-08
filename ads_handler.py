from aiogram import types, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import database
import config

# حالات الإعلانات
class AdStates(StatesGroup):
    waiting_for_ad_text = State()

async def setup(dp, bot):
    # 1. واجهة قسم الإعلانات
    @dp.callback_query(F.data == "ads_service")
    async def show_ads_menu(callback: types.CallbackQuery):
        async with database.aiosqlite.connect(database.DB_NAME) as db:
            async with db.execute("SELECT points, free_ad_used FROM users WHERE user_id = ?", (callback.from_user.id,)) as cursor:
                res = await cursor.fetchone()
                points = res[0] if res else 0
                free_used = res[1] if res else 0
        
        status_text = "✅ متاح" if free_used == 0 else "❌ مستخدم"
        
        text = (
            f"💰 **شبكة إعلانات SAQER**\n\n"
            f"👤 **رصيدك الحالي:** {points} نقطة\n"
            f"🎁 **الإعلان المجاني:** {status_text}\n\n"
            f"💡 **كيف تحصل على إعلان مجاني؟**\n"
            f"اجمع 100 نقطة من دعوة أصدقائك (10 نقاط لكل صديق).\n\n"
            f"👇 **اختر ما تريد:**"
        )
        
        b = InlineKeyboardBuilder()
        if points >= 100 and free_used == 0:
            b.button(text="🎁 تفعيل الإعلان المجاني", callback_data="use_free_ad")
        
        b.button(text="📝 إنشاء إعلان (مدفوع)", callback_data="buy_ad")
        b.button(text="🔗 جمع النقاط (الإحالات)", callback_data="referral_service")
        b.button(text="🔙 رجوع", callback_data="main_menu")
        b.adjust(1, 1, 1, 1)
        
        await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")
        await callback.answer()

    # 2. تفعيل الإعلان المجاني
    @dp.callback_query(F.data == "use_free_ad")
    async def use_free_ad(callback: types.CallbackQuery, state: FSMContext):
        await state.update_data(ad_type="free")
        await state.set_state(AdStates.waiting_for_ad_text)
        
        text = (
            "🎉 **تم تفعيل إعلانك المجاني!**\n\n"
            "الرجاء إرسال **نص الإعلان** الآن (الحد الأقصى 200 حرف).\n"
            "سيتم إرساله للإدارة للمراجعة قبل النشر."
        )
        b = InlineKeyboardBuilder()
        b.button(text="🔙 رجوع", callback_data="ads_service")
        await callback.message.edit_text(text, reply_markup=b.as_markup())
        await callback.answer()

    # 3. استقبال نص الإعلان
    @dp.message(AdStates.waiting_for_ad_text)
    async def process_ad_text(message: types.Message, state: FSMContext):
        ad_text = message.text
        if len(ad_text) > 200:
            await message.answer("⚠️ النص طويل جداً. الحد الأقصى 200 حرف. أرسل نصاً أقصر.")
            return
        
        # حفظ الإعلان في قاعدة البيانات
        async with database.aiosqlite.connect(database.DB_NAME) as db:
            await db.execute("INSERT INTO ads (user_id, text) VALUES (?, ?)", (message.from_user.id, ad_text))
            # إذا كان إعلاناً مجانياً، نخصم الـ 100 نقطة ونحدد free_ad_used=1
            data = await state.get_data()
            if data.get("ad_type") == "free":
                await db.execute("UPDATE users SET points = points - 100, free_ad_used = 1 WHERE user_id = ?", (message.from_user.id,))
            await db.commit()
        
        await state.clear()
        
        await message.answer("✅ **تم استلام إعلانك!**\nسيتم مراجعته من قبل الإدارة قريباً.", reply_markup=get_back_button())
        
        # إرسال إشعار للمدير مع أزرار (قبول / رفض)
        admin_b = InlineKeyboardBuilder()
        admin_b.button(text="✅ قبول ونشر", callback_data=f"approve_ad_{message.from_user.id}")
        admin_b.button(text="❌ رفض", callback_data=f"reject_ad_{message.from_user.id}")
        
        await bot.send_message(
            config.ADMIN_ID, 
            f"📢 **إعلان جديد للمراجعة**\nمن: {message.from_user.first_name}\nID: {message.from_user.id}\n\nالنص:\n{ad_text}",
            reply_markup=admin_b.as_markup()
        )

    # 4. أوامر الإدارة (قبول / رفض الإعلانات)
    @dp.callback_query(F.data.startswith("approve_ad_"))
    async def approve_ad(callback: types.CallbackQuery):
        if callback.from_user.id != config.ADMIN_ID: return
        user_id = int(callback.data.split("_")[2])
        await callback.message.edit_text("✅ تم قبول الإعلان وسيتم نشره.")
        
        # إرسال إشعار للمستخدم
        try:
            await bot.send_message(user_id, "🎉 **تمت الموافقة على إعلانك!** سيتم نشره في المنصة.")
        except: pass

    @dp.callback_query(F.data.startswith("reject_ad_"))
    async def reject_ad(callback: types.CallbackQuery):
        if callback.from_user.id != config.ADMIN_ID: return
        user_id = int(callback.data.split("_")[2])
        await callback.message.edit_text("❌ تم رفض الإعلان.")
        
        # إرسال إشعار للمستخدم
        try:
            await bot.send_message(user_id, "⚠️ **تم رفض إعلانك**، يرجى مراجعة قوانين النشر.")
        except: pass

def get_back_button():
    b = InlineKeyboardBuilder()
    b.button(text="🔙 رجوع", callback_data="main_menu")
    return b.as_markup()
