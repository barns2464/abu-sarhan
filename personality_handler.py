from aiogram import types, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
import database
import random
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# حالات المحادثة
class PersonalityStates(StatesGroup):
    waiting_for_name = State()

async def setup(dp, bot):
    # 1. القائمة الفرعية لقسم التحليل
    @dp.callback_query(F.data == "personality_service")
    async def show_personality_menu(callback: types.CallbackQuery):
        text = (
            "🔮 **كاشف الشخصية والتحليل الذكي**\n\n"
            "اكتشف أسرار شخصيتك، أو اعرف وظيفتك المستقبلية، أو احصل على وصف ساخر مضحك!\n\n"
            "👇 **اختر نوع التحليل:**"
        )
        b = InlineKeyboardBuilder()
        b.button(text="🧠 حلل شخصيتي كقائد", callback_data="analyze_leader")
        b.button(text="🔮 وظيفتي المستقبلية", callback_data="analyze_job")
        b.button(text="😂 وصف ساخر لطيف", callback_data="analyze_funny")
        b.button(text="🔙 رجوع", callback_data="main_menu")
        b.adjust(1, 1, 1, 1)
        await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="Markdown")
        await callback.answer()

    # 2. استقبال اختيار التحليل
    @dp.callback_query(F.data.startswith("analyze_"))
    async def process_analysis(callback: types.CallbackQuery):
        analysis_type = callback.data.split("_")[1]
        
        # هنا نضع الردود الجاهزة (مؤقتاً) لحين ربط الـ AI
        if analysis_type == "leader":
            result = "أنت قائد بالفطرة! 🦁\nتتميز بالحكمة، وتجيد اتخاذ القرارات الصعبة. الناس يثقون بك ويلجأون إليك في الأزمات."
        elif analysis_type == "job":
            result = "مستقبلك مشرق في مجال التكنولوجيا والإبداع! 🚀\nستكون من رواد الذكاء الاصطناعي أو ريادة الأعمال."
        else:
            result = "أنت شخصية فريدة من نوعها! 😂\nتعشق القهوة، وتضحك في أوقات غير متوقعة، وتعتبر نفسك مبرمجاً محترفاً حتى لو كنت لا تعرف شيئاً عن البرمجة!"

        # 3. بطاقة النتيجة (قابلة للمشاركة)
        share_text = (
            f"🔮 **نتيجة تحليلك في SAQER AI:**\n\n"
            f"{result}\n\n"
            f"👇 جرب تحليلك الخاص الآن:\n"
            f"https://t.me/{(await bot.get_me()).username}"
        )
        
        b = InlineKeyboardBuilder()
        b.button(text="🔄 تحليل آخر", callback_data="personality_service")
        b.button(text="🔙 القائمة الرئيسية", callback_data="main_menu")
        b.adjust(1, 1)
        
        await callback.message.edit_text(share_text, reply_markup=b.as_markup(), parse_mode="Markdown")
        await callback.answer()
