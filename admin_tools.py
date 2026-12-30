import hashlib
import time
from db import get_conn
from config import Config

def make_url_hash(url: str, mode: str = "default") -> str:
    return hashlib.sha256(f"{url.strip()}|{mode}".encode()).hexdigest()

def redeem_coupon(user_id: int, code: str) -> tuple[bool, str]:
    code = code.strip().upper()
    now = int(time.time())
    with get_conn() as conn:
        row = conn.execute("SELECT days, uses_left FROM coupons WHERE code = ?", (code,)).fetchone()
        if not row or row["uses_left"] <= 0:
            return False, "কুপনটি সঠিক নয় বা মেয়াদ শেষ।"
        u = conn.execute("SELECT vip_until FROM users WHERE user_id = ?", (user_id,)).fetchone()
        base = max(now, u["vip_until"] if u else 0)
        new_until = base + row["days"] * 86400
        conn.execute("UPDATE users SET tier = 'vip', vip_until = ? WHERE user_id = ?", (new_until, user_id))
        conn.execute("UPDATE coupons SET uses_left = uses_left - 1 WHERE code = ?", (code,))
    return True, f"VIP চালু হয়েছে! মেয়াদ {row['days']} দিন যুক্ত হয়েছে।"

def get_stats() -> dict:
    with get_conn() as conn:
        total_users = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        cached = conn.execute("SELECT COUNT(*) AS c FROM cache_files").fetchone()["c"]
    return {"users": total_users, "cached_files": cached}

def format_friendly_error(raw_error: str) -> str:
    err = raw_error.lower()
    if "sign in to confirm you're not a bot" in err or "cookies" in err:
        return "YouTube সার্ভার ব্লক করেছে[span_2](start_span)[span_2](end_span)। কুকিজ আপডেট না হওয়া পর্যন্ত অন্য লিংক বা মিরর চেষ্টা করুন।"
    if "memory" in err or "killed" in err:
        return "সার্ভারে মেমোরির চাপ পড়েছে[span_3](start_span)[span_3](end_span)[span_4](start_span)[span_4](end_span)। ছোট সাইজ বা কম রেজোলিউশন বেছে নিন।"
    return "ডাউনলোড সম্পন্ন করা যায়নি। লিংকটি পাবলিক কি না যাচাই করে আবার চেষ্টা করুন।"
