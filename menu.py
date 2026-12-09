from aiogram.utils.keyboard import InlineKeyboardBuilder

WELCOME_TEXT = (
    "🦅 **أهلاً بك في منصة SAQER AI!**\n\n"
    "✨ *نحن نعمل حالياً على تطوير قسم الإعلانات.*\n\n"
    "👇 **اضغط على الزر أدناه لتجربة القسم:**"
)

def get_main_menu():
    b = InlineKeyboardBuilder()
    # نعرض زر الإعلانات فقط للتجربة
    b.button(text="💰 شبكة الإعلانات", callback_data="ads_service")
    b.adjust(1)
    return b.as_markup()
