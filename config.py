import os

# --- إعدادات البوت الأساسية ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "9179764163:AAGFv9qsste-Zs7ZQ5C2OrHFVc6OON7aK5M")

# --- معرف الإدارة (أنت) ---
ADMIN_ID = 799886198

# --- بيانات المطور (تظهر في قسم تواصل مع المطور) ---
DEV_NAME = "أبو وعد هيثم صالح سرحان"
DEV_ID = 777680353
DEV_USERNAME = "@yemen96"

# --- إعدادات نظام النقاط والإحالات ---
REFERRAL_POINTS = 10      
AD_COST_POINTS = 50       
FIRST_AD_FREE = True      

# --- إعدادات القائمة الرئيسية (الأزرار التي تظهر للمستخدمين) ---
MAIN_MENU = [
    {"text": "🤖 الذكاء الاصطناعي", "callback": "ai_service"},
    {"text": "💰 شبكة الإعلانات", "callback": "ads_service"},
    {"text": "🛡️ إدارة المجموعات", "callback": "group_service"},
    {"text": "📩 الدعم الفني", "callback": "support_service"},
    {"text": "🔗 الإحالات والنقاط", "callback": "referral_service"},
    {"text": "🎮 الألعاب", "callback": "games_service"},
    {"text": "🎉 الفعاليات", "callback": "events_service"},
    {"text": "🔔 الاشتراك الإجباري", "callback": "forcesub_service"},
    {"text": "👨‍💻 تواصل مع المطور", "callback": "contact_dev"},
    {"text": "👤 حسابي", "callback": "profile"},
    {"text": "🔮 كاشف الشخصية", "callback": "personality_service"},
]
MENU_ADJUST = [2, 2, 2, 2, 2, 1]

# --- إعدادات لوحة التحكم (للمدير فقط) ---
ADMIN_MENU = [
    {"text": "📊 الإحصائيات العامة", "callback": "admin_stats"},
    {"text": "📢 إدارة الإعلانات", "callback": "admin_ads"},
    {"text": "👥 إدارة المستخدمين", "callback": "admin_users"},
    {"text": "⚙️ إعدادات البوت", "callback": "admin_settings"},
    {"text": "🔙 خروج من لوحة التحكم", "callback": "main_menu"},
]
