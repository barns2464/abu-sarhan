import aiosqlite

DB_NAME = "saqer.db"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        # 1. جدول المستخدمين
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
        
        # 2. جدول الإعلانات
        await db.execute("""
            CREATE TABLE IF NOT EXISTS ads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                text TEXT,
                ad_type TEXT DEFAULT 'free',
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 3. جدول قنوات الاشتراك الإجباري
        await db.execute("""
            CREATE TABLE IF NOT EXISTS forced_channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT UNIQUE,
                channel_link TEXT
            )
        """)
        
        # 4. جدول سجل الإحالات (لمنع التكرار)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS referral_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                referrer_id INTEGER,
                referred_id INTEGER UNIQUE, -- كل مستخدم يُحال مرة واحدة فقط
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

async def add_user(uid, fname, uname, ref_by=None):
    async with aiosqlite.connect(DB_NAME) as db:
        # إضافة المستخدم الجديد
        cursor = await db.execute("INSERT OR IGNORE INTO users (user_id, first_name, username) VALUES (?, ?, ?)", (uid, fname, uname))
        await db.commit()
        
        # التحقق من أن المستخدم جديد فعلاً (تمت إضافته الآن)
        if cursor.rowcount > 0 and ref_by and str(ref_by) != str(uid):
            # التحقق من أن هذا المستخدم لم تتم إحالته من قبل (لمنع التكرار)
            async with db.execute("SELECT id FROM referral_logs WHERE referred_id = ?", (uid,)) as c:
                already_referred = await c.fetchone()
            
            if not already_referred:
                # تسجيل الإحالة
                await db.execute("INSERT INTO referral_logs (referrer_id, referred_id) VALUES (?, ?)", (ref_by, uid))
                # إضافة 10 نقاط للشخص الذي أحال
                await db.execute("UPDATE users SET points = points + 10, referrals = referrals + 1 WHERE user_id = ?", (ref_by,))
                await db.commit()
