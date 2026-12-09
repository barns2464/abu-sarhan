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
    entering_image = State() # حالة جديدة للصورة
    preview = State()
    waiting_for_receipt = State()
    editing_field = State() # حالة جديدة للتعديل

# --- دالة الإعداد ---
async def setup(dp, bot):
    
    # دالة مساعدة لعرض المعاينة
    async def show_preview(message_obj, state: FSMContext):
        data = await state.get_data()
        await state.set_state(AdStates.preview)
        
        # إضافة تنبيه إذا كان الإعلان تجارياً ولا توجد صورة
        image_status = "✅ مرفقة" if data.get('image') else "❌ لا توجد (مطلوبة للتجاري)"
        
        preview_text = (
            f"🔍 **معاينة الإعلان النهائي**\n\n"
            f"📌 **النوع:** {data.get('ad_type', 'غير محدد')}\n"
            f"📝 **العنوان:** {data.get('title', 'غير محدد')}\n"
            f"📄 **الوصف:** {data.get('description', 'غير محدد')}\n"
            f"🔗 **الرابط:** {data.get('link', 'غير محدد')}\n"
            f"🖼️ **الصورة:** {image_status}\n\n"
            f"هل أنت موافق على هذا الإعلان؟"
        )
        
        b = InlineKeyboardBuilder()
        b.button(text="✅ اعتماد ومتابعة للدفع", callback_data="confirm_ad_preview")
        b.button(text="✏️ تعديل", callback_data="edit_ad_menu") # زر تعديل جديد
        b.button(text="🔙 إلغاء", callback_data="ads_service")
        b.adjust(1, 1, 1)
        
        if isinstance(message_obj, types.Message):
            await message_obj.answer(preview_text, reply_markup=b.as_markup(), parse_mode="Markdown")
        else:
            await message_obj.message.edit_text(preview_text, reply_markup=b.as_markup(), parse_mode="Markdown")

    # 1. القائمة الرئيسية للإعلانات
    @dp.callback_query(F.data == "ads_service")
    async def show_ads_menu(callback: types.CallbackQuery, state: FSMContext):
        await state.clear() # تنظيف أي حالة سابقة
        async with database.aiosqlite.connect(database.DB_NAME) as db:
            async with db.execute("SELECT points, has_used_free_ad FROM users WHERE user_id = ?", (callback.from_user.id,)) as cursor:
                res = await cursor.fetchone()
                points = res[0] if res else 0
                free_used = res[1] if res else 0
        
        status_text = "✅ متاح" if free_used == 0 else "❌ مستخدم"
        text = f"💰 **شبكة إعلانات SAQER**\n\n👤 **رصيدك:** {points} نقطة\n🎁 **الإعلان المجاني:** {status_text}\n\n👇 **اختر ما تريد:**"
        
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
        text = f"✅ اخترت إعلان **{type_names[ad_type]}**.\n\nالخطوة 1: أرسل **العنوان** أو اسم النشاط:"
        b = InlineKeyboardBuilder()
        b.button(text="🔙 إلغاء", callback_data="ads_service")
        await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")
        await callback.answer()

    # 4. استقبال العنوان
    @dp.message(AdStates.entering_title)
    async def process_title(message: types.Message, state: FSMContext):
        await state.update_data(title=message.text)
        await state.set_state(AdStates.entering_description)
        text = "✅ تم حفظ العنوان.\n\nالخطوة 2: أرسل **الوصف** المختصر:"
        b = InlineKeyboardBuilder()
        b.button(text="🔙 إلغاء", callback_data="ads_service")
        await message.answer(text, reply_markup=b.as_markup(), parse_mode="Markdown")

    # 5. استقبال الوصف
    @dp.message(AdStates.entering_description)
    async def process_description(message: types.Message, state: FSMContext):
        await state.update_data(description=message.text)
        await state.set_state(AdStates.entering_link)
        text = "✅ تم حفظ الوصف.\n\nالخطوة 3: أرسل **الرابط**:"
        b = InlineKeyboardBuilder()
        b.button(text="🔙 إلغاء", callback_data="ads_service")
        await message.answer(text, reply_markup=b.as_markup(), parse_mode="Markdown")

    # 6. استقبال الرابط (والتحقق من الحاجة للصورة)
    @dp.message(AdStates.entering_link)
    async def process_link(message: types.Message, state: FSMContext):
        await state.update_data(link=message.text)
        data = await state.get_data()
        
        # إذا كان الإعلان تجارياً، نطلب صورة
        if data.get('ad_type') == 'commercial':
            await state.set_state(AdStates.entering_image)
            text = "✅ تم حفظ الرابط.\n\n🖼️ **الخطوة 4 (للتجاري):** أرسل صورة الإعلان (شعار المتجر أو صورة المنتج):"
            b = InlineKeyboardBuilder()
            b.button(text="⏭️ تخطي (بدون صورة)", callback_data="skip_image")
            b.button(text="🔙 إلغاء", callback_data="ads_service")
            b.adjust(1, 1)
            await message.answer(text, reply_markup=b.as_markup(), parse_mode="Markdown")
        else:
            # إذا لم يكن تجارياً، ننتقل للمعاينة مباشرة
            await show_preview(message, state)

    # 7. استقبال الصورة للإعلان التجاري
    @dp.message(AdStates.entering_image, F.photo)
    async def process_image(message: types.Message, state: FSMContext):
        await state.update_data(image=message.photo[-1].file_id)
        await show_preview(message, state)

    @dp.callback_query(F.data == "skip_image")
    async def skip_image(callback: types.CallbackQuery, state: FSMContext):
        await show_preview(callback, state)

    # 8. قائمة التعديل الانتقائي
    @dp.callback_query(F.data == "edit_ad_menu")
    async def edit_ad_menu(callback: types.CallbackQuery, state: FSMContext):
        text = "✏️ **تعديل الإعلان**\n\nأي حقل تريد تعديله؟"
        b = InlineKeyboardBuilder()
        b.button(text="📝 تعديل العنوان", callback_data="edit_title")
        b.button(text="📄 تعديل الوصف", callback_data="edit_desc")
        b.button(text="🔗 تعديل الرابط", callback_data="edit_link")
        b.button(text="🖼️ تعديل الصورة", callback_data="edit_image")
        b.button(text="🔙 إلغاء", callback_data="confirm_ad_preview") # العودة للمعاينة
        b.adjust(2, 2, 1)
        await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")
        await callback.answer()

    # 9. استقبال التعديلات
    @dp.callback_query(F.data.startswith("edit_"))
    async def process_edit(callback: types.CallbackQuery, state: FSMContext):
        field = callback.data.split("_")[1]
        await state.update_data(edit_field=field)
        await state.set_state(AdStates.editing_field)
        
        field_names = {"title": "العنوان", "desc": "الوصف", "link": "الرابط", "image": "الصورة"}
        text = f"📝 أرسل **{field_names[field]}** الجديد الآن:"
        await callback.message.edit_text(text)
        await callback.answer()

    @dp.message(AdStates.editing_field)
    async def receive_edit(message: types.Message, state: FSMContext):
        data = await state.get_data()
        field = data.get('edit_field')
        
        if field == "title":
            await state.update_data(title=message.text)
        elif field == "desc":
            await state.update_data(description=message.text)
        elif field == "link":
            await state.update_data(link=message.text)
        elif field == "image" and message.photo:
            await state.update_data(image=message.photo[-1].file_id)
        
        await show_preview(message, state)

    # 10. تأكيد الإعلان والتحويل للدفع
    @dp.callback_query(F.data == "confirm_ad_preview")
    async def confirm_preview(callback: types.CallbackQuery, state: FSMContext):
        data = await state.get_data()
        await state.set_state(AdStates.waiting_for_receipt)
        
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
            "🔢 **رقم الحساب (مأرب):** `3160318766`\n"
            "🔢 **رقم الحساب (صنعاء):** `3067579142`\n\n"
            "بعد التحويل، أرسل **صورة الإيصال** هنا."
        )
        b = InlineKeyboardBuilder()
        b.button(text="🔙 رجوع", callback_data="main_menu")
        await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")
        await callback.answer()

    # 11. استقبال صورة الإيصال
    @dp.message(AdStates.waiting_for_receipt, F.photo)
    async def process_receipt(message: types.Message, state: FSMContext):
        data = await state.get_data()
        await state.clear()
        
        photo_id = message.photo[-1].file_id
        admin_b = InlineKeyboardBuilder()
        admin_b.button(text="✅ تأكيد الدفع واختيار قناة النشر", callback_data=f"approve_and_choose_{message.from_user.id}")
        admin_b.button(text="❌ رفض الإعلان", callback_data=f"reject_ad_{message.from_user.id}")
        
        # إرسال للمدير (مع الصورة إن وجدت)
        ad_details = (
            f"📢 **إعلان جديد للمراجعة**\n\n"
            f"👤 **من:** {message.from_user.first_name} (ID: {message.from_user.id})\n"
            f"📌 **النوع:** {data.get('ad_type', 'غير محدد')}\n"
            f"📝 **العنوان:** {data.get('title', 'غير محدد')}\n"
            f"📄 **الوصف:** {data.get('description', 'غير محدد')}\n"
            f"🔗 **الرابط:** {data.get('link', 'غير محدد')}\n\n"
            f"👆 يرجى مراجعة الإيصال المرفق."
        )
        
        if data.get('image'):
            # إرسال صورتين معاً (الإيصال + صورة الإعلان)
            await bot.send_photo(config.ADMIN_ID, photo=photo_id, caption=ad_details, reply_markup=admin_b.as_markup(), parse_mode="Markdown")
            await bot.send_photo(config.ADMIN_ID, photo=data['image'], caption="🖼️ صورة الإعلان المرفقة:")
        else:
            await bot.send_photo(config.ADMIN_ID, photo=photo_id, caption=ad_details, reply_markup=admin_b.as_markup(), parse_mode="Markdown")
            
        await message.answer("✅ تم استلام الإيصال. سيتم المراجعة قريباً.")

    # 12. موافقة المدير واختيار القناة
    @dp.callback_query(F.data.startswith("approve_and_choose_"))
    async def approve_and_choose(callback: types.CallbackQuery):
        if callback.from_user.id != config.ADMIN_ID: return
        user_id = int(callback.data.split("_")[3])
        text = "✅ تم قبول الإعلان. اختر القناة للنشر:"
        b = InlineKeyboardBuilder()
        b.button(text="📢 القناة الرئيسية", callback_data=f"publish_ad_{user_id}_main")
        b.button(text="👥 المجموعة العامة", callback_data=f"publish_ad_{user_id}_group")
        await callback.message.edit_caption(caption=text, reply_markup=b.as_markup())

    # 13. النشر وإشعار المستخدم
    @dp.callback_query(F.data.startswith("publish_ad_"))
    async def publish_ad(callback: types.CallbackQuery):
        if callback.from_user.id != config.ADMIN_ID: return
        parts = callback.data.split("_")
        user_id = int(parts[2])
        channel_id = parts[3]
        channel_link = "https://t.me/YourMainChannel" if channel_id == "main" else "https://t.me/YourGroup"
        
        await callback.message.edit_caption(caption=f"✅ تم النشر في {channel_id}.")
        user_text = f"🎉 **تم تأكيد دفعك ونشر إعلانك!**\n\n📍 **مكان النشر:** {'القناة الرئيسية' if channel_id == 'main' else 'المجموعة العامة'}\n🔗 **رابط المنشور:** {channel_link}"
        try: await bot.send_message(user_id, user_text, parse_mode="Markdown")
        except: pass

    # 14. رفض الإعلان
    @dp.callback_query(F.data.startswith("reject_ad_"))
    async def reject_ad(callback: types.CallbackQuery):
        if callback.from_user.id != config.ADMIN_ID: return
        user_id = int(callback.data.split("_")[2])
        await callback.message.edit_caption(caption="❌ **تم رفض الإعلان.**")
        try: await bot.send_message(user_id, "⚠️ **تم رفض إعلانك.**")
        except: pass

    # 15. صفحة "إعلاناتي" (مبدئية)
    @dp.callback_query(F.data == "my_ads")
    async def my_ads(callback: types.CallbackQuery):
        text = "📊 **إعلاناتي**\n\n(قيد التطوير)."
        b = InlineKeyboardBuilder()
        b.button(text="🔙 رجوع", callback_data="ads_service")
        await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")
        await callback.answer()
