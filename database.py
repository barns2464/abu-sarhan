import aiosqlite

DB_NAME = "saqer.db"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        # 1. جدول المستخدمين (مع النقاط والإحالات)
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
        
        # 2. جدول سجل النقاط (Points Ledger) - لمنع التلاعب
        await db.execute("""
            CREATE TABLE IF NOT EXISTS points_ledger (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount INTEGER,
                reason TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 3. جدول الإعلانات
        await db.execute("""
            CREATE TABLE IF NOT EXISTS ads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                ad_type TEXT,
                ad_data TEXT, -- سيتم تخزين تفاصيل الإعلان كـ JSON
                status TEXT DEFAULT 'pending', -- pending, approved, rejected, paid
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 4. جدول باقات الإعلانات
        await db.execute("""
            CREATE TABLE IF NOT EXISTS ad_packages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                price_stars INTEGER,
                price_bank TEXT,
                duration_hours INTEGER
            )
        """)
        
        # إدخال باقات افتراضية إذا كان الجدول فارغاً
        async with db.execute("SELECT COUNT(*) FROM ad_packages") as c:
            count = (await c.fetchone())[0]
            if count == 0:
                await db.execute("INSERT INTO ad_packages (name, price_stars, price_bank, duration_hours) VALUES (?, ?, ?, ?)", ("الباقة الأساسية", 50, "5000 ريال", 24))
                await db.execute("INSERT INTO ad_packages (name, price_stars, price_bank, duration_hours) VALUES (?, ?, ?, ?)", ("الباقة المميزة", 150, "15000 ريال", 72))

        # 5. جدول قنوات الاشتراك الإجباري
        await db.execute("""
            CREATE TABLE IF NOT EXISTS forced_channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT UNIQUE,
                channel_link TEXT
            )
        """)

        # 6. جدول قنوات النشر (التي يمكنك النشر فيها كمدير)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS ad_channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_name TEXT,
                channel_link TEXT
            )
        """)
        
        # 7. جدول سجل الإحالات
        await db.execute("""
            CREATE TABLE IF NOT EXISTS referral_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                referrer_id INTEGER,
                referred_id INTEGER UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        await db.commit()

async def add_user(uid, fname, uname, ref_by=None):
    async with aiosqlite.connect(DB_NAME) as db:
        # إضافة المستخدم الجديد
        cursor = await db.execute("INSERT OR IGNORE INTO users (user_id, first_name, username) VALUES (?, ?, ?)", (uid, fname, uname))
        await db.commit()
        
        if cursor.rowcount > 0 and ref_by and str(ref_by) != str(uid):
            # التحقق من الإحالة
            async with db.execute("SELECT id FROM referral_logs WHERE referred_id = ?", (uid,)) as c:
                already_referred = await c.fetchone()
            
            if not already_referred:
                await db.execute("INSERT INTO referral_logs (referrer_id, referred_id) VALUES (?, ?)", (ref_by, uid))
                # إضافة النقاط للشخص الذي أحال
                await db.execute("UPDATE users SET points = points + 10, referrals = referrals + 1 WHERE user_id = ?", (ref_by,))
                # تسجيل في سجل النقاط
                await db.execute("INSERT INTO points_ledger (user_id, amount, reason) VALUES (?, ?, ?)", (ref_by, 10, "إحالة صديق جديد"))
                await db.commit()
