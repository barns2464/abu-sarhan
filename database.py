import aiosqlite

DB_NAME = "saqer.db"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        # جدول المستخدمين (مع النقاط والإحالات)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                first_name TEXT,
                username TEXT,
                points INTEGER DEFAULT 0,
                referrals INTEGER DEFAULT 0,
                has_used_free_ad INTEGER DEFAULT 0,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # جدول الإعلانات
        await db.execute("""
            CREATE TABLE IF NOT EXISTS ads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                text TEXT,
                status TEXT DEFAULT 'pending',
                ad_type TEXT DEFAULT 'points', -- 'free', 'points', 'paid'
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # جدول قنوات الاشتراك الإجباري
        await db.execute("""
            CREATE TABLE IF NOT EXISTS forced_channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT UNIQUE,
                channel_link TEXT
            )
        """)
        await db.commit()

async def add_user(uid, fname, uname, ref_by=None):
    async with aiosqlite.connect(DB_NAME) as db:
        # إضافة المستخدم إذا لم يكن موجوداً
        await db.execute("INSERT OR IGNORE INTO users (user_id, first_name, username) VALUES (?, ?, ?)", (uid, fname, uname))
        
        # معالجة الإحالة (إذا جاء عن طريق شخص آخر)
        if ref_by and str(ref_by) != str(uid):
            # التحقق إذا كان المستخدم جديداً (لم تتم إحالته سابقاً)
            async with db.execute("SELECT referrals FROM users WHERE user_id = ?", (ref_by,)) as cursor:
                res = await cursor.fetchone()
                if res:
                    # إضافة النقطة للشخص الذي أحال
                    await db.execute("UPDATE users SET points = points + 10, referrals = referrals + 1 WHERE user_id = ?", (ref_by,))
        await db.commit()
