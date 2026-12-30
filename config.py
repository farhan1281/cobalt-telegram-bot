import os

class Config:
    BOT_TOKEN = os.getenv("BOT_TOKEN", "")
    ADMIN_IDS = {
        int(x.strip())
        for x in os.getenv("ADMIN_IDS", "").split(",")
        if x.strip().isdigit()
    }
    LOG_CHANNEL_ID = os.getenv("LOG_CHANNEL_ID", "")
    FORCE_JOIN_CHANNEL = os.getenv("FORCE_JOIN_CHANNEL", "")

    DB_PATH = os.getenv("DB_PATH", "data/omni_bot.db")
    TEMP_DIR = os.getenv("TEMP_DIR", "temp_downloads")
    MAX_CONCURRENT_JOBS = int(os.getenv("MAX_CONCURRENT_JOBS", "1"))
    MAX_FREE_DAILY_QUOTA = int(os.getenv("MAX_FREE_DAILY_QUOTA", "10"))
    MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "50"))

    # Feature Flags (আগের ফিচার + নতুন ৫০ আপডেটের নিয়ন্ত্রণ)
    FEATURES = {
        "cache": True,
        "queue": True,
        "vip": True,
        "referrals": True,
        "coupons": True,
        "force_join": False,
        "inline": True,
        "maintenance": False,
        "cookie_alert": True,
    }
