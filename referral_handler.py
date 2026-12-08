from aiogram import types, F
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder
import database

# دالة إنشاء رابط الإحالة الخاص بالمستخدم
def get_referral_link(bot_username, user_id):
    return f"https://t.me/{bot_username}?start=ref_{user_id}"

# دالة عرض قسم الإحالات
async def show_referral_menu(message: types.Message, bot_username, user_id):
    ref_link = get_referral_link(bot_username, user_id)
    
    async with database.aiosqlite.connect(database.DB_NAME) as db:
        async with db.execute("SELECT points, referrals FROM users WHERE user_id = ?", (user_id,)) as cursor:
            res = await cursor.fetchone()
            points = res[0] if res else 0
            referrals = res[1] if res else 0
            
    text = (
        f"🔗 **نظام الإحالات والنقاط**\n\n"
        f"👥 عدد إحالاتك: {referrals}\n"
        f"💰 نقاطك الحالية: {points}\n\n"
        f"🎁 **المكافأة:** كل صديق ينضم عبر رابطك، تحصل أنت وصديك على **10 نقاط**.\n\n"
        f"📢 **استخدم نقاطك:**\n"
        f"• أول إعلان لك مجاني تماماً!\n"
        f"• الإعلانات التالية تطلب {database.AD_COST_POINTS} نقطة.\n\n"
        f"👇 **رابط الإحالة الخاص بك:**\n"
        f"`{ref_link}`\n\n"
        f"انسخ الرابط وشاركه مع أصدقائك!"
    )
    
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 رجوع", callback_data="main_menu")
    
    await message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="Markdown")

# دالة معالجة رابط الإحالة عند دخول مستخدم جديد
async def process_referral(bot, message: types.Message, ref_by_id):
    # حفظ المستخدم الجديد مع معرف من أرسل الإحالة
    await database.add_user(
        message.from_user.id, 
        message.from_user.first_name, 
        message.from_user.username,
        ref_by=ref_by_id
    )
    
    # إرسال إشعار للمستخدم الجديد
    await message.answer(
        f"أهلاً بك يا {message.from_user.first_name}! 🦅\n"
        f"لقد انضممت عبر رابط إحالة، وتم إضافة **10 نقاط** لصديقك!\n"
        f"ابدأ بجمع النقاط أنت أيضاً من خلال دعوة أصدقائك."
    )
