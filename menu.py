from aiogram.utils.keyboard import InlineKeyboardBuilder

# --- النص الترحيبي الجذاب ---
WELCOME_TEXT = (
    "🦅 **أهلاً بك في منصة SAQER AI!**\n\n"
    "✨ *ذكاء يجمع الخدمات، وإعلان يصنع الفرص.*\n\n"
    "🚀 **ماذا يمكنك أن تفعل هنا؟**\n"
    "• 💰 **شبكة إعلانات** متكاملة تنشر إعلانك للآلاف.\n"
    "• 🤖 **ذكاء اصطناعي** يجيب على أسئلتك ويكتب لك.\n"
    "• 🎁 **اجمع النقاط** من دعوة أصدقائك، واحصل على إعلانك الأول مجاناً!\n"
    "• 🛡️ **أدوات إدارة** متطورة لمجموعاتك وقنواتك.\n\n"
    "👇 **اختر الخدمة التي تريدها من القائمة أدناه:**"
)

# --- القائمة الرئيسية (الأزرار) ---
def get_main_menu():
    b = InlineKeyboardBuilder()
    b.button(text="🤖 الذكاء الاصطناعي", callback_data="ai_service")
    b.button(text="💰 شبكة الإعلانات", callback_data="ads_service")
    b.button(text="🛡️ إدارة المجموعات", callback_data="group_service")
    b.button(text="📩 الدعم الفني", callback_data="support_service")
    b.button(text="🔗 الإحالات والنقاط", callback_data="referral_service")
    b.button(text="🎮 الألعاب", callback_data="games_service")
    b.button(text="🎉 الفعاليات", callback_data="events_service")
    b.button(text="🔔 الاشتراك الإجباري", callback_data="forcesub_service")
    b.button(text="👨‍💻 تواصل مع المطور", callback_data="contact_dev")
    b.button(text="👤 حسابي", callback_data="profile")
    b.button(text="🔮 كاشف الشخصية", callback_data="personality_service") # تم إضافة هذا الزر
    
    # ترتيب الأزرار (2 في كل صف، والصف الأخير 1)
    b.adjust(2, 2, 2, 2, 2, 1)
    return b.as_markup()
