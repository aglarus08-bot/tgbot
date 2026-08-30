from pathlib import Path
import aiosqlite

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER UNIQUE NOT NULL,
    username TEXT,
    full_name TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_tg_id INTEGER NOT NULL,
    category TEXT NOT NULL,
    text TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    admin_tg_id INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id INTEGER NOT NULL,
    sender_tg_id INTEGER NOT NULL,
    sender_role TEXT NOT NULL,
    text TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_tickets_user_status ON tickets(user_tg_id, status);
CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status);
"""

class Database:
    def __init__(self, path: str):
        self.path = path
        self.conn: aiosqlite.Connection | None = None

    async def connect(self):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = await aiosqlite.connect(self.path)
        self.conn.row_factory = aiosqlite.Row
        await self.conn.executescript(SCHEMA)
        await self.conn.commit()

    async def close(self):
        if self.conn:
            await self.conn.close()

    async def upsert_user(self, tg_id: int, username: str | None, full_name: str):
        await self.conn.execute(
            """INSERT INTO users(tg_id, username, full_name)
               VALUES(?,?,?)
               ON CONFLICT(tg_id) DO UPDATE SET
                 username=excluded.username,
                 full_name=excluded.full_name,
                 updated_at=CURRENT_TIMESTAMP""",
            (tg_id, username, full_name),
        )
        await self.conn.commit()

    async def admin_chat_ids(self, usernames: tuple[str, ...]) -> list[int]:
        if not usernames:
            return []
        placeholders = ",".join("?" * len(usernames))
        cur = await self.conn.execute(
            f"SELECT tg_id FROM users WHERE lower(replace(COALESCE(username,''),'@','')) IN ({placeholders})",
            usernames,
        )
        rows = await cur.fetchall()
        return [r["tg_id"] for r in rows]

    async def create_ticket(self, user_tg_id: int, category: str, text: str | None = None) -> int:
        cur = await self.conn.execute(
            "INSERT INTO tickets(user_tg_id, category, text) VALUES(?,?,?)",
            (user_tg_id, category, text),
        )
        await self.conn.commit()
        return cur.lastrowid

    async def add_message(self, ticket_id: int, sender_tg_id: int, role: str, text: str | None):
        await self.conn.execute(
            "INSERT INTO messages(ticket_id,sender_tg_id,sender_role,text) VALUES(?,?,?,?)",
            (ticket_id, sender_tg_id, role, text),
        )
        await self.conn.execute(
            "UPDATE tickets SET updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (ticket_id,),
        )
        await self.conn.commit()

    async def get_open_ticket(self, user_tg_id: int):
        cur = await self.conn.execute(
            """SELECT * FROM tickets
               WHERE user_tg_id=? AND status IN ('open','in_progress')
               ORDER BY id DESC LIMIT 1""",
            (user_tg_id,),
        )
        return await cur.fetchone()

    async def get_ticket(self, ticket_id: int):
        cur = await self.conn.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,))
        return await cur.fetchone()

    async def set_status(self, ticket_id: int, status: str, admin_tg_id: int | None = None):
        await self.conn.execute(
            "UPDATE tickets SET status=?, admin_tg_id=COALESCE(?,admin_tg_id), updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (status, admin_tg_id, ticket_id),
        )
        await self.conn.commit()

    async def user(self, tg_id: int):
        cur = await self.conn.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,))
        return await cur.fetchone()
