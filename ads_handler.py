from aiogram import types, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import database
import config
import json

# --- الحالات (States) ---
class AdStates(StatesGroup):
    choosing_type = State()
    entering_title = State()
    entering_description = State()
    entering_link = State()
    preview = State()
    waiting_for_receipt = State()

# --- دالة الإعداد ---
async def setup(dp, bot):
    
    # 1. القائمة الرئيسية للإعلانات
    @dp.callback_query(F.data == "ads_service")
    async def show_ads_menu(callback: types.CallbackQuery):
        async with database.aiosqlite.connect(database.DB_NAME) as db:
            async with db.execute("SELECT points, has_used_free_ad FROM users WHERE user_id = ?", (callback.from_user.id,)) as cursor:
                res = await cursor.fetchone()
                points = res[0] if res else 0
                free_used = res[1] if res else 0
        
        status_text = "✅ متاح" if free_used == 0 else "❌ مستخدم"
        
        text = (
            f"💰 **شبكة إعلانات SAQER**\n\n"
            f"👤 **رصيدك الحالي:** {points} نقطة\n"
            f"🎁 **الإعلان المجاني:** {status_text}\n\n"
            f"👇 **اختر ما تريد:**"
        )
        
        b = InlineKeyboardBuilder()
        b.button(text="📝 إنشاء إعلان جديد", callback_data="create_new_ad")
        b.button(text="📊 إعلاناتي", callback_data="my_ads")
        b.button(text="🔗 جمع النقاط", callback_data="referral_service")
        b.button(text="🔙 رجوع", callback_data="main_menu")
        b.adjust(1, 1, 1, 1)
        
        await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")
        await callback.answer()

    # 2. اختيار نوع الإعلان
    @dp.callback_query(F.data == "create_new_ad")
    async def start_ad_creation(callback: types.CallbackQuery, state: FSMContext):
        await state.set_state(AdStates.choosing_type)
        text = "📝 **اختر نوع الإعلان:**"
        b = InlineKeyboardBuilder()
        b.button(text="🛒 إعلان تجاري", callback_data="type_commercial")
        b.button(text="👥 إعلان مجموعة", callback_data="type_group")
        b.button(text="📢 إعلان قناة", callback_data="type_channel")
        b.button(text="🔙 إلغاء", callback_data="ads_service")
        b.adjust(1, 1, 1, 1)
        await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")
        await callback.answer()

    # 3. استقبال النوع والبدء بالعنوان
    @dp.callback_query(F.data.startswith("type_"))
    async def process_type(callback: types.CallbackQuery, state: FSMContext):
        ad_type = callback.data.split("_")[1]
        await state.update_data(ad_type=ad_type)
        await state.set_state(AdStates.entering_title)
        
        type_names = {"commercial": "التجاري", "group": "المجموعة", "channel": "القناة"}
        text = f"✅ اخترت إعلان **{type_names[ad_type]}**.\n\nالخطوة 1: أرسل **العنوان** أو اسم النشاط/المجموعة/القناة:"
        b = InlineKeyboardBuilder()
        b.button(text="🔙 إلغاء", callback_data="ads_service")
        await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")
        await callback.answer()

    # 4. استقبال العنوان
    @dp.message(AdStates.entering_title)
    async def process_title(message: types.Message, state: FSMContext):
        await state.update_data(title=message.text)
        await state.set_state(AdStates.entering_description)
        
        text = "✅ تم حفظ العنوان.\n\nالخطوة 2: أرسل **الوصف** أو النص المختصر للإعلان:"
        b = InlineKeyboardBuilder()
        b.button(text="🔙 إلغاء", callback_data="ads_service")
        await message.answer(text, reply_markup=b.as_markup(), parse_mode="Markdown")

    # 5. استقبال الوصف
    @dp.message(AdStates.entering_description)
    async def process_description(message: types.Message, state: FSMContext):
        await state.update_data(description=message.text)
        await state.set_state(AdStates.entering_link)
        
        text = "✅ تم حفظ الوصف.\n\nالخطوة 3: أرسل **الرابط** (رابط المتجر، المجموعة، القناة، أو وسيلة التواصل):"
        b = InlineKeyboardBuilder()
        b.button(text="🔙 إلغاء", callback_data="ads_service")
        await message.answer(text, reply_markup=b.as_markup(), parse_mode="Markdown")

    # 6. استقبال الرابط والمعاينة
    @dp.message(AdStates.entering_link)
    async def process_link(message: types.Message, state: FSMContext):
        await state.update_data(link=message.text)
        await state.set_state(AdStates.preview)
        
        data = await state.get_data()
        preview_text = (
            f"🔍 **معاينة الإعلان النهائي**\n\n"
            f"📌 **النوع:** {data['ad_type']}\n"
            f"📝 **العنوان:** {data['title']}\n"
            f"📄 **الوصف:** {data['description']}\n"
            f"🔗 **الرابط:** {data['link']}\n\n"
            f"هل أنت موافق على هذا الإعلان؟"
        )
        
        b = InlineKeyboardBuilder()
        b.button(text="✅ اعتماد ومتابعة للدفع", callback_data="confirm_ad_preview")
        b.button(text="✏️ تعديل", callback_data="create_new_ad")
        b.button(text="🔙 إلغاء", callback_data="ads_service")
        b.adjust(1, 1, 1)
        
        await message.answer(preview_text, reply_markup=b.as_markup(), parse_mode="Markdown")

    # 7. تأكيد الإعلان والتحويل للدفع
    @dp.callback_query(F.data == "confirm_ad_preview")
    async def confirm_preview(callback: types.CallbackQuery, state: FSMContext):
        data = await state.get_data()
        # لا نمسح الحالة هنا لأننا سنحتاج البيانات عند استقبال الإيصال
        await state.set_state(AdStates.waiting_for_receipt)
        
        # حفظ الإعلان في قاعدة البيانات (كمسودة)
        async with database.aiosqlite.connect(database.DB_NAME) as db:
            ad_json = json.dumps(data)
            await db.execute("INSERT INTO ads (user_id, ad_type, ad_data, status) VALUES (?, ?, ?, ?)", 
                             (callback.from_user.id, data['ad_type'], ad_json, 'pending_payment'))
            await db.commit()
        
        text = (
            "💳 **الخطوة الأخيرة: الدفع**\n\n"
            "تم حفظ إعلانك بنجاح.\n"
            "يرجى تحويل مبلغ **5000 ريال يمني** (أو ما يعادله) إلى الحساب التالي:\n\n"
            "🏦 **بنك الكريمي للتمويل الأصغر الإسلامي**\n"
            "👤 **الاسم:** هيثم صالح سرحان عوض\n"
            "🔢 **رقم الحساب (جاري - مأرب):** `3160318766`\n"
            "🔢 **رقم الحساب (جاري - صنعاء):** `3067579142`\n\n"
            "بعد التحويل، يرجى إرسال **صورة الإيصال** هنا."
        )
        b = InlineKeyboardBuilder()
        b.button(text="🔙 رجوع", callback_data="main_menu")
        await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")
        await callback.answer()

    # 8. استقبال صورة الإيصال (المرحلة الثالثة)
    @dp.message(AdStates.waiting_for_receipt, F.photo)
    async def process_receipt(message: types.Message, state: FSMContext):
        data = await state.get_data()
        await state.clear()
        
        photo_id = message.photo[-1].file_id
        
        # إرسال الإعلان والايصال للمدير
        admin_b = InlineKeyboardBuilder()
        admin_b.button(text="✅ تأكيد الدفع ونشر الإعلان", callback_data=f"approve_ad_{message.from_user.id}")
        admin_b.button(text="❌ رفض الإعلان", callback_data=f"reject_ad_{message.from_user.id}")
        
        # تجهيز نص الإعلان للمدير
        ad_details = (
            f"📢 **إعلان جديد للمراجعة**\n\n"
            f"👤 **من:** {message.from_user.first_name} (ID: {message.from_user.id})\n"
            f"📌 **النوع:** {data.get('ad_type', 'غير محدد')}\n"
            f"📝 **العنوان:** {data.get('title', 'غير محدد')}\n"
            f"📄 **الوصف:** {data.get('description', 'غير محدد')}\n"
            f"🔗 **الرابط:** {data.get('link', 'غير محدد')}\n\n"
            f"👆 يرجى مراجعة الإيصال المرفق والتأكد من التحويل."
        )
        
        # إرسال الصورة مع النص للمدير
        await bot.send_photo(
            config.ADMIN_ID,
            photo=photo_id,
            caption=ad_details,
            reply_markup=admin_b.as_markup(),
            parse_mode="Markdown"
        )
        
        await message.answer("✅ تم استلام الإيصال بنجاح.\nسيتم مراجعة إعلانك من قبل الإدارة ونشره قريباً.")

    # 9. أوامر الإدارة (قبول / رفض)
    @dp.callback_query(F.data.startswith("approve_ad_"))
    async def approve_ad(callback: types.CallbackQuery):
        if callback.from_user.id != config.ADMIN_ID: return
        user_id = int(callback.data.split("_")[2])
        
        # تحديث حالة الإعلان في قاعدة البيانات (اختياري، يمكن إضافته لاحقاً)
        
        await callback.message.edit_caption(caption="✅ **تم قبول الإعلان ونشره بنجاح.**")
        try:
            await bot.send_message(user_id, "🎉 **تم تأكيد دفعك ونشر إعلانك بنجاح!** شكراً لثقتك بمنصة SAQER AI.")
        except Exception as e:
            print(f"Error sending message to user: {e}")

    @dp.callback_query(F.data.startswith("reject_ad_"))
    async def reject_ad(callback: types.CallbackQuery):
        if callback.from_user.id != config.ADMIN_ID: return
        user_id = int(callback.data.split("_")[2])
        
        await callback.message.edit_caption(caption="❌ **تم رفض الإعلان.**")
        try:
            await bot.send_message(user_id, "⚠️ **تم رفض إعلانك.**\nيرجى التأكد من صحة الإيصال أو مراجعة قوانين النشر.")
        except Exception as e:
            print(f"Error sending message to user: {e}")

    # 10. صفحة "إعلاناتي"
    @dp.callback_query(F.data == "my_ads")
    async def my_ads(callback: types.CallbackQuery):
        text = "📊 **إعلاناتي**\n\nلا توجد إعلانات حالياً. (سيتم تطوير هذه الصفحة لاحقاً)."
        b = InlineKeyboardBuilder()
        b.button(text="🔙 رجوع", callback_data="ads_service")
        await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")
        await callback.answer()
