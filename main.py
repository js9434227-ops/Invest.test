import json, hmac, hashlib, threading, time, urllib.request, urllib.error, mimetypes, re, base64, os
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from datetime import datetime, timezone, timedelta
from urllib.parse import parse_qsl, urlparse, parse_qs

import db
import i18n
from config import *

TG_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"
ADMIN_IDS_INT = []
for x in ADMIN_IDS:
    try: ADMIN_IDS_INT.append(int(x))
    except: pass
print(f"👑 Admins loaded: {ADMIN_IDS_INT}")

def is_admin_id(tg_id):
    try: return int(tg_id) in ADMIN_IDS_INT
    except: return False

def sanitize_telegram_html(text):
    if not text: return ""
    allowed = r'</?(b|strong|i|em|u|ins|s|strike|del|a|code|pre|span|tg-spoiler)(\s+[^>]*)?>'
    text = re.sub(r'<[^>]+>', lambda m: m.group(0) if re.match(allowed, m.group(0)) else '', text)
    text = re.sub(r'&(?!(amp|lt|gt|quot|#\d+|#x[0-9a-fA-F]+);)', '&amp;', text)
    return text

def strip_all_html(text): return re.sub(r'<[^>]+>', '', text or "")

def tg_api(method, **kwargs):
    url = f"{TG_BASE}/{method}"
    data = json.dumps(kwargs).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))

def send_message_safe(chat_id, text, reply_markup=None):
    try: return tg_api("sendMessage", chat_id=chat_id, text=text, parse_mode="HTML", reply_markup=reply_markup)
    except urllib.error.HTTPError as e:
        err = e.read().decode('utf-8', errors='ignore'); print("sendMessage HTML failed:", err)
        clean = strip_all_html(text)
        try: return tg_api("sendMessage", chat_id=chat_id, text=clean, reply_markup=reply_markup)
        except Exception as e2: print("sendMessage plain failed:", e2); return None
    except Exception as e: print("sendMessage error:", e); return None

def send_document_safe(chat_id, document_bytes, filename, caption=""):
    try:
        boundary = "----InvestBotBoundary" + hashlib.sha256(os.urandom(16)).hexdigest()[:16]
        parts = []
        parts.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"chat_id\"\r\n\r\n{chat_id}\r\n").encode("utf-8"))
        if caption:
            parts.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\n{caption}\r\n").encode("utf-8"))
            parts.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"parse_mode\"\r\n\r\nHTML\r\n").encode("utf-8"))
        if filename.lower().endswith(".html") or filename.lower().endswith(".htm"): mime = "text/html"
        elif filename.lower().endswith(".csv"): mime = "text/csv"
        else: mime = "application/octet-stream"
        parts.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"document\"; filename=\"{filename}\"\r\nContent-Type: {mime}\r\n\r\n").encode("utf-8"))
        parts.append(document_bytes)
        parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
        body = b"".join(parts)
        req = urllib.request.Request(f"{TG_BASE}/sendDocument", data=body,
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e: print("sendDocument error:", e); return None

def send_photo_safe(chat_id, image_bytes, filename="deposit.jpg", caption=""):
    try:
        boundary = "----InvestBotBoundary" + hashlib.sha256(os.urandom(16)).hexdigest()[:16]
        parts = []
        parts.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"chat_id\"\r\n\r\n{chat_id}\r\n").encode("utf-8"))
        if caption:
            parts.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\n{caption}\r\n").encode("utf-8"))
            parts.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"parse_mode\"\r\n\r\nHTML\r\n").encode("utf-8"))
        ctype = "image/jpeg" if filename.lower().endswith((".jpg", ".jpeg")) else "image/png"
        parts.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"{filename}\"\r\nContent-Type: {ctype}\r\n\r\n").encode("utf-8"))
        parts.append(image_bytes)
        parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
        body = b"".join(parts)
        req = urllib.request.Request(f"{TG_BASE}/sendPhoto", data=body,
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e: print("sendPhoto error:", e); return None

def notify_user(telegram_id, text): send_message_safe(telegram_id, sanitize_telegram_html(text))

def notify_admins(text):
    safe = sanitize_telegram_html(text)
    for aid in ADMIN_IDS_INT:
        try: tg_api("sendMessage", chat_id=aid, text=safe, parse_mode="HTML")
        except Exception as e: print(f"Notify admin {aid} err:", e)

def notify_admins_with_markup(text, reply_markup):
    safe = sanitize_telegram_html(text)
    for aid in ADMIN_IDS_INT:
        try: tg_api("sendMessage", chat_id=aid, text=safe, parse_mode="HTML", reply_markup=reply_markup)
        except Exception as e: print(f"Notify admin {aid} err:", e)

def notify_user_with_markup(telegram_id, text, reply_markup):
    safe = sanitize_telegram_html(text)
    try: tg_api("sendMessage", chat_id=telegram_id, text=safe, parse_mode="HTML", reply_markup=reply_markup)
    except urllib.error.HTTPError as e:
        err = e.read().decode('utf-8', errors='ignore'); print("notify_user_with_markup HTML failed:", err)
        clean = strip_all_html(text)
        try: tg_api("sendMessage", chat_id=telegram_id, text=clean, reply_markup=reply_markup)
        except Exception as e2: print("notify_user_with_markup plain failed:", e2)

def notify_admins_async(text, reply_markup=None):
    def worker():
        try:
            if reply_markup: notify_admins_with_markup(text, reply_markup)
            else: notify_admins(text)
        except Exception as e: print("notify_admins_async err:", e)
    threading.Thread(target=worker, daemon=True).start()

def notify_user_async(telegram_id, text, reply_markup=None):
    def worker():
        try:
            if reply_markup: notify_user_with_markup(telegram_id, text, reply_markup)
            else: notify_user(telegram_id, text)
        except Exception as e: print("notify_user_async err:", e)
    threading.Thread(target=worker, daemon=True).start()

def broadcast_message(text, delay=0.05):
    ids = db.get_all_telegram_ids(); success, failed = 0, 0
    safe_text = sanitize_telegram_html(text)
    for tg_id in ids:
        try:
            tg_api("sendMessage", chat_id=tg_id, text=safe_text, parse_mode="HTML")
            success += 1
        except Exception as e: failed += 1; print(f"Broadcast fail {tg_id}:", e)
        time.sleep(delay)
    return success, failed

def validate_init_data(init_data):
    try:
        parsed = dict(parse_qsl(init_data, strict_parsing=True))
        hash_ = parsed.pop("hash", None)
        if not hash_: return None
        dcs = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
        secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        calc = hmac.new(secret, dcs.encode(), hashlib.sha256).hexdigest()
        if calc != hash_: return None
        return json.loads(parsed.get("user", "{}"))
    except Exception: return None

def get_start_keyboard():
    buttons = [[{"text": "💼 فتح التطبيق", "web_app": {"url": WEBAPP_URL}}]]
    support = db.get_setting("support_username", "")
    if support: buttons.append([{"text": "💬 الدعم الفني", "url": f"https://t.me/{support}"}])
    return {"inline_keyboard": buttons}

def handle_start(chat_id, user, text):
    args = text.split(maxsplit=1); ref_id = None
    if len(args) > 1 and args[1].startswith("ref_"):
        try: ref_id = int(args[1][4:])
        except: pass
    tg_id = user.get("id")
    u = db.get_user_by_tg(tg_id)
    if not u:
        ref_internal = None
        if ref_id and ref_id != tg_id:
            r = db.get_user_by_tg(ref_id)
            if r: ref_internal = r["id"]
        db.create_user(tg_id, user.get("username"), user.get("first_name"), ref_internal)
    send_message_safe(chat_id, START_MESSAGE, reply_markup=get_start_keyboard())

def handle_update(upd):
    msg = upd.get("message")
    if not msg: return
    text = msg.get("text", ""); chat_id = msg["chat"]["id"]; user = msg.get("from", {})
    if text.startswith("/start"): handle_start(chat_id, user, text)
    elif text.startswith("/id"):
        try:
            tg_id = user.get("id")
            reply = (f"🆔 <b>Your ID:</b> <code>{tg_id}</code>\n"
                     f"👑 <b>Is Admin:</b> {is_admin_id(tg_id)}\n"
                     f"⚙️ <b>Configured:</b> <code>{ADMIN_IDS_INT}</code>")
            tg_api("sendMessage", chat_id=chat_id, text=reply, parse_mode="HTML")
        except Exception as e: print("cmd_id err:", e)

def bot_polling():
    print("🤖 Bot polling started")
    try:
        tg_api("deleteWebhook", drop_pending_updates=True); print("🔗 Webhook cleared")
    except Exception as e: print("deleteWebhook err:", e)
    offset = 0; consecutive_errors = 0
    while True:
        try:
            resp = tg_api("getUpdates", offset=offset, timeout=20)
            for upd in resp.get("result", []):
                offset = upd["update_id"] + 1
                try: handle_update(upd)
                except Exception as e: print("Handler err:", e)
            consecutive_errors = 0
        except urllib.error.URLError as e:
            consecutive_errors += 1
            wait = min(30, 2 ** min(consecutive_errors, 4))
            print(f"⚠️ Network err ({consecutive_errors}): {e}. Retry in {wait}s")
            time.sleep(wait)
        except Exception as e:
            consecutive_errors += 1; print(f"Poll err ({consecutive_errors}):", e); time.sleep(5)

def notify_matured_users():
    matured = db.get_unnotified_matured()
    for inv in matured:
        try:
            lang = db.get_user_language(inv["telegram_id"])
            btn_label = "💼 فتح التطبيق" if lang == 'ar' else "💼 Open App"
            kb = {"inline_keyboard": [[{"text": btn_label, "web_app": {"url": WEBAPP_URL}}]]}
            notify_user_async(inv["telegram_id"],
                i18n.t('notif.matured', lang, amount=f"{inv['amount']:.2f}", date=inv['started_at'][:10]), kb)
            db.mark_matured_notified(inv["id"])
        except Exception as e: print(f"notify matured err for {inv['telegram_id']}:", e)

def generate_html_report():
    from datetime import datetime as _dt
    now = _dt.now().strftime("%Y-%m-%d %H:%M")
    users = db.get_all_users()
    deposits = db.fetch_all("SELECT d.*, u.telegram_id, u.first_name FROM deposits d JOIN users u ON u.id=d.user_id ORDER BY d.id DESC LIMIT 200")
    withdrawals = db.fetch_all("SELECT w.*, u.telegram_id, u.first_name FROM withdrawals w JOIN users u ON u.id=w.user_id ORDER BY w.id DESC LIMIT 200")
    profits = db.fetch_all("SELECT p.*, u.telegram_id, u.first_name FROM profits p JOIN users u ON u.id=p.user_id ORDER BY p.id DESC LIMIT 300")
    stats = db.get_stats()

    def sb(s):
        if s == 'approved': return '<span class="badge ok">✓ مقبول</span>'
        if s == 'rejected': return '<span class="badge no">✕ مرفوض</span>'
        return '<span class="badge wait">⏳ معلق</span>'

    html = f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>تقرير INVEST BOT</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'Segoe UI',Tahoma,Arial,sans-serif;background:linear-gradient(135deg,#050b14,#0c1a2b);color:#e6edf3;padding:20px;line-height:1.6}}
.container{{max-width:1400px;margin:auto}}
.header{{background:linear-gradient(135deg,#0a1929,#1a3a5c);border:1px solid rgba(229,185,58,.35);border-radius:20px;padding:28px 24px;margin-bottom:20px;text-align:center}}
.header h1{{font-size:32px;font-weight:900;color:#f7d569}}
.header .date{{color:#7f95ad;font-size:14px;margin-top:8px}}
.stats-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px;margin-bottom:24px}}
.stat{{background:#0f2237;border:1px solid rgba(255,255,255,.08);border-radius:16px;padding:20px 16px;text-align:center}}
.stat .label{{color:#7f95ad;font-size:12px;margin-bottom:8px}}
.stat .value{{font-size:26px;font-weight:900;color:#fff}}
.card{{background:#0f2237;border:1px solid rgba(255,255,255,.08);border-radius:20px;padding:20px;margin-bottom:20px}}
.card h2{{font-size:20px;font-weight:900;margin-bottom:16px;color:#e5b93a;padding-bottom:12px;border-bottom:2px solid rgba(229,185,58,.2)}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th{{padding:14px 12px;color:#f7d569;text-align:right;font-size:12px;border-bottom:2px solid rgba(229,185,58,.3)}}
td{{padding:12px;border-bottom:1px solid rgba(255,255,255,.04);color:#cbd5e1}}
.badge{{display:inline-block;padding:3px 10px;border-radius:999px;font-size:11px;font-weight:700}}
.badge.ok{{background:rgba(16,185,129,.15);color:#6ee7b7}}
.badge.no{{background:rgba(239,68,68,.15);color:#fca5a5}}
.badge.wait{{background:rgba(245,158,11,.15);color:#fcd34d}}
.money{{font-weight:800;color:#34d399;font-family:monospace}}
.mono{{font-family:monospace;font-size:11.5px;color:#7f95ad;word-break:break-all}}
.empty{{text-align:center;padding:40px;color:#7f95ad}}
</style></head><body><div class="container">
<div class="header"><h1>📈 INVEST BOT</h1><div class="date">📅 {now}</div></div>
<div class="stats-grid">
<div class="stat"><div class="label">👥 المستخدمون</div><div class="value">{stats['users']}</div></div>
<div class="stat"><div class="label">💰 الإيداعات</div><div class="value">{stats['total_deposit']:.2f}</div></div>
<div class="stat"><div class="label">💸 السحوبات</div><div class="value">{stats['total_withdrawn']:.2f}</div></div>
<div class="stat"><div class="label">⚡ نشطة</div><div class="value">{stats['active_investments']}</div></div>
<div class="stat"><div class="label">💰 أرصدة</div><div class="value">{stats['total_balance']:.2f}</div></div>
<div class="stat"><div class="label">⏳ إيداع معلق</div><div class="value">{stats['deposits_pending']}</div></div>
<div class="stat"><div class="label">⏳ سحب معلق</div><div class="value">{stats['withdrawals_pending']}</div></div>
</div>
<div class="card"><h2>👥 المستخدمون ({len(users)})</h2>
<table><thead><tr><th>ID</th><th>Telegram</th><th>الاسم</th><th>الهاتف</th><th>الرصيد</th><th>الاستثمار</th><th>الدخل</th><th>إيداع</th><th>سحب</th><th>إحالات</th></tr></thead><tbody>
"""
    if not users: html += '<tr><td colspan="10" class="empty">لا يوجد</td></tr>'
    else:
        for u in users:
            html += f"""<tr><td>{u['id']}</td><td class="mono">{u['telegram_id']}</td>
              <td>{u.get('first_name') or '-'}</td><td class="mono">{u.get('phone') or '-'}</td>
              <td class="money">{u.get('balance',0):.2f}</td><td class="money">{u.get('investment_amount',0):.2f}</td>
              <td class="money">{u.get('income_balance',0):.2f}</td><td class="money">{u.get('total_deposit',0):.2f}</td>
              <td class="money">{u.get('total_withdrawn',0):.2f}</td><td class="money">{u.get('referral_earnings',0):.2f}</td></tr>"""
    html += """</tbody></table></div>
<div class="card"><h2>💳 آخر المعاملات</h2>
<table><thead><tr><th>النوع</th><th>#</th><th>المستخدم</th><th>المبلغ</th><th>العمولة</th><th>الصافي</th><th>الحالة</th><th>التاريخ</th></tr></thead><tbody>"""
    tx = []
    for d in deposits:
        tx.append({"id": d['id'], "type": "إيداع", "is_cap": False,
                   "user": f"{d.get('first_name','-')} (@{d.get('telegram_id','')})",
                   "amount": d['amount'], "fee": 0, "net": d['amount'],
                   "status": d['status'], "date": (d.get('created_at') or '')[:19]})
    for w in withdrawals:
        tx.append({"id": w['id'], "type": "سحب رأس مال" if w.get('is_capital') else "سحب",
                   "is_cap": bool(w.get('is_capital')),
                   "user": f"{w.get('first_name','-')} (@{w.get('telegram_id','')})",
                   "amount": w['amount'], "fee": w['fee'], "net": w['net_amount'],
                   "status": w['status'], "date": (w.get('created_at') or '')[:19]})
    if not tx: html += '<tr><td colspan="8" class="empty">لا يوجد</td></tr>'
    else:
        for t in tx[:200]:
            icon = "💳" if t['type'] == "إيداع" else ("💰" if t['is_cap'] else "💸")
            html += f"""<tr><td>{icon} {t['type']}</td><td>{t['id']}</td><td>{t['user']}</td>
              <td class="money">{t['amount']:.2f}</td><td class="money">{t['fee']:.2f}</td>
              <td class="money">{t['net']:.2f}</td><td>{sb(t['status'])}</td><td class="mono">{t['date']}</td></tr>"""
    html += """</tbody></table></div>
<div class="card"><h2>📊 آخر الأرباح</h2>
<table><thead><tr><th>#</th><th>المستخدم</th><th>المبلغ</th><th>النوع</th><th>التاريخ</th></tr></thead><tbody>"""
    if not profits: html += '<tr><td colspan="5" class="empty">لا يوجد</td></tr>'
    else:
        for p in profits[:300]:
            is_bonus = p.get('investment_id') is None
            ptype = "💸 خصم" if (is_bonus and p['amount'] < 0) else ("🎁 مكافأة" if is_bonus else "📈 ربح")
            sign = "+" if p['amount'] >= 0 else ""
            html += f"""<tr><td>{p['id']}</td><td>{p.get('first_name','-')} (@{p.get('telegram_id','')})</td>
              <td class="money">{sign}{p['amount']:.4f}</td><td>{ptype}</td><td class="mono">{p.get('profit_date') or ''}</td></tr>"""
    html += """</tbody></table></div>
<div style="text-align:center;color:#7f95ad;font-size:12px;padding:20px;">🤖 INVEST BOT</div>
</div></body></html>"""
    return html.encode("utf-8")

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def handle(self):
        try: super().handle()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): pass
    def handle_one_request(self):
        try: super().handle_one_request()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True

    def _json(self, data, status=200):
        try:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type,X-Init-Data")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): pass

    def _html(self, html):
        try:
            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): pass

    def _auth(self):
        u = validate_init_data(self.headers.get("X-Init-Data", ""))
        if not u: self._json({"error": "invalid init data"}, 401); return None
        return u

    def _admin(self):
        u = self._auth()
        if not u: return None
        if not is_admin_id(u["id"]): self._json({"error": "admin only"}, 403); return None
        return u

    def _check_phone(self):
        """يتحقق من وجود رقم هاتف مسجل — يمنع الجميع (بما فيهم الأدمن)."""
        u = validate_init_data(self.headers.get("X-Init-Data", ""))
        if not u: return True   # خارج الـ WebApp
        user = db.get_user_by_tg(u["id"])
        if not user: return True   # سيُنشأ عبر /api/me
        if not user.get("phone"): return False
        return True

    def _read_json(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n).decode("utf-8")) if n else {}

    def _path(self): return urlparse(self.path).path.rstrip("/") or "/"

    def do_OPTIONS(self):
        try:
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type,X-Init-Data")
            self.end_headers()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): pass

    def do_GET(self):
        p = self._path()
        try:
            phone_whitelist = (
                "/api/me", "/api/support", "/api/check-subscription",
            )
            if p.startswith("/api/") and p not in phone_whitelist:
                if not self._check_phone():
                    return self._json({"error": "phone_required"}, 403)

            if p == "/":
                return self._html(Path("templates/index.html").read_text(encoding="utf-8"))
            if p == "/api/me":
                u = self._auth()
                if not u: return
                user = db.get_user_by_tg(u["id"]) or db.create_user(u["id"], u.get("username"), u.get("first_name"))
                return self._json({"user": user, "settings": db.get_settings(), "levels": db.get_levels(),
                    "is_admin": is_admin_id(u["id"]),
                    "deposit_wallet": (db.get_settings().get("deposit_wallet") or DEPOSIT_WALLET),
                    "bot_username": BOT_USERNAME,
                    "user_level": db.get_user_applicable_level(user["id"]),
                    "user_min_withdrawal": db.get_user_min_withdrawal(user["id"]),
                    "matured_investments": db.get_matured_investments(user["id"]),
                    "effective_duration": db.get_effective_duration(user["id"]),
                    "min_reinvest_amount": db.get_min_reinvest_amount(),
                    "has_active_investment": db.has_active_investment(user["id"])})
            if p == "/api/support":
                return self._json({"support_username": db.get_setting("support_username", "")})
            if p == "/api/check-subscription":
                u = self._auth()
                if not u: return
                if is_admin_id(u["id"]): return self._json({"subscribed": True, "channels": [], "admin_bypass": True})
                channels = db.get_required_channels()
                if not channels: return self._json({"subscribed": True, "channels": []})
                missing = []; valid = ("creator","administrator","member","restricted")
                for ch in channels:
                    try:
                        resp = tg_api("getChatMember", chat_id=ch["identifier"], user_id=u["id"])
                        status = resp.get("result", {}).get("status", "")
                        if status == "restricted":
                            if not resp.get("result", {}).get("is_member", False): missing.append(ch)
                        elif status not in valid: missing.append(ch)
                    except: pass
                if missing: return self._json({"subscribed": False, "missing": missing, "channels": channels})
                return self._json({"subscribed": True, "channels": channels})
            if p == "/api/deposits":
                u = self._auth()
                if not u: return
                user = db.get_user_by_tg(u["id"])
                return self._json(db.get_deposits(user_id=user["id"]))
            if p == "/api/withdrawals":
                u = self._auth()
                if not u: return
                user = db.get_user_by_tg(u["id"])
                return self._json(db.get_withdrawals(user_id=user["id"]))
            if p == "/api/matured-investments":
                u = self._auth()
                if not u: return
                user = db.get_user_by_tg(u["id"])
                return self._json(db.get_matured_investments(user["id"]))
            if p == "/api/referrals":
                u = self._auth()
                if not u: return
                user = db.get_user_by_tg(u["id"])
                tree = db.get_referrals_tree(user["id"])
                return self._json({"link": f"https://t.me/{BOT_USERNAME}?start=ref_{user['telegram_id']}",
                    "count_a": len(tree["a"]), "count_b": len(tree["b"]), "count_c": len(tree["c"]),
                    "list_a": tree["a"], "list_b": tree["b"], "list_c": tree["c"],
                    "earnings_a": round(user.get("referral_earnings_a", 0) or 0, 2),
                    "earnings_b": round(user.get("referral_earnings_b", 0) or 0, 2),
                    "earnings_c": round(user.get("referral_earnings_c", 0) or 0, 2),
                    "total_earnings": round(user.get("referral_earnings", 0) or 0, 2)})
            if p == "/api/my-profits":
                u = self._auth()
                if not u: return
                user = db.get_user_by_tg(u["id"])
                return self._json({"summary": db.get_user_profit_summary(user["id"]),
                    "history": db.get_user_profits(user["id"], limit=100)})
            if p == "/api/admin/stats":
                if not self._admin(): return
                return self._json(db.get_stats())
            if p == "/api/admin/deposits":
                if not self._admin(): return
                return self._json(db.get_deposits(status="pending"))
            if p == "/api/admin/withdrawals":
                if not self._admin(): return
                return self._json(db.get_withdrawals(status="pending"))
            if p == "/api/admin/users":
                if not self._admin(): return
                return self._json(db.get_all_users())
            if p == "/api/admin/settings":
                if not self._admin(): return
                return self._json({"settings": db.get_settings(), "levels": db.get_levels()})
            if p == "/api/admin/channels":
                if not self._admin(): return
                return self._json(db.get_required_channels())
            if p == "/api/admin/chart/profits":
                if not self._admin(): return
                return self._json(db.get_daily_profit_stats(30))
            if p == "/api/admin/chart/deposits":
                if not self._admin(): return
                return self._json(db.get_daily_deposit_stats(30))
            if p == "/api/admin/today-stats":
                if not self._admin(): return
                return self._json(db.get_today_stats())
            if p == "/api/admin/investments":
                if not self._admin(): return
                qs = parse_qs(urlparse(self.path).query)
                sf = qs.get("status", [None])[0]
                return self._json({"stats": db.get_investment_stats(),
                    "investments": db.get_all_investments(sf),
                    "duration_days": db.get_investment_duration()})
            self._json({"error": "not found"}, 404)
        except Exception as e:
            try: print("GET err:", e); self._json({"error": str(e)}, 500)
            except: pass

    def do_POST(self):
        p = self._path()
        try:
            phone_whitelist = ("/api/register", "/api/set-language")
            if p.startswith("/api/") and p not in phone_whitelist:
                if not self._check_phone():
                    return self._json({"error": "phone_required"}, 403)

            if p == "/api/register":
                u = self._auth()
                if not u: return
                body = self._read_json()
                phone = (body.get("phone") or "").strip()
                if not phone or len(phone) < 6: return self._json({"error": "phone required"}, 400)
                user = db.get_user_by_tg(u["id"])
                if user: db.set_phone(user["id"], phone)
                return self._json({"ok": True})
            if p == "/api/set-language":
                u = self._auth()
                if not u: return
                body = self._read_json()
                lang = i18n.normalize_lang(body.get("lang"))
                user = db.get_user_by_tg(u["id"])
                if user: db.set_user_language(user["id"], lang)
                return self._json({"ok": True, "lang": lang})
            if p == "/api/reinvest":
                u = self._auth()
                if not u: return
                body = self._read_json()
                try: amount = float(body.get("amount", 0))
                except: return self._json({"error": "invalid_amount"}, 400)
                if amount <= 0: return self._json({"error": "invalid_amount"}, 400)
                user = db.get_user_by_tg(u["id"])
                if not user: return self._json({"error": "not_found"}, 404)
                ok, code, extra = db.reinvest_from_income(user["id"], amount)
                if not ok:
                    if code == "has_active_investment":
                        return self._json({"error": "has_active_investment"}, 400)
                    msgs = {"user_not_found": "المستخدم غير موجود",
                            "below_min": f"الحد الأدنى {extra.get('min',20):.0f} USDT",
                            "insufficient": f"الرصيد غير كافٍ ({extra.get('balance',0):.2f} USDT)",
                            "no_level": "المبلغ لا يناسب أي مستوى"}
                    return self._json({"error": msgs.get(code, code)}, 400)
                lang = user.get("language") or 'ar'
                notify_user_async(user["telegram_id"],
                    i18n.t('notif.reinvested', lang, amount=f"{amount:.2f}"))
                return self._json({"ok": True, "investment_id": extra.get("investment_id"),
                                   "amount": amount, "level_name": extra.get("level_name")})
            if p == "/api/deposits":
                u = self._auth()
                if not u: return
                body = self._read_json()
                amount = float(body.get("amount", 0)); screenshot = (body.get("screenshot") or "").strip()
                if amount <= 0 or not screenshot: return self._json({"error": "بيانات ناقصة"}, 400)
                user = db.get_user_by_tg(u["id"])
                if not user: return self._json({"error": "غير موجود"}, 404)
                if not db.get_level_for_amount(amount): return self._json({"error": "لا يناسب مستوى"}, 400)
                try:
                    _, enc = screenshot.split(",", 1) if "," in screenshot else ("", screenshot)
                    image_bytes = base64.b64decode(enc, validate=True)
                except: return self._json({"error": "صورة غير صالحة"}, 400)
                did = db.create_deposit(user["id"], amount, f"W_{user['telegram_id']}_{int(time.time()*1000)}")
                cap = i18n.t('adm.deposit_new', 'ar', name=user['first_name'] or '-',
                             username=user['username'] or '-', tg_id=user['telegram_id'],
                             amount=f"{amount:.2f}", id=did)
                def send():
                    for aid in ADMIN_IDS_INT: send_photo_safe(aid, image_bytes, "d.jpg", cap)
                threading.Thread(target=send, daemon=True).start()
                return self._json({"ok": True, "id": did})
            if p == "/api/withdrawals":
                u = self._auth()
                if not u: return
                body = self._read_json()
                amount = float(body.get("amount", 0)); wallet = (body.get("wallet") or "").strip()
                if amount <= 0 or not wallet: return self._json({"error": "بيانات ناقصة"}, 400)
                user = db.get_user_by_tg(u["id"])
                wid, err = db.create_withdrawal(user["id"], amount, wallet)
                if err: return self._json({"error": err}, 400)
                w = db.get_withdrawal_by_id(wid)
                cap = i18n.t('adm.withdraw_new', 'ar', name=user['first_name'] or '-',
                             username=user['username'] or '-', tg_id=user['telegram_id'],
                             amount=f"{amount:.2f}", fee=f"{w['fee']:.2f}", pct=w['fee_percent'],
                             net=f"{w['net_amount']:.2f}", wallet=wallet, id=wid)
                notify_admins_async(cap)
                return self._json({"ok": True, "id": wid})

            parts = p.strip("/").split("/")
            if len(parts) >= 3 and parts[0] == "api" and parts[1] == "admin":
                if not self._admin(): return
                section = parts[2]
                if section == "settings":
                    body = self._read_json()
                    for k in ["referral_percent_a","referral_percent_b","referral_percent_c",
                              "fee_before_40","fee_after_40","support_username","investment_duration_days",
                              "welcome_bonus","deposit_bonus_percent","deposit_wallet","min_reinvest_amount"]:
                        if k in body: db.set_setting(k, body[k])
                    return self._json({"ok": True})
                if section == "channels":
                    body = self._read_json()
                    identifier = (body.get("identifier") or "").strip()
                    if not identifier: return self._json({"error": "معرف مطلوب"}, 400)
                    if identifier.startswith("https://t.me/"): identifier = "@" + identifier[len("https://t.me/"):].strip("/")
                    elif identifier.startswith("t.me/"): identifier = "@" + identifier[len("t.me/"):].strip("/")
                    title = identifier; link = ""
                    try:
                        resp = tg_api("getChat", chat_id=identifier)
                        chat = resp.get("result", {})
                        title = chat.get("title", identifier)
                        link = f"https://t.me/{chat['username']}" if chat.get("username") else chat.get("invite_link","")
                    except: pass
                    cid = db.add_required_channel(identifier, title, link)
                    return self._json({"ok": True, "id": cid})
                if section == "run-profits":
                    try:
                        act, mat_clean = db.cleanup_stale_investments()
                        if act or mat_clean: print(f"🧹 Cleanup: {act} activated, {mat_clean} matured")
                    except Exception as e: print("Cleanup err:", e)
                    n, amt, matured = db.calculate_daily_profits()
                    if matured > 0: notify_matured_users()
                    return self._json({"ok": True, "processed": n, "total": amt, "matured": matured})
                if section == "broadcast":
                    body = self._read_json()
                    msg = (body.get("message") or "").strip()
                    if msg: threading.Thread(target=lambda: broadcast_message(msg), daemon=True).start()
                    return self._json({"ok": True})
                if section == "users" and len(parts) >= 5 and parts[4] == "duration":
                    uid = int(parts[3]); user = db.get_user_by_id(uid)
                    if not user: return self._json({"error": "غير موجود"}, 404)
                    body = self._read_json(); days = body.get("days")
                    lang = user.get("language") or 'ar'
                    if days in (None, "", 0, "0"):
                        db.set_user_duration(uid, None); applied = db.get_investment_duration()
                        notify_user_async(user["telegram_id"], i18n.t('notif.duration_updated', lang, days=applied))
                        return self._json({"ok": True, "duration": None, "effective": applied})
                    d = int(days); db.set_user_duration(uid, d)
                    notify_user_async(user["telegram_id"], i18n.t('notif.duration_custom', lang, days=d))
                    return self._json({"ok": True, "duration": d, "effective": d})
                if section == "manual-profit":
                    body = self._read_json()
                    uid = body.get("user_id"); amount = float(body.get("amount", 0)); note = (body.get("note") or "").strip()
                    if not uid or amount <= 0: return self._json({"error": "بيانات ناقصة"}, 400)
                    user = db.get_user_by_id(int(uid))
                    if not user: return self._json({"error": "غير موجود"}, 404)
                    db.manual_add_profit(int(uid), amount, note)
                    ua = db.get_user_by_id(int(uid)); lang = user.get("language") or 'ar'
                    nl = i18n.t('notif.note_line', lang, note=note) if note else ""
                    notify_user_async(user["telegram_id"], i18n.t('notif.manual_profit', lang,
                        amount=f"{amount:.2f}", note_line=nl, balance=f"{ua['income_balance']:.2f}"))
                    return self._json({"ok": True, "new_balance": round(ua["income_balance"], 2)})
                if section == "deduct-balance":
                    body = self._read_json()
                    uid = body.get("user_id"); amount = float(body.get("amount", 0)); note = (body.get("note") or "").strip()
                    if not uid or amount <= 0: return self._json({"error": "بيانات ناقصة"}, 400)
                    user = db.get_user_by_id(int(uid))
                    if not user: return self._json({"error": "غير موجود"}, 404)
                    ok, err = db.manual_deduct_balance(int(uid), amount, note)
                    if not ok: return self._json({"error": err or "فشل"}, 400)
                    ua = db.get_user_by_id(int(uid)); lang = user.get("language") or 'ar'
                    nl = i18n.t('notif.note_line', lang, note=note) if note else ""
                    notify_user_async(user["telegram_id"], i18n.t('notif.manual_deduct', lang,
                        amount=f"{amount:.2f}", note_line=nl, balance=f"{ua['income_balance']:.2f}"))
                    return self._json({"ok": True, "new_balance": round(ua["income_balance"], 2)})
                if section == "delete-user" and len(parts) >= 4:
                    uid = int(parts[3]); user = db.get_user_by_id(uid)
                    if not user: return self._json({"error": "غير موجود"}, 404)
                    ok, err, stats = db.delete_user(uid)
                    if not ok: return self._json({"error": err or "فشل"}, 400)
                    return self._json({"ok": True, "stats": stats})
                if section == "export-telegram":
                    u = self._auth()
                    if not u: return
                    try:
                        send_document_safe(u["id"], db.users_to_csv().encode("utf-8-sig"), "users.csv", "👥 المستخدمون")
                        time.sleep(0.7)
                        send_document_safe(u["id"], db.transactions_to_csv().encode("utf-8-sig"), "transactions.csv", "💳 المعاملات")
                        time.sleep(0.7)
                        send_document_safe(u["id"], db.profits_to_csv().encode("utf-8-sig"), "profits.csv", "📊 الأرباح")
                    except Exception as e: return self._json({"error": str(e)}, 500)
                    return self._json({"ok": True})
                if section == "export-html":
                    u = self._auth()
                    if not u: return
                    try:
                        html_bytes = generate_html_report()
                        fname = f"report_{time.strftime('%Y%m%d_%H%M')}.html"
                        send_document_safe(u["id"], html_bytes, fname, "📊 تقرير INVEST BOT")
                    except Exception as e: return self._json({"error": str(e)}, 500)
                    return self._json({"ok": True})
                if section == "send-daily-report":
                    send_daily_report(); return self._json({"ok": True})
                if section == "investments" and len(parts) >= 5:
                    inv_id, action2 = int(parts[3]), parts[4]
                    inv = db.get_investment_by_id(inv_id)
                    if not inv: return self._json({"error": "غير موجود"}, 404)
                    user = db.get_user_by_id(inv["user_id"])
                    lang = (user.get("language") if user else None) or 'ar'
                    if action2 == "stop":
                        db.deactivate_investment(inv_id, "manual")
                        if user: notify_user_async(user["telegram_id"],
                            i18n.t('notif.invest_stopped', lang, amount=f"{inv['amount']:.2f}"))
                        return self._json({"ok": True})
                    if action2 == "activate":
                        db.activate_investment(inv_id)
                        if user: notify_user_async(user["telegram_id"],
                            i18n.t('notif.invest_resumed', lang, amount=f"{inv['amount']:.2f}"))
                        return self._json({"ok": True})
                    if action2 == "force-mature":
                        ok, res = db.force_mature_investment(inv_id)
                        if ok and user:
                            notify_user_async(user["telegram_id"],
                                i18n.t('notif.matured', lang,
                                       amount=f"{inv['amount']:.2f}",
                                       date=inv['started_at'][:10]))
                        return self._json({"ok": ok, "result": res})
                if section == "deposits" and len(parts) >= 5:
                    oid, action = int(parts[3]), parts[4]
                    if action == "approve":
                        dep = db.get_deposit_by_id(oid)
                        try: body = self._read_json()
                        except: body = {}
                        amt = body.get("amount")
                        ok = db.approve_deposit(oid, float(amt) if amt else None)
                        if ok and dep:
                            user = db.get_user_by_id(dep["user_id"])
                            if user:
                                lang = user.get("language") or 'ar'
                                final_amount = float(amt) if amt else dep["amount"]
                                lvl = db.get_level_for_amount(final_amount)
                                duration_days = db.get_effective_duration(user["id"])
                                level_line = i18n.t('notif.level_line', lang, name=lvl['name'], pct=lvl['daily_percent']) if lvl else "📈 —"
                                btn_label = "💼 فتح التطبيق" if lang == 'ar' else "💼 Open App"
                                kb = {"inline_keyboard": [[{"text": btn_label, "web_app": {"url": WEBAPP_URL}}]]}
                                name_default = user['first_name'] or ('عزيزي' if lang=='ar' else 'there')
                                notify_user_async(user["telegram_id"],
                                    i18n.t('notif.deposit_approved', lang, name=name_default,
                                           amount=f"{final_amount:.2f}", level_line=level_line,
                                           duration=duration_days, invest=f"{user['investment_amount']:.2f}",
                                           income=f"{user['income_balance']:.2f}",
                                           total_dep=f"{user['total_deposit']:.2f}"), kb)
                        return self._json({"ok": ok} if ok else {"error":"فشل"}, 200 if ok else 400)
                    if action == "reject":
                        dep = db.get_deposit_by_id(oid)
                        db.reject_deposit(oid)
                        if dep:
                            user = db.get_user_by_id(dep["user_id"])
                            if user:
                                lang = user.get("language") or 'ar'
                                support = db.get_setting("support_username", "").strip()
                                sl = i18n.t('notif.support_line', lang, support=support) if support else i18n.t('notif.support_line_default', lang)
                                notify_user_async(user["telegram_id"],
                                    i18n.t('notif.deposit_rejected', lang, amount=dep['amount'], support_line=sl))
                        return self._json({"ok": True})
                if section == "withdrawals" and len(parts) >= 5:
                    oid, action = int(parts[3]), parts[4]
                    if action == "approve":
                        w = db.get_withdrawal_by_id(oid); ok = db.approve_withdrawal(oid)
                        if ok and w:
                            user = db.get_user_by_id(w["user_id"])
                            if user:
                                lang = user.get("language") or 'ar'
                                notify_user_async(user["telegram_id"],
                                    i18n.t('notif.withdraw_approved', lang, amount=f"{w['amount']:.2f}",
                                           fee=f"{w['fee']:.2f}", pct=w['fee_percent'],
                                           net=f"{w['net_amount']:.2f}", wallet=w['wallet_address']))
                        return self._json({"ok": ok} if ok else {"error":"فشل"}, 200 if ok else 400)
                    if action == "reject":
                        try: body = self._read_json()
                        except: body = {}
                        reason = (body.get("reason") or "").strip()
                        w = db.get_withdrawal_by_id(oid); db.reject_withdrawal(oid, reason)
                        if w:
                            user = db.get_user_by_id(w["user_id"])
                            if user:
                                lang = user.get("language") or 'ar'
                                rl = i18n.t('notif.reject_reason', lang, reason=reason) if reason else ""
                                notify_user_async(user["telegram_id"],
                                    i18n.t('notif.withdraw_rejected', lang, reason_line=rl, amount=f"{w['amount']:.2f}"))
                        return self._json({"ok": True})
            self._json({"error": "not found"}, 404)
        except Exception as e:
            try: print("POST err:", e); self._json({"error": str(e)}, 500)
            except: pass

    def do_PUT(self):
        p = self._path(); parts = p.strip("/").split("/")
        if len(parts) == 4 and parts[0]=="api" and parts[1]=="admin" and parts[2]=="levels":
            if not self._admin(): return
            b = self._read_json()
            mw = float(b["min_withdrawal"]) if b.get("min_withdrawal") not in (None, "") else 5.0
            db.update_level(int(parts[3]), b.get("name","مستوى"), float(b["min_amount"]),
                            float(b["max_amount"]) if b.get("max_amount") else None,
                            float(b["daily_percent"]), mw)
            return self._json({"ok": True})
        self._json({"error":"not found"}, 404)

    def do_DELETE(self):
        p = self._path(); parts = p.strip("/").split("/")
        if len(parts) == 4 and parts[0]=="api" and parts[1]=="admin" and parts[2]=="levels":
            if not self._admin(): return
            db.delete_level(int(parts[3])); return self._json({"ok": True})
        self._json({"error":"not found"}, 404)

def send_daily_report():
    s = db.get_today_stats(); stats = db.get_stats(); inv = db.get_investment_stats()
    text = i18n.t('adm.daily_report', 'ar',
                  date=datetime.now().strftime('%Y-%m-%d'),
                  profit_count=s['profit_count'], profit_total=s['profit_total'],
                  dep_count=s['deposit_count'], dep_total=s['deposit_total'],
                  wd_count=s['withdrawal_count'], wd_total=s['withdrawal_total'],
                  pend_dep=s['pending_deposits'], pend_wd=s['pending_withdrawals'],
                  inv_active=inv['active'], inv_stopped=inv['stopped'],
                  inv_matured=inv.get('matured', 0), inv_amount=inv['active_amount'],
                  users=stats['users'], balances=f"{stats['total_balance']:.2f}")
    notify_admins(text)

def scheduler_loop():
    last_daily = None
    tz = timezone(timedelta(hours=SYRIA_TZ_OFFSET_HOURS))
    while True:
        try:
            now = datetime.now(tz)
            if now.hour == 0 and now.minute < 5 and last_daily != now.date():
                try:
                    act, mat_clean = db.cleanup_stale_investments()
                    if act or mat_clean: print(f"🧹 Cleanup: {act} activated, {mat_clean} matured")
                except Exception as e: print("Cleanup err:", e)
                n, total, matured = db.calculate_daily_profits()
                print(f"💰 Profits: {n}, total={total:.2f}, matured={matured}")
                if matured > 0: notify_matured_users()
                send_daily_report()
                last_daily = now.date()
            if now.minute % 5 == 0:
                try:
                    n, total, matured = db.calculate_daily_profits()
                    if matured > 0:
                        print(f"🎉 {matured} matured found (5-min check)")
                        notify_matured_users()
                except Exception as e: print("5-min check err:", e)
            time.sleep(60)
        except Exception as e:
            print("Sched err:", e); time.sleep(60)

def main():
    db.init_db()
    print("✅ DB initialized")
    try:
        act, mat = db.cleanup_stale_investments()
        if act or mat: print(f"🧹 Cleanup: {act} activated, {mat} marked matured")
    except Exception as e: print("Cleanup err:", e)
    print(f"⏱️  Investment duration: {db.get_investment_duration()} days")
    print(f"💰 Minimum reinvest amount: {db.get_min_reinvest_amount()} USDT")
    print(f"🕐 Timezone: Damascus (UTC+{SYRIA_TZ_OFFSET_HOURS})")
    print(f"🌐 WebApp URL: {WEBAPP_URL}")
    print(f"👑 Admins: {ADMIN_IDS_INT}")
    threading.Thread(target=bot_polling, daemon=True).start()
    threading.Thread(target=scheduler_loop, daemon=True).start()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"🌐 http://{HOST}:{PORT}")
    try: server.serve_forever()
    except KeyboardInterrupt: print("👋 Bye")

if __name__ == "__main__":
    main()