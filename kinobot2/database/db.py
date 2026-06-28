import aiosqlite
from config import DB_PATH
from datetime import datetime, date


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            joined_at TEXT DEFAULT (datetime('now')),
            is_blocked INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS premium_users (
            id INTEGER PRIMARY KEY,
            user_id INTEGER UNIQUE,
            expires_at TEXT,
            package_name TEXT,
            activated_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            file_id TEXT NOT NULL,
            description TEXT,
            is_active INTEGER DEFAULT 1,
            added_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS movie_views (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            movie_code TEXT,
            viewed_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS channels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel_id TEXT UNIQUE NOT NULL,
            channel_name TEXT NOT NULL,
            invite_link TEXT NOT NULL,
            join_type TEXT DEFAULT 'public',
            is_active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS social_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            url TEXT NOT NULL,
            is_active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS join_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            channel_id TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now')),
            UNIQUE(user_id, channel_id)
        );
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            added_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS premium_packages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            days INTEGER NOT NULL,
            price REAL NOT NULL,
            description TEXT,
            is_active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        CREATE TABLE IF NOT EXISTS payment_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            package_id INTEGER,
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT (datetime('now')),
            confirmed_at TEXT
        );
        INSERT OR IGNORE INTO settings (key, value) VALUES ('can_share', '1');
        INSERT OR IGNORE INTO settings (key, value) VALUES ('monitor_id', '');
        INSERT OR IGNORE INTO settings (key, value) VALUES ('card_number', '');
        INSERT OR IGNORE INTO settings (key, value) VALUES ('card_owner', '');
        """)
        await db.commit()


# ── Users ──────────────────────────────────────────────────────────────────
async def get_or_create_user(user_id, username, full_name):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO users (id, username, full_name) VALUES (?, ?, ?)", (user_id, username, full_name))
        await db.execute("UPDATE users SET username=?, full_name=? WHERE id=?", (username, full_name, user_id))
        await db.commit()

async def get_all_users():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE is_blocked=0") as cur:
            return await cur.fetchall()

async def get_total_users():
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as cur:
            return (await cur.fetchone())[0]

async def get_today_users():
    async with aiosqlite.connect(DB_PATH) as db:
        today = date.today().isoformat()
        async with db.execute("SELECT COUNT(*) FROM users WHERE joined_at LIKE ?", (f"{today}%",)) as cur:
            return (await cur.fetchone())[0]

# ── Premium ─────────────────────────────────────────────────────────────────
async def is_premium(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT expires_at FROM premium_users WHERE user_id=?", (user_id,)) as cur:
            row = await cur.fetchone()
            if not row: return False
            return datetime.fromisoformat(row[0]) > datetime.now()

async def add_premium(user_id, days, package_name):
    from datetime import timedelta
    expires = (datetime.now() + timedelta(days=days)).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO premium_users (user_id, expires_at, package_name) VALUES (?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET expires_at=?, package_name=?",
            (user_id, expires, package_name, expires, package_name)
        )
        await db.commit()

async def get_premium_users():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT pu.*, u.username, u.full_name FROM premium_users pu JOIN users u ON pu.user_id=u.id WHERE pu.expires_at > datetime('now')") as cur:
            return await cur.fetchall()

# ── Movies ──────────────────────────────────────────────────────────────────
async def add_movie(code, title, file_id, description=""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR REPLACE INTO movies (code, title, file_id, description) VALUES (?, ?, ?, ?)", (code, title, file_id, description))
        await db.commit()

async def get_movie(code):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM movies WHERE code=? AND is_active=1", (code,)) as cur:
            return await cur.fetchone()

async def get_all_movies():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM movies ORDER BY added_at DESC") as cur:
            return await cur.fetchall()

async def delete_movie(code):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM movies WHERE code=?", (code,))
        await db.commit()

async def update_movie(code, title, description, is_active):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE movies SET title=?, description=?, is_active=? WHERE code=?", (title, description, is_active, code))
        await db.commit()

async def search_movies(query):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM movies WHERE (title LIKE ? OR code LIKE ?)", (f"%{query}%", f"%{query}%")) as cur:
            return await cur.fetchall()

# ── Views ────────────────────────────────────────────────────────────────────
async def get_today_views(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        today = date.today().isoformat()
        async with db.execute("SELECT COUNT(*) FROM movie_views WHERE user_id=? AND viewed_at LIKE ?", (user_id, f"{today}%")) as cur:
            return (await cur.fetchone())[0]

async def add_view(user_id, movie_code):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO movie_views (user_id, movie_code) VALUES (?, ?)", (user_id, movie_code))
        await db.commit()

async def get_total_views():
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM movie_views") as cur:
            return (await cur.fetchone())[0]

# ── Channels ─────────────────────────────────────────────────────────────────
async def add_channel(channel_id, channel_name, invite_link, join_type='public'):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR REPLACE INTO channels (channel_id, channel_name, invite_link, join_type) VALUES (?, ?, ?, ?)", (channel_id, channel_name, invite_link, join_type))
        await db.commit()

async def get_channels():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM channels WHERE is_active=1") as cur:
            return await cur.fetchall()

async def delete_channel(channel_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM channels WHERE channel_id=?", (channel_id,))
        await db.commit()

# ── Social Links ──────────────────────────────────────────────────────────────
async def add_social(name, url):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO social_links (name, url) VALUES (?, ?)", (name, url))
        await db.commit()

async def get_socials():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM social_links WHERE is_active=1") as cur:
            return await cur.fetchall()

async def delete_social(social_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM social_links WHERE id=?", (social_id,))
        await db.commit()

# ── Join Requests ─────────────────────────────────────────────────────────────
async def save_join_request(user_id, channel_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO join_requests (user_id, channel_id) VALUES (?, ?)", (user_id, channel_id))
        await db.commit()

async def has_join_request(user_id, channel_id):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT id FROM join_requests WHERE user_id=? AND channel_id=?", (user_id, channel_id)) as cur:
            return await cur.fetchone() is not None

# ── Admins ───────────────────────────────────────────────────────────────────
async def add_admin(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (user_id,))
        await db.commit()

async def remove_admin(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM admins WHERE user_id=?", (user_id,))
        await db.commit()

async def get_admins():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM admins") as cur:
            return await cur.fetchall()

async def is_admin(user_id):
    from config import ADMIN_IDS
    if user_id in ADMIN_IDS: return True
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT id FROM admins WHERE user_id=?", (user_id,)) as cur:
            return await cur.fetchone() is not None

# ── Packages ──────────────────────────────────────────────────────────────────
async def add_package(name, days, price, description=""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO premium_packages (name, days, price, description) VALUES (?, ?, ?, ?)", (name, days, price, description))
        await db.commit()

async def get_packages():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM premium_packages WHERE is_active=1") as cur:
            return await cur.fetchall()

async def get_package(pkg_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM premium_packages WHERE id=?", (pkg_id,)) as cur:
            return await cur.fetchone()

async def delete_package(pkg_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM premium_packages WHERE id=?", (pkg_id,))
        await db.commit()

# ── Settings ──────────────────────────────────────────────────────────────────
async def get_setting(key):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT value FROM settings WHERE key=?", (key,)) as cur:
            row = await cur.fetchone()
            return row[0] if row else None

async def set_setting(key, value):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=?", (key, value, value))
        await db.commit()

async def get_can_share():
    val = await get_setting('can_share')
    return val == '1'

async def set_can_share(value):
    await set_setting('can_share', str(value))

# ── Payments ──────────────────────────────────────────────────────────────────
async def create_payment_request(user_id, package_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("INSERT INTO payment_requests (user_id, package_id) VALUES (?, ?)", (user_id, package_id))
        await db.commit()
        return cur.lastrowid

async def get_payment_request(req_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM payment_requests WHERE id=?", (req_id,)) as cur:
            return await cur.fetchone()

async def confirm_payment(req_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE payment_requests SET status='confirmed', confirmed_at=datetime('now') WHERE id=?", (req_id,))
        await db.commit()


# ── Kino Kanali ───────────────────────────────────────────────────────────────
async def get_movie_channel():
    return await get_setting('movie_channel_id')

async def set_movie_channel(channel_id: str):
    await set_setting('movie_channel_id', channel_id)
