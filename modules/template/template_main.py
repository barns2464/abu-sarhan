from aiogram import types, F
from aiogram.utils.keyboard import InlineKeyboardBuilder

async def setup(dp, bot):
    @dp.callback_query(F.data == "template_service")
    async def template_handler(callback: types.CallbackQuery):
        await callback.message.answer("هذا قالب لقسم جديد!")
        await callback.answer()
