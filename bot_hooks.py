import time
from config import Config
from db import init_db, ensure_user, is_vip, get_conn
from admin_tools import redeem_coupon, get_stats

def create_coupon(code: str, days: int = 7, uses: int = 10) -> tuple[bool, str]:
    code = code.strip().upper()
    if not code:
        return False, "কুপন কোড দিন।"
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO coupons (code, days, uses_left) VALUES (?, ?, ?)
            ON CONFLICT(code) DO UPDATE SET days = excluded.days, uses_left = excluded.uses_left
            """,
            (code, max(1, int(days)), max(1, int(uses))),
        )
    return True, f"কুপন তৈরি হয়েছে: `{code}` ({days} দিন, {uses} বার)"

def handle_start_text(user_id: int, args: list[str] | None = None) -> str:
    init_db()
    ref_id = None
    if args:
        raw = args[0].replace("ref_", "").strip()
        if raw.isdigit():
            ref_id = int(raw)
    ensure_user(user_id, referred_by=ref_id)
    vip_status = "VIP সক্রিয় ✅" if is_vip(user_id) else "Free"
    return (
        f"স্বাগতম! আপনার স্ট্যাটাস: {vip_status}\n"
        "যেকোনো সাপোর্টেড লিংক পাঠান—ডাউনলোড হয়ে যাবে।\n"
        "কমান্ড: /help, /plan, /redeem <CODE>"
    )

def handle_help_text() -> str:
    return (
        "📌 ব্যবহারের নিয়ম:\n"
        "• ভিডিও লিংক পাঠালে অটো ডাউনলোড হবে।\n"
        "• /plan — আপনার স্ট্যাটাস ও কোটা দেখুন।\n"
        "• /redeem <CODE> — কুপন দিয়ে VIP চালু করুন।\n"
        "• অ্যাডমিন: /admin, /addcoupon <CODE> <DAYS> <USES>"
    )

def handle_plan_text(user_id: int) -> str:
    init_db()
    ensure_user(user_id)
    with get_conn() as conn:
        row = conn.execute(
            "SELECT tier, vip_until FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
    now = int(time.time())
    if row and row["tier"] in ("vip", "pro") and row["vip_until"] > now:
        rem_days = max(1, (row["vip_until"] - now) // 86400)
        return f"👑 আপনার VIP চালু আছে (বাকি প্রায় {rem_days} দিন)।"
    return (
        f"🆓 আপনি Free টিয়ারে আছেন (দৈনিক লিমিট: {Config.MAX_FREE_DAILY_QUOTA})।\n"
        "কুপন থাকলে লিখুন: /redeem <CODE>"
    )

def handle_redeem_text(user_id: int, args: list[str] | None = None) -> str:
    init_db()
    ensure_user(user_id)
    if not args:
        return "ব্যবহার: `/redeem VIP7`"
    ok, msg = redeem_coupon(user_id, args[0])
    return ("✅ " if ok else "❌ ") + msg

def handle_admin_text(user_id: int) -> str:
    if user_id not in Config.ADMIN_IDS:
        return "এই কমান্ডটি শুধু অ্যাডমিনের জন্য।"
    init_db()
    stats = get_stats()
    return (
        "📊 Admin Stats\n"
        f"• মোট ইউজার: {stats['users']}\n"
        f"• ক্যাশ ফাইল: {stats['cached_files']}"
    )

def handle_addcoupon_text(user_id: int, args: list[str] | None = None) -> str:
    if user_id not in Config.ADMIN_IDS:
        return "এই কমান্ডটি শুধু অ্যাডমিনের জন্য।"
    init_db()
    if not args:
        return "ব্যবহার: `/addcoupon VIP7 7 50`"
    code = args[0]
    days = int(args[1]) if len(args) > 1 and args[1].isdigit() else 7
    uses = int(args[2]) if len(args) > 2 and args[2].isdigit() else 10
    _, msg = create_coupon(code, days, uses)
    return "✅ " + msg
