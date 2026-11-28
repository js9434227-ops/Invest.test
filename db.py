import sqlite3, threading, csv, io
from datetime import datetime, date, timedelta, timezone
from config import DB_PATH, SYRIA_TZ_OFFSET_HOURS, DEPOSIT_WALLET

_db_lock = threading.Lock()
DEFAULT_INVESTMENT_DURATION = 90
MIN_REINVEST_AMOUNT = 20.0
DAMASCUS_TZ = timezone(timedelta(hours=SYRIA_TZ_OFFSET_HOURS))

def damascus_now():
    return datetime.now(DAMASCUS_TZ).replace(tzinfo=None)

def damascus_today_iso():
    return datetime.now(DAMASCUS_TZ).date().isoformat()

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER UNIQUE NOT NULL,
    username TEXT, first_name TEXT, phone TEXT,
    referred_by INTEGER,
    balance REAL DEFAULT 0,
    investment_amount REAL DEFAULT 0,
    income_balance REAL DEFAULT 0,
    total_deposit REAL DEFAULT 0,
    total_withdrawn REAL DEFAULT 0,
    referral_earnings REAL DEFAULT 0,
    referral_earnings_a REAL DEFAULT 0,
    referral_earnings_b REAL DEFAULT 0,
    referral_earnings_c REAL DEFAULT 0,
    welcome_bonus_given INTEGER DEFAULT 0,
    custom_duration_days INTEGER,
    language TEXT DEFAULT 'ar',
    first_investment_at TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS levels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT, min_amount REAL NOT NULL,
    max_amount REAL, daily_percent REAL NOT NULL,
    min_withdrawal REAL DEFAULT 5.0
);
CREATE TABLE IF NOT EXISTS investments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL, amount REAL NOT NULL,
    daily_percent REAL NOT NULL, level_id INTEGER,
    started_at TEXT DEFAULT CURRENT_TIMESTAMP,
    is_active INTEGER DEFAULT 1,
    status TEXT DEFAULT 'active',
    deactivated_at TEXT,
    deactivation_reason TEXT,
    matured_at TEXT,
    maturity_notified INTEGER DEFAULT 0,
    funds_returned INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS deposits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL, amount REAL NOT NULL,
    tx_hash TEXT, status TEXT DEFAULT 'pending',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP, processed_at TEXT
);
CREATE TABLE IF NOT EXISTS withdrawals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL, amount REAL NOT NULL,
    fee REAL DEFAULT 0, fee_percent REAL DEFAULT 0,
    net_amount REAL DEFAULT 0, wallet_address TEXT,
    is_capital INTEGER DEFAULT 0,
    investment_id INTEGER,
    status TEXT DEFAULT 'pending', reject_reason TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP, processed_at TEXT
);
CREATE TABLE IF NOT EXISTS profits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL, investment_id INTEGER,
    amount REAL NOT NULL, profit_date TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS required_channels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    identifier TEXT UNIQUE NOT NULL,
    title TEXT,
    invite_link TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);

CREATE INDEX IF NOT EXISTS idx_profits_date ON profits(profit_date);
CREATE INDEX IF NOT EXISTS idx_profits_user ON profits(user_id);
CREATE INDEX IF NOT EXISTS idx_profits_investment ON profits(investment_id);
CREATE INDEX IF NOT EXISTS idx_deposits_date ON deposits(created_at);
CREATE INDEX IF NOT EXISTS idx_investments_active ON investments(is_active);
"""

def conn():
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c

def _dict(r): return dict(r) if r else None

def fetch_one(sql, params=()):
    c = conn()
    try: return _dict(c.execute(sql, params).fetchone())
    finally: c.close()

def fetch_all(sql, params=()):
    c = conn()
    try: return [dict(x) for x in c.execute(sql, params).fetchall()]
    finally: c.close()

def execute(sql, params=()):
    with _db_lock:
        c = conn()
        try:
            cur = c.execute(sql, params)
            c.commit()
            return cur.lastrowid
        finally:
            c.close()

def _has_column(c, table, col):
    try:
        cols = [r[1] for r in c.execute(f"PRAGMA table_info({table})").fetchall()]
        return col in cols
    except Exception:
        return False

def init_db():
    c = conn()
    try:
        c.executescript(SCHEMA)

        if not _has_column(c, "levels", "min_withdrawal"):
            try: c.execute("ALTER TABLE levels ADD COLUMN min_withdrawal REAL DEFAULT 5.0")
            except Exception as e: print("Migration err:", e)

        if not _has_column(c, "users", "referral_earnings_a"):
            try:
                c.execute("ALTER TABLE users ADD COLUMN referral_earnings_a REAL DEFAULT 0")
                c.execute("ALTER TABLE users ADD COLUMN referral_earnings_b REAL DEFAULT 0")
                c.execute("ALTER TABLE users ADD COLUMN referral_earnings_c REAL DEFAULT 0")
                c.execute("UPDATE users SET referral_earnings_a = referral_earnings WHERE referral_earnings > 0")
            except Exception as e: print("Migration err:", e)

        if not _has_column(c, "users", "welcome_bonus_given"):
            try: c.execute("ALTER TABLE users ADD COLUMN welcome_bonus_given INTEGER DEFAULT 0")
            except Exception as e: print("Migration err:", e)

        if not _has_column(c, "users", "investment_amount"):
            try:
                c.execute("ALTER TABLE users ADD COLUMN investment_amount REAL DEFAULT 0")
                c.execute("ALTER TABLE users ADD COLUMN income_balance REAL DEFAULT 0")
                c.execute("UPDATE users SET income_balance = balance WHERE income_balance = 0 AND balance > 0")
                print("🔧 Added investment_amount + income_balance")
            except Exception as e: print("Migration err:", e)

        if not _has_column(c, "users", "custom_duration_days"):
            try: c.execute("ALTER TABLE users ADD COLUMN custom_duration_days INTEGER")
            except Exception as e: print("Migration err (custom_duration_days):", e)

        if not _has_column(c, "users", "language"):
            try: c.execute("ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'ar'")
            except Exception as e: print("Migration err (language):", e)

        if not _has_column(c, "withdrawals", "reject_reason"):
            try: c.execute("ALTER TABLE withdrawals ADD COLUMN reject_reason TEXT")
            except Exception as e: print("Migration err:", e)

        if not _has_column(c, "withdrawals", "is_capital"):
            try: c.execute("ALTER TABLE withdrawals ADD COLUMN is_capital INTEGER DEFAULT 0")
            except Exception as e: print("Migration err (is_capital):", e)

        if not _has_column(c, "withdrawals", "investment_id"):
            try: c.execute("ALTER TABLE withdrawals ADD COLUMN investment_id INTEGER")
            except Exception as e: print("Migration err (investment_id):", e)

        if not _has_column(c, "investments", "funds_returned"):
            try: c.execute("ALTER TABLE investments ADD COLUMN funds_returned INTEGER DEFAULT 0")
            except Exception as e: print("Migration err:", e)

        if not _has_column(c, "investments", "status"):
            try:
                c.execute("ALTER TABLE investments ADD COLUMN status TEXT DEFAULT 'active'")
                c.execute("""UPDATE investments SET status =
                             CASE WHEN is_active=1 THEN 'active'
                                  WHEN deactivation_reason='expired' THEN 'matured'
                                  ELSE 'stopped' END""")
            except Exception as e: print("Migration err (status):", e)

        if not _has_column(c, "investments", "matured_at"):
            try: c.execute("ALTER TABLE investments ADD COLUMN matured_at TEXT")
            except Exception as e: print("Migration err (matured_at):", e)

        if not _has_column(c, "investments", "maturity_notified"):
            try: c.execute("ALTER TABLE investments ADD COLUMN maturity_notified INTEGER DEFAULT 0")
            except Exception as e: print("Migration err (maturity_notified):", e)

        try: c.execute("CREATE INDEX IF NOT EXISTS idx_investments_status ON investments(status)")
        except Exception as e: print("Index err (status):", e)

        try: c.execute("CREATE INDEX IF NOT EXISTS idx_withdrawals_capital ON withdrawals(is_capital)")
        except Exception as e: print("Index err (is_capital):", e)

        for k, v in [
            ("referral_percent_a", "10"), ("referral_percent_b", "3"),
            ("referral_percent_c", "2"), ("fee_before_40", "20"),
            ("fee_after_40", "10"), ("support_username", ""),
            ("investment_duration_days", str(DEFAULT_INVESTMENT_DURATION)),
            ("welcome_bonus", "0"),
            ("deposit_bonus_percent", "5"),
            ("deposit_wallet", DEPOSIT_WALLET),
            ("min_reinvest_amount", str(MIN_REINVEST_AMOUNT)),
        ]:
            c.execute("INSERT OR IGNORE INTO settings (key,value) VALUES (?,?)",(k,v))

        if c.execute("SELECT COUNT(*) FROM levels").fetchone()[0] == 0:
            c.executemany(
                "INSERT INTO levels (name,min_amount,max_amount,daily_percent,min_withdrawal) VALUES (?,?,?,?,?)",
                [("المستوى الأول",10,50,2.0,2.0),
                 ("المستوى الثاني",50,100,2.5,10.0),
                 ("المستوى الثالث",100,None,3.0,20.0)])

        c.commit()
    finally:
        c.close()

def cleanup_stale_investments():
    rows = fetch_all("""
        SELECT * FROM investments
        WHERE is_active=0
          AND COALESCE(status, '') NOT IN
              ('matured','withdrawn','reinvested','split','external_pending')
    """)
    activated = 0
    matured = 0
    now = damascus_now().isoformat()
    for inv in rows:
        try: dur = get_effective_duration(inv["user_id"])
        except: dur = DEFAULT_INVESTMENT_DURATION
        pd = fetch_one("SELECT COUNT(DISTINCT profit_date) as c FROM profits WHERE investment_id=?",
                       (inv["id"],))["c"] or 0
        if pd >= dur:
            execute("UPDATE investments SET status='matured', matured_at=? WHERE id=?", (now, inv["id"]))
            matured += 1
        else:
            execute("""UPDATE investments SET is_active=1, status='active',
                       deactivated_at=NULL, deactivation_reason=NULL WHERE id=?""", (inv["id"],))
            activated += 1
    return activated, matured

# ---------- القنوات ----------
def get_required_channels(): return fetch_all("SELECT * FROM required_channels ORDER BY id ASC")
def add_required_channel(i, t="", l=""):
    return execute("INSERT INTO required_channels (identifier, title, invite_link) VALUES (?,?,?)", (i, t, l))
def delete_required_channel(cid): execute("DELETE FROM required_channels WHERE id=?", (cid,))

# ---------- المستخدم ----------
def get_user_by_tg(tg_id): return fetch_one("SELECT * FROM users WHERE telegram_id=?", (tg_id,))
def get_user_by_id(uid): return fetch_one("SELECT * FROM users WHERE id=?", (uid,))

def create_user(tg_id, username, first_name, referred_by=None):
    uid = execute("INSERT INTO users (telegram_id, username, first_name, referred_by) VALUES (?,?,?,?)",
                  (tg_id, username, first_name, referred_by))
    apply_welcome_bonus(uid)
    return fetch_one("SELECT * FROM users WHERE id=?", (uid,))

def apply_welcome_bonus(user_id):
    user = get_user_by_id(user_id)
    if not user or user.get("welcome_bonus_given"): return None
    execute("UPDATE users SET welcome_bonus_given = 1 WHERE id = ?", (user_id,))
    try: bonus = float(get_setting("welcome_bonus", "0"))
    except: bonus = 0.0
    if bonus <= 0: return None
    now = damascus_now().isoformat()
    execute("UPDATE users SET income_balance = income_balance + ?, balance = balance + ? WHERE id = ?",
            (bonus, bonus, user_id))
    execute("INSERT INTO profits (user_id,investment_id,amount,profit_date,created_at) VALUES (?,?,?,?,?)",
            (user_id, None, bonus, damascus_today_iso(), now))
    return bonus

def set_phone(user_id, phone): execute("UPDATE users SET phone=? WHERE id=?", (phone, user_id))

def set_user_language(user_id, lang):
    from i18n import normalize_lang
    lang = normalize_lang(lang)
    execute("UPDATE users SET language=? WHERE id=?", (lang, user_id))

def get_user_language(tg_id):
    u = get_user_by_tg(tg_id)
    return (u.get("language") or 'ar') if u else 'ar'

def get_all_users(): return fetch_all("SELECT * FROM users ORDER BY id DESC")
def get_all_telegram_ids(): return [r["telegram_id"] for r in fetch_all("SELECT telegram_id FROM users")]

def set_user_duration(user_id, days):
    if days is None:
        execute("UPDATE users SET custom_duration_days=NULL WHERE id=?", (user_id,))
        return
    try: d = int(days)
    except: return
    if d <= 0: execute("UPDATE users SET custom_duration_days=NULL WHERE id=?", (user_id,))
    else: execute("UPDATE users SET custom_duration_days=? WHERE id=?", (d, user_id))

def delete_user(user_id):
    user = get_user_by_id(user_id)
    if not user: return False, "user_not_found", {}
    stats = {}
    c = conn()
    try:
        stats["profits"] = c.execute("DELETE FROM profits WHERE user_id=?", (user_id,)).rowcount
        stats["withdrawals"] = c.execute("DELETE FROM withdrawals WHERE user_id=?", (user_id,)).rowcount
        stats["deposits"] = c.execute("DELETE FROM deposits WHERE user_id=?", (user_id,)).rowcount
        stats["investments"] = c.execute("DELETE FROM investments WHERE user_id=?", (user_id,)).rowcount
        stats["referrals_detached"] = c.execute("UPDATE users SET referred_by=NULL WHERE referred_by=?", (user_id,)).rowcount
        c.execute("DELETE FROM users WHERE id=?", (user_id,))
        stats["user"] = 1
        c.commit()
        return True, None, stats
    except Exception as e:
        try: c.rollback()
        except: pass
        return False, str(e), {}
    finally: c.close()

# ---------- إعدادات ----------
def get_setting(key, default=None):
    r = fetch_one("SELECT value FROM settings WHERE key=?", (key,))
    return r["value"] if r else default

def get_settings(): return {r["key"]: r["value"] for r in fetch_all("SELECT key,value FROM settings")}

def set_setting(key, value):
    execute("INSERT INTO settings (key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value)))

def get_investment_duration():
    try: return int(get_setting("investment_duration_days", str(DEFAULT_INVESTMENT_DURATION)))
    except: return DEFAULT_INVESTMENT_DURATION

def get_effective_duration(user_id):
    u = get_user_by_id(user_id)
    if u and u.get("custom_duration_days"):
        try:
            d = int(u["custom_duration_days"])
            if d > 0: return d
        except: pass
    return get_investment_duration()

def get_min_reinvest_amount():
    try:
        v = float(get_setting("min_reinvest_amount", str(MIN_REINVEST_AMOUNT)))
        return v if v > 0 else MIN_REINVEST_AMOUNT
    except: return MIN_REINVEST_AMOUNT

# ---------- المستويات ----------
def get_levels(): return fetch_all("SELECT * FROM levels ORDER BY min_amount")

def get_level_for_amount(amount):
    return fetch_one("SELECT * FROM levels WHERE min_amount<=? AND (max_amount IS NULL OR max_amount>=?) "
                     "ORDER BY min_amount DESC LIMIT 1", (amount, amount))

def add_level(name, min_amount, max_amount, daily_percent, min_withdrawal=5.0):
    return execute("INSERT INTO levels (name,min_amount,max_amount,daily_percent,min_withdrawal) VALUES (?,?,?,?,?)",
        (name, min_amount, max_amount, daily_percent, min_withdrawal))

def update_level(lid, name, min_amount, max_amount, daily_percent, min_withdrawal=5.0):
    execute("UPDATE levels SET name=?,min_amount=?,max_amount=?,daily_percent=?,min_withdrawal=? WHERE id=?",
            (name, min_amount, max_amount, daily_percent, min_withdrawal, lid))

def delete_level(lid): execute("DELETE FROM levels WHERE id=?", (lid,))

def get_user_applicable_level(user_id):
    inv = fetch_one("SELECT i.amount FROM investments i WHERE i.user_id = ? AND i.is_active=1 ORDER BY i.amount DESC LIMIT 1", (user_id,))
    if not inv: inv = fetch_one("SELECT amount FROM investments WHERE user_id = ? ORDER BY amount DESC LIMIT 1", (user_id,))
    if not inv: return None
    return get_level_for_amount(inv["amount"])

def get_user_min_withdrawal(user_id):
    lvl = get_user_applicable_level(user_id)
    if not lvl: return 5.0
    if lvl.get("min_withdrawal") is not None: return float(lvl["min_withdrawal"])
    return 5.0

# ---------- إيداعات ----------
def create_deposit(user_id, amount, tx_hash):
    return execute("INSERT INTO deposits (user_id,amount,tx_hash) VALUES (?,?,?)", (user_id, amount, tx_hash))

def get_deposit_by_id(did): return fetch_one("SELECT * FROM deposits WHERE id=?", (did,))

def get_deposits(user_id=None, status=None):
    sql = "SELECT d.*, u.telegram_id, u.username, u.first_name FROM deposits d JOIN users u ON u.id=d.user_id"
    cond, params = [], []
    if user_id: cond.append("d.user_id=?"); params.append(user_id)
    if status: cond.append("d.status=?"); params.append(status)
    if cond: sql += " WHERE " + " AND ".join(cond)
    sql += " ORDER BY d.id DESC"
    return fetch_all(sql, params)

def approve_deposit(dep_id, admin_approved_amount=None):
    dep = get_deposit_by_id(dep_id)
    if not dep or dep["status"] != "pending": return False
    amount = admin_approved_amount if admin_approved_amount else dep["amount"]
    lvl = get_level_for_amount(amount)
    if not lvl: return False
    now = damascus_now().isoformat()
    today_iso = damascus_today_iso()

    execute("""INSERT INTO investments
               (user_id,amount,daily_percent,level_id,started_at,funds_returned,status,is_active)
               VALUES (?,?,?,?,?,0,'active',1)""",
            (dep["user_id"], amount, lvl["daily_percent"], lvl["id"], now))

    user = get_user_by_id(dep["user_id"])
    first_inv = user["first_investment_at"] or now

    execute("""UPDATE users SET investment_amount = investment_amount + ?,
               balance = balance + ?, total_deposit = total_deposit + ?,
               first_investment_at = ? WHERE id = ?""",
            (amount, amount, amount, first_inv, dep["user_id"]))

    try: deposit_bonus_pct = float(get_setting("deposit_bonus_percent", "5"))
    except: deposit_bonus_pct = 5.0

    if deposit_bonus_pct > 0:
        deposit_bonus = amount * deposit_bonus_pct / 100
        execute("UPDATE users SET income_balance = income_balance + ?, balance = balance + ? WHERE id = ?",
                (deposit_bonus, deposit_bonus, dep["user_id"]))
        execute("INSERT INTO profits (user_id,investment_id,amount,profit_date) VALUES (?,?,?,?)",
                (dep["user_id"], None, deposit_bonus, today_iso))

    settings = get_settings()
    percentages = [float(settings.get("referral_percent_a", "10")),
                   float(settings.get("referral_percent_b", "3")),
                   float(settings.get("referral_percent_c", "2"))]
    letters = ['a', 'b', 'c']
    current_user = user

    for i in range(3):
        parent_id = current_user.get("referred_by")
        if not parent_id: break
        parent = get_user_by_id(parent_id)
        if not parent: break
        pct = percentages[i]
        if pct > 0:
            bonus = amount * pct / 100
            execute(f"UPDATE users SET income_balance=income_balance+?, balance=balance+?, "
                    f"referral_earnings=referral_earnings+?, "
                    f"referral_earnings_{letters[i]}=referral_earnings_{letters[i]}+? WHERE id=?",
                    (bonus, bonus, bonus, bonus, parent["id"]))
            execute("INSERT INTO profits (user_id,investment_id,amount,profit_date) VALUES (?,?,?,?)",
                    (parent["id"], None, bonus, today_iso))
        current_user = parent

    execute("UPDATE deposits SET status='approved', amount=?, processed_at=? WHERE id=?",
            (amount, now, dep_id))
    return True

def reject_deposit(dep_id):
    execute("UPDATE deposits SET status='rejected', processed_at=? WHERE id=?",
            (damascus_now().isoformat(), dep_id))

# ---------- سحوبات ----------
def create_withdrawal(user_id, amount, wallet_address):
    s = get_settings()
    user = get_user_by_id(user_id)
    if not user: return None, "user_not_found"
    if amount > (user.get("income_balance") or 0): return None, "insufficient"
    min_wd = get_user_min_withdrawal(user_id)
    if amount < min_wd: return None, f"below_min::{min_wd}"
    fee_pct = float(s.get("fee_before_40", "20"))
    if user["first_investment_at"]:
        try:
            start = datetime.fromisoformat(user["first_investment_at"])
            if (damascus_now() - start).days >= 40:
                fee_pct = float(s.get("fee_after_40", "10"))
        except: pass
    fee = amount * fee_pct / 100
    net = amount - fee
    wid = execute("""INSERT INTO withdrawals
                     (user_id,amount,fee,fee_percent,net_amount,wallet_address,is_capital)
                     VALUES (?,?,?,?,?,?,0)""",
                  (user_id, amount, fee, fee_pct, net, wallet_address))
    execute("UPDATE users SET income_balance = income_balance - ?, balance = balance - ? WHERE id=?",
            (amount, amount, user_id))
    return wid, None

def get_withdrawal_by_id(wid): return fetch_one("SELECT * FROM withdrawals WHERE id=?", (wid,))

def get_withdrawals(user_id=None, status=None):
    sql = "SELECT w.*, u.telegram_id, u.username, u.first_name FROM withdrawals w JOIN users u ON u.id=w.user_id"
    cond, params = [], []
    if user_id: cond.append("w.user_id=?"); params.append(user_id)
    if status: cond.append("w.status=?"); params.append(status)
    if cond: sql += " WHERE " + " AND ".join(cond)
    sql += " ORDER BY w.id DESC"
    return fetch_all(sql, params)

def approve_withdrawal(wid):
    w = get_withdrawal_by_id(wid)
    if not w or w["status"] != "pending": return False
    execute("UPDATE users SET total_withdrawn=total_withdrawn+? WHERE id=?", (w["amount"], w["user_id"]))
    execute("UPDATE withdrawals SET status='approved', processed_at=? WHERE id=?",
            (damascus_now().isoformat(), wid))
    return True

def reject_withdrawal(wid, reason=""):
    w = get_withdrawal_by_id(wid)
    if not w or w["status"] != "pending": return False
    execute("UPDATE users SET income_balance = income_balance + ?, balance = balance + ? WHERE id=?",
            (w["amount"], w["amount"], w["user_id"]))
    execute("UPDATE withdrawals SET status='rejected', reject_reason=?, processed_at=? WHERE id=?",
            (reason, damascus_now().isoformat(), wid))
    return True

# ---------- استثمارات ----------
def get_all_investments(status_filter=None):
    sql = """SELECT i.*, u.telegram_id, u.username, u.first_name, u.phone
             FROM investments i JOIN users u ON u.id=i.user_id"""
    if status_filter == "active":
        sql += " WHERE i.is_active=1"
    elif status_filter == "inactive":
        sql += (" WHERE i.is_active=0 AND COALESCE(i.status,'') NOT IN "
                "('matured','reinvested','withdrawn','split','external_pending')")
    elif status_filter == "matured":
        sql += " WHERE i.status='matured'"
    sql += " ORDER BY i.id DESC"
    rows = fetch_all(sql)
    for r in rows:
        try:
            r["effective_duration"] = get_effective_duration(r["user_id"])
        except:
            r["effective_duration"] = get_investment_duration()
        pd_row = fetch_one(
            "SELECT COUNT(DISTINCT profit_date) as c FROM profits WHERE investment_id=?",
            (r["id"],)
        )
        r["profit_days"] = (pd_row["c"] if pd_row else 0) or 0
    return rows

def get_investment_by_id(inv_id): return fetch_one("SELECT * FROM investments WHERE id=?", (inv_id,))

def deactivate_investment(inv_id, reason="manual"):
    execute("UPDATE investments SET is_active=0, deactivated_at=?, deactivation_reason=?, status='stopped' WHERE id=?",
            (damascus_now().isoformat(), reason, inv_id))
    return True

def activate_investment(inv_id):
    execute("UPDATE investments SET is_active=1, deactivated_at=NULL, deactivation_reason=NULL, status='active' WHERE id=?", (inv_id,))
    return True

def force_mature_investment(inv_id):
    inv = fetch_one("SELECT * FROM investments WHERE id=?", (inv_id,))
    if not inv: return False, "not_found"
    if inv.get("status") == "matured": return True, "already_matured"
    now = damascus_now().isoformat()
    execute("""UPDATE users SET
               investment_amount = investment_amount - ?,
               income_balance = income_balance + ?,
               balance = balance + ?
               WHERE id = ?""",
            (inv["amount"], inv["amount"], inv["amount"], inv["user_id"]))
    execute("""UPDATE investments SET is_active=0, deactivated_at=?,
               deactivation_reason='matured', status='matured',
               matured_at=?, funds_returned=1 WHERE id=?""",
            (now, now, inv_id))
    return True, "matured"

def get_investment_stats():
    r = fetch_one("""
        SELECT COUNT(*) as total,
          SUM(CASE WHEN is_active=1 THEN 1 ELSE 0 END) as active,
          SUM(CASE WHEN is_active=0
                   AND COALESCE(status,'') NOT IN
                       ('matured','reinvested','withdrawn','split','external_pending')
                   THEN 1 ELSE 0 END) as stopped,
          SUM(CASE WHEN status='matured' THEN 1 ELSE 0 END) as matured,
          COALESCE(SUM(CASE WHEN is_active=1 THEN amount ELSE 0 END),0) as active_amount
        FROM investments
    """)
    return {"total": r["total"] or 0, "active": r["active"] or 0,
            "stopped": r["stopped"] or 0, "matured": r["matured"] or 0,
            "active_amount": round(r["active_amount"] or 0, 2)}

def get_matured_investments(user_id):
    return fetch_all("""SELECT i.*, l.name AS level_name FROM investments i
        LEFT JOIN levels l ON l.id = i.level_id
        WHERE i.user_id=? AND i.status='matured' ORDER BY i.matured_at DESC""", (user_id,))

def get_all_matured_investments():
    return fetch_all("""SELECT i.*, u.telegram_id, u.username, u.first_name
        FROM investments i JOIN users u ON u.id=i.user_id
        WHERE i.status='matured' ORDER BY i.matured_at DESC""")

def get_unnotified_matured():
    return fetch_all("""SELECT i.*, u.telegram_id, u.username, u.first_name
        FROM investments i JOIN users u ON u.id=i.user_id
        WHERE i.status='matured' AND COALESCE(i.maturity_notified,0)=0""")

def mark_matured_notified(inv_id):
    execute("UPDATE investments SET maturity_notified=1 WHERE id=?", (inv_id,))

def has_active_investment(user_id):
    """يتحقق إن كان لدى المستخدم استثمار نشط."""
    r = fetch_one("""
        SELECT id FROM investments
        WHERE user_id=? AND is_active=1 AND status='active'
        LIMIT 1
    """, (user_id,))
    return bool(r)

def reinvest_from_income(user_id, amount):
    """إعادة استثمار مبلغ من محفظة الدخل. الحد الأدنى = min_reinvest_amount.
    ⚠️ ممنوع إذا كان هناك استثمار نشط."""
    user = get_user_by_id(user_id)
    if not user: return False, "user_not_found", None

    # ✅ منع إعادة الاستثمار أثناء وجود استثمار نشط
    if has_active_investment(user_id):
        return False, "has_active_investment", None

    min_ra = get_min_reinvest_amount()
    if amount < min_ra:
        return False, "below_min", {"min": min_ra}
    if amount > (user.get("income_balance") or 0):
        return False, "insufficient", {"balance": user.get("income_balance") or 0}
    lvl = get_level_for_amount(amount)
    if not lvl: return False, "no_level", None
    now = damascus_now().isoformat()
    execute("""UPDATE users SET
               income_balance = income_balance - ?,
               balance = balance - ?,
               investment_amount = investment_amount + ?
               WHERE id = ?""",
            (amount, amount, amount, user_id))
    new_id = execute("""INSERT INTO investments
                        (user_id, amount, daily_percent, level_id, started_at,
                         is_active, funds_returned, status)
                        VALUES (?,?,?,?,?,1,0,'active')""",
                     (user_id, amount, lvl["daily_percent"], lvl["id"], now))
    return True, "ok", {
        "investment_id": new_id,
        "amount": amount,
        "level_name": lvl["name"],
        "daily_percent": lvl["daily_percent"],
    }

# ---------- الأرباح ----------
def calculate_daily_profits():
    """
    يعطي ربح اليوم، وعند انتهاء المدة يُرجع رأس المال إلى محفظة الدخل تلقائياً.
    ⚠️ لا يوزّع ربحاً في نفس يوم إنشاء الاستثمار — يبدأ من الغد.
    """
    today_iso = damascus_today_iso()
    now = damascus_now()
    invs = fetch_all("SELECT * FROM investments WHERE is_active=1 AND status='active'")
    counted = 0
    total_amount = 0.0
    matured = 0

    for inv in invs:
        try: duration_days = get_effective_duration(inv["user_id"])
        except Exception as e:
            print(f"duration err for inv {inv['id']}:", e); continue

        try:
            start_dt = datetime.fromisoformat(inv["started_at"])
            if start_dt.date() >= now.date():
                continue
        except Exception:
            pass

        already = fetch_one("SELECT id FROM profits WHERE investment_id=? AND profit_date=?",
                            (inv["id"], today_iso))
        if not already:
            profit = inv["amount"] * inv["daily_percent"] / 100
            execute("UPDATE users SET income_balance = income_balance + ?, balance = balance + ? WHERE id=?",
                    (profit, profit, inv["user_id"]))
            execute("INSERT INTO profits (user_id,investment_id,amount,profit_date) VALUES (?,?,?,?)",
                    (inv["user_id"], inv["id"], profit, today_iso))
            counted += 1
            total_amount += profit

        pd = fetch_one("SELECT COUNT(DISTINCT profit_date) as c FROM profits WHERE investment_id=?",
                       (inv["id"],))["c"] or 0

        if pd >= duration_days:
            execute("""UPDATE users SET
                       investment_amount = investment_amount - ?,
                       income_balance = income_balance + ?,
                       balance = balance + ?
                       WHERE id = ?""",
                    (inv["amount"], inv["amount"], inv["amount"], inv["user_id"]))
            execute("""UPDATE investments SET
                       funds_returned=1, is_active=0, status='matured',
                       matured_at=?, deactivation_reason='matured'
                       WHERE id = ?""",
                    (now.isoformat(), inv["id"]))
            matured += 1
            print(f"🎉 Investment #{inv['id']} matured → {inv['amount']:.2f} USDT returned to income")

    return counted, total_amount, matured

def manual_add_profit(user_id, amount, note=""):
    user = get_user_by_id(user_id)
    if not user: return False
    now = damascus_now().isoformat()
    execute("UPDATE users SET income_balance = income_balance + ?, balance = balance + ? WHERE id=?",
            (amount, amount, user_id))
    execute("INSERT INTO profits (user_id,investment_id,amount,profit_date,created_at) VALUES (?,?,?,?,?)",
            (user_id, None, amount, damascus_today_iso(), now))
    return True

def manual_deduct_balance(user_id, amount, note=""):
    user = get_user_by_id(user_id)
    if not user: return False, "user_not_found"
    if amount <= 0: return False, "invalid_amount"
    if amount > (user.get("income_balance") or 0): return False, "insufficient"
    now = damascus_now().isoformat()
    execute("UPDATE users SET income_balance = income_balance - ?, balance = balance - ? WHERE id = ?",
            (amount, amount, user_id))
    execute("INSERT INTO profits (user_id,investment_id,amount,profit_date,created_at) VALUES (?,?,?,?,?)",
            (user_id, None, -amount, damascus_today_iso(), now))
    return True, None

def get_user_profits(user_id, limit=100):
    return fetch_all("""SELECT p.id, p.amount, p.profit_date, p.created_at, p.investment_id,
        i.amount as investment_amount, i.daily_percent
        FROM profits p LEFT JOIN investments i ON i.id = p.investment_id
        WHERE p.user_id = ? ORDER BY p.id DESC LIMIT ?""", (user_id, limit))

def get_user_profit_summary(user_id):
    active_inv = fetch_one("""SELECT id, started_at, amount FROM investments
        WHERE user_id=? AND is_active=1 AND status='active' ORDER BY id DESC LIMIT 1""", (user_id,))

    if active_inv:
        inv_row = fetch_one("""SELECT COUNT(DISTINCT profit_date) as days,
            COALESCE(SUM(amount),0) as inv_total FROM profits WHERE investment_id = ?""", (active_inv["id"],))
        investment_days = inv_row["days"] or 0
        inv_total = inv_row["inv_total"] or 0
    else:
        investment_days = 0
        inv_total = 0

    all_row = fetch_one("SELECT COALESCE(SUM(amount),0) as total FROM profits WHERE user_id = ?", (user_id,))
    today = damascus_today_iso()
    today_row = fetch_one("SELECT COALESCE(SUM(amount),0) as today_total FROM profits WHERE user_id = ? AND profit_date = ?",
                          (user_id, today))
    duration = get_effective_duration(user_id)
    recovery_remaining = max(0, duration - investment_days)
    avg_daily = (inv_total / investment_days) if investment_days > 0 else 0

    return {
        "total_days": investment_days,
        "investment_days": investment_days,
        "duration_days": duration,
        "total_earned": round(all_row["total"] or 0, 2),
        "avg_daily": round(avg_daily, 2),
        "today_earned": round(today_row["today_total"] or 0, 2),
        "recovery_days_remaining": recovery_remaining,
    }

# ---------- إحصائيات ----------
def get_today_stats():
    today = damascus_today_iso()
    r = fetch_one("SELECT COUNT(*) as count, COALESCE(SUM(amount),0) as total FROM profits WHERE profit_date=?", (today,))
    deposits = fetch_one("SELECT COUNT(*) as count, COALESCE(SUM(amount),0) as total FROM deposits WHERE status='approved' AND substr(processed_at,1,10)=?", (today,))
    withdrawals = fetch_one("SELECT COUNT(*) as count, COALESCE(SUM(net_amount),0) as total FROM withdrawals WHERE status='approved' AND substr(processed_at,1,10)=?", (today,))
    pending_d = fetch_one("SELECT COUNT(*) as c FROM deposits WHERE status='pending'")["c"]
    pending_w = fetch_one("SELECT COUNT(*) as c FROM withdrawals WHERE status='pending'")["c"]
    return {"profit_count": r["count"], "profit_total": round(r["total"], 2),
            "deposit_count": deposits["count"], "deposit_total": round(deposits["total"], 2),
            "withdrawal_count": withdrawals["count"], "withdrawal_total": round(withdrawals["total"], 2),
            "pending_deposits": pending_d, "pending_withdrawals": pending_w}

def get_stats():
    return {"users": fetch_one("SELECT COUNT(*) c FROM users")["c"],
            "deposits_pending": fetch_one("SELECT COUNT(*) c FROM deposits WHERE status='pending'")["c"],
            "withdrawals_pending": fetch_one("SELECT COUNT(*) c FROM withdrawals WHERE status='pending'")["c"],
            "total_deposit": fetch_one("SELECT COALESCE(SUM(amount),0) s FROM deposits WHERE status='approved'")["s"],
            "total_withdrawn": fetch_one("SELECT COALESCE(SUM(net_amount),0) s FROM withdrawals WHERE status='approved'")["s"],
            "active_investments": fetch_one("SELECT COUNT(*) c FROM investments WHERE is_active=1")["c"],
            "total_balance": fetch_one("SELECT COALESCE(SUM(balance),0) s FROM users")["s"]}

def get_referrals_tree(user_id):
    la = fetch_all("""SELECT id, first_name, username, created_at, total_deposit,
        CASE WHEN total_deposit > 0 THEN 1 ELSE 0 END as has_deposited
        FROM users WHERE referred_by=? ORDER BY total_deposit DESC, id DESC""", (user_id,))
    ia = [u["id"] for u in la]
    lb = []
    if ia:
        ph = ",".join("?" * len(ia))
        lb = fetch_all(f"""SELECT id, first_name, username, created_at, referred_by, total_deposit,
            CASE WHEN total_deposit > 0 THEN 1 ELSE 0 END as has_deposited
            FROM users WHERE referred_by IN ({ph}) ORDER BY total_deposit DESC, id DESC""", tuple(ia))
    ib = [u["id"] for u in lb]
    lc = []
    if ib:
        ph = ",".join("?" * len(ib))
        lc = fetch_all(f"""SELECT id, first_name, username, created_at, referred_by, total_deposit,
            CASE WHEN total_deposit > 0 THEN 1 ELSE 0 END as has_deposited
            FROM users WHERE referred_by IN ({ph}) ORDER BY total_deposit DESC, id DESC""", tuple(ib))
    return {"a": la, "b": lb, "c": lc}

def get_referrals(user_id):
    return fetch_all("SELECT id,first_name,username,created_at FROM users WHERE referred_by=?", (user_id,))

def get_daily_profit_stats(days=30):
    out = []
    today = datetime.now(DAMASCUS_TZ).date()
    for i in range(days-1, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        r = fetch_one("SELECT COALESCE(SUM(amount),0) s FROM profits WHERE profit_date=?", (d,))
        out.append({"date": d, "total": round(r["s"], 2)})
    return out

def get_daily_deposit_stats(days=30):
    out = []
    today = datetime.now(DAMASCUS_TZ).date()
    for i in range(days-1, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        r = fetch_one("SELECT COALESCE(SUM(amount),0) s FROM deposits WHERE status='approved' AND substr(processed_at,1,10)=?", (d,))
        out.append({"date": d, "total": round(r["s"], 2)})
    return out

def users_to_csv():
    users = get_all_users()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["ID","Telegram ID","Username","First Name","Phone","Balance","Investment Amount","Income Balance",
                "Total Deposit","Total Withdrawn","Ref Earnings","Ref A","Ref B","Ref C",
                "Custom Duration","Language","First Investment","Created At"])
    for u in users:
        w.writerow([u["id"], u["telegram_id"], u["username"] or "", u["first_name"] or "",
                    u["phone"] or "", round(u["balance"],2),
                    round(u.get("investment_amount",0),2), round(u.get("income_balance",0),2),
                    round(u["total_deposit"],2), round(u["total_withdrawn"],2), round(u["referral_earnings"],2),
                    round(u.get("referral_earnings_a",0),2), round(u.get("referral_earnings_b",0),2),
                    round(u.get("referral_earnings_c",0),2), u.get("custom_duration_days") or "",
                    u.get("language") or "ar", u["first_investment_at"] or "", u["created_at"] or ""])
    return buf.getvalue()

def transactions_to_csv():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Type","ID","User TG ID","Name","Amount","Fee","Net","Status","Wallet/TX","Created At"])
    for d in fetch_all("SELECT d.*, u.telegram_id, u.first_name FROM deposits d JOIN users u ON u.id=d.user_id ORDER BY d.id DESC"):
        w.writerow(["DEPOSIT", d["id"], d["telegram_id"], d["first_name"] or "",
                    round(d["amount"],2), 0, round(d["amount"],2), d["status"], d["tx_hash"] or "", d["created_at"]])
    for x in fetch_all("SELECT w.*, u.telegram_id, u.first_name FROM withdrawals w JOIN users u ON u.id=w.user_id ORDER BY w.id DESC"):
        w.writerow(["WITHDRAWAL_CAPITAL" if x.get("is_capital") else "WITHDRAWAL",
                    x["id"], x["telegram_id"], x["first_name"] or "",
                    round(x["amount"],2), round(x["fee"],2), round(x["net_amount"],2),
                    x["status"], x["wallet_address"] or "", x["created_at"]])
    return buf.getvalue()

def profits_to_csv():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Profit ID","User TG ID","Name","Amount","Date","Investment Amount","Daily %"])
    rows = fetch_all("""SELECT p.*, u.telegram_id, u.first_name, i.amount as inv_amount, i.daily_percent
        FROM profits p JOIN users u ON u.id = p.user_id
        LEFT JOIN investments i ON i.id = p.investment_id ORDER BY p.id DESC""")
    for r in rows:
        w.writerow([r["id"], r["telegram_id"], r["first_name"] or "",
                    round(r["amount"], 4), r["profit_date"] or "",
                    round(r["inv_amount"] or 0, 2), r["daily_percent"] or 0])
    return buf.getvalue()