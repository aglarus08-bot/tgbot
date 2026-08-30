import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_usernames: tuple[str, ...]
    db_path: str
    support_title: str = "GOOD MOBILE"

def load_settings() -> Settings:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN is not set. Create .env from .env.example.")

    usernames = tuple(
        u.strip().lstrip("@").lower()
        for u in os.getenv("ADMIN_USERNAMES", "bamjonok").split(",")
        if u.strip()
    )
    return Settings(
        bot_token=token,
        admin_usernames=usernames or ("bamjonok",),
        db_path=os.getenv("DB_PATH", "data/support.db"),
    )
