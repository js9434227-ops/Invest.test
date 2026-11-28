# bot_ui.py
import time, urllib.error, html as _html
import db

DEPS = {}
def init(**d): DEPS.update(d)

def _tg(m, **k):                  return DEPS["tg_api"](m, **k)
def _is_admin(x):                 return DEPS["is_admin_id"](x)
def _send_msg(c, t, kb=None):     return DEPS["send_message_safe"](c, t, kb)
def _notify_u(tg, t, kb=None):    return DEPS["notify_user_async"](tg, t, kb)
def _notify_a(t, kb=None):        return DEPS["notify_admins_async"](t, kb)
def _webapp():                    return (DEPS.get("WEBAPP_URL") or "").strip()

def esc(s): return _html.escape(str(s if s is not None else ""), quote=False)
def money(v): return f"{float(v or 0):.2f}"

_STATES = {}
STATE_TTL = 900

def _set(tg, st, **d): _STATES[int(tg)] = {"state": st, "data": d, "ts": time.time()}
def _clear(tg): _STATES.pop(int(tg), None)
def _get(tg):
    st = _STATES.get(int(tg))
    if not st: return None
    if time.time() - st["ts"] > STATE_TTL:
        _STATES.pop(int(tg), None); return None
    return st

def _valid_webapp_url(url):
    if not url: return False
    if not url.startswith("https://"): return False
    if "localhost" in url or "127.0.0.1" in url: return False
    try:
        host = url.split("//", 1)[1].split("/", 1)[0]
        return "." in host
    except: return False

def kb_main(tg):
    rows = [
        [{"text":"💰 محفظتي","callback_data":"m:wallet"},
         {"text":"📊 استثماراتي","callback_data":"m:inv"}],
        [{"text":"💳 إيداع","callback_data":"m:dep"},
         {"text":"💸 سحب","callback_data":"m:wd"}],
        [{"text":"📈 أرباحي","callback_data":"m:pf"},
         {"text":"🎁 إحالات","callback_data":"m:ref"}],
        [{"text":"💬 الدعم","callback_data":"m:sup"},
         {"text":"🔄 تحديث","callback_data":"m:main"}],
    ]
    url = _webapp()
    if _valid_webapp_url(url):
        rows.append([{"text":"🌐 فتح التطبيق (WebApp)","web_app":{"url": url}}])
    if _is_admin(tg):
        rows.append([{"text":"👑 لوحة الإدارة","callback_data":"a:home"}])
    return {"inline_keyboard": rows}

def kb_back(t="m:main"):   return {"inline_keyboard": [[{"text":"🔙 رجوع","callback_data":t}]]}
def kb_cancel(t="m:main"): return {"inline_keyboard": [[{"text":"❌ إلغاء","callback_data":t}]]}

def kb_matured(iid):
    return {"inline_keyboard":[
        [{"text":"♻️ إعادة استثمار الكل","callback_data":f"mat:rein:{iid}"}],
        [{"text":"💵 سحب الكل → الدخل","callback_data":f"mat:wd:{iid}"}],
        [{"text":"🔀 توزيع مخصص","callback_data":f"mat:spl:{iid}"}],
        [{"text":"📮 سحب خارجي (BEP20)","callback_data":f"mat:ext:{iid}"}],
        [{"text":"🔙 رجوع","callback_data":"m:inv"}],
    ]}

def kb_split_target(iid):
    return {"inline_keyboard":[
        [{"text":"💵 إلى محفظة الدخل","callback_data":f"spl:inc:{iid}"}],
        [{"text":"📮 إلى محفظة BEP20","callback_data":f"spl:ext:{iid}"}],
        [{"text":"🔙 رجوع","callback_data":"m:inv"}],
    ]}

def kb_admin():
    return {"inline_keyboard":[
        [{"text":"📊 إحصائيات","callback_data":"a:stats"}],
        [{"text":"💳 الإيداعات المعلقة","callback_data":"a:deps"},
         {"text":"💸 السحوبات المعلقة","callback_data":"a:wds"}],
        [{"text":"➕ إضافة ربح","callback_data":"a:addp"},
         {"text":"➖ خصم رصيد","callback_data":"a:ded"}],
        [{"text":"⚡ تنفيذ الأرباح","callback_data":"a:run"}],
        [{"text":"📊 تقرير HTML","callback_data":"a:rep"},
         {"text":"📁 ملفات CSV","callback_data":"a:csv"}],
        [{"text":"📢 رسالة جماعية","callback_data":"a:bc"}],
        [{"text":"🔙 القائمة الرئيسية","callback_data":"m:main"}],
    ]}

def kb_dep_actions(did):
    return {"inline_keyboard":[
        [{"text":"✅ موافقة","callback_data":f"dep:ok:{did}"},
         {"text":"❌ رفض","callback_data":f"dep:no:{did}"}],
    ]}

def kb_wd_actions(wid):
    return {"inline_keyboard":[
        [{"text":"✅ موافقة","callback_data":f"wd:ok:{wid}"},
         {"text":"❌ رفض","callback_data":f"wd:no:{wid}"}],
    ]}

def _edit(chat_id, msg_id, text, kb=None):
    try:
        _tg("editMessageText", chat_id=chat_id, message_id=msg_id,
            text=text, parse_mode="HTML", reply_markup=kb,
            disable_web_page_preview=True)
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="ignore")
        if "message is not modified" not in err:
            print("edit err:", err)
    except Exception as e: print("edit err2:", e)

def _get_or_create(user):
    tg_id = user.get("id")
    u = db.get_user_by_tg(tg_id)
    if not u:
        db.create_user(tg_id, user.get("username"), user.get("first_name"))
        u = db.get_user_by_tg(tg_id)
    return u

def _send_photo_by_id(chat_id, file_id, caption, kb=None):
    try:
        _tg("sendPhoto", chat_id=chat_id, photo=file_id,
            caption=caption, parse_mode="HTML", reply_markup=kb)
    except Exception as e: print("sendPhoto by id err:", e)

def show_main(chat_id, tg_id, msg_id=None):
    u = db.get_user_by_tg(tg_id)
    if not u: return
    lvl = db.get_user_applicable_level(u["id"])
    lvl_line = f"📈 مستواك: <b>{esc(lvl['name'])}</b>" if lvl else "📈 لا يوجد مستوى بعد"
    name = u.get("first_name") or "صديقي"
    matured = db.get_matured_investments(u["id"])
    text = (
        f"👋 مرحباً <b>{esc(name)}</b>\n\n"
        f"💰 محفظة الدخل: <b>{money(u['income_balance'])} USDT</b>\n"
        f"🔒 محفظة الاستثمار: <b>{money(u['investment_amount'])} USDT</b>\n"
        f"{lvl_line}\n"
    )
    if matured:
        text += f"\n🎉 <b>{len(matured)}</b> استثمار منتهٍ بانتظار قرارك!"
    url = _webapp()
    if _valid_webapp_url(url):
        text += "\n\n💡 <i>يمكنك استخدام الأزرار أدناه أو فتح التطبيق الكامل عبر الزر 🌐</i>"
    text += "\n\nاختر من القائمة:"
    kb = kb_main(tg_id)
    if msg_id: _edit(chat_id, msg_id, text, kb)
    else: _send_msg(chat_id, text, kb)

def show_wallet(chat_id, msg_id, tg_id):
    u = db.get_user_by_tg(tg_id)
    minWd = db.get_user_min_withdrawal(u["id"])
    inc = float(u["income_balance"] or 0)
    status = "✅ متاح للسحب" if inc >= minWd else f"⏳ تحتاج {money(minWd - inc)} USDT للوصول للحد"
    text = (
        f"💰 <b>محفظتي</b>\n\n"
        f"💵 محفظة الدخل: <b>{money(u['income_balance'])} USDT</b>\n"
        f"{status}\n\n"
        f"🔒 محفظة الاستثمار: <b>{money(u['investment_amount'])} USDT</b>\n"
        f"🔓 الحد الأدنى للسحب: <b>{money(minWd)} USDT</b>\n\n"
        f"📥 إجمالي الإيداعات: {money(u['total_deposit'])} USDT\n"
        f"📤 إجمالي السحوبات: {money(u['total_withdrawn'])} USDT\n"
        f"🎁 أرباح الإحالات: {money(u['referral_earnings'])} USDT"
    )
    _edit(chat_id, msg_id, text, kb_back("m:main"))

def show_investments(chat_id, msg_id, tg_id):
    u = db.get_user_by_tg(tg_id)
    all_inv = db.fetch_all("SELECT * FROM investments WHERE user_id=? ORDER BY id DESC LIMIT 20", (u["id"],))
    matured = db.get_matured_investments(u["id"])
    if not all_inv:
        _edit(chat_id, msg_id, "📊 <b>لا توجد استثمارات بعد</b>\n\nابدأ بإيداع أول مبلغ.", kb_back("m:main"))
        return
    dur = db.get_effective_duration(u["id"])
    lines = ["📊 <b>استثماراتي</b>\n"]
    for inv in all_inv[:10]:
        status = inv.get("status") or "active"
        emoji = {"active":"🟢","matured":"🎉","stopped":"⏸️",
                 "withdrawn":"✅","reinvested":"♻️",
                 "external_pending":"📮","split":"🔀"}.get(status,"⚪")
        try:
            from datetime import datetime
            start = datetime.fromisoformat(inv["started_at"])
            elapsed = max(0, (datetime.now() - start).days)
            remain = max(0, dur - elapsed)
        except: elapsed, remain = 0, dur
        label = {"active":"نشط","matured":"منتهي — بانتظار قرارك",
                 "stopped":"موقوف","withdrawn":"مسحوب",
                 "reinvested":"أُعيد استثماره","external_pending":"سحب خارجي معلق",
                 "split":"تم توزيعه"}.get(status, status)
        lines.append(f"{emoji} <b>#{inv['id']}</b> — {money(inv['amount'])} USDT × {inv['daily_percent']}%\n"
                     f"   {label} • مرّ {elapsed} • بقي {remain} يوم")
    text = "\n".join(lines)
    if matured:
        text += f"\n\n👇 لديك <b>{len(matured)}</b> استثمار منتهٍ. اختر واحداً:"
        rows = []
        for inv in matured:
            rows.append([{"text":f"🎉 قرار الاستثمار #{inv['id']} — {money(inv['amount'])} USDT",
                          "callback_data":f"mat:open:{inv['id']}"}])
        rows.append([{"text":"🔙 رجوع","callback_data":"m:main"}])
        _edit(chat_id, msg_id, text, {"inline_keyboard": rows})
    else:
        _edit(chat_id, msg_id, text, kb_back("m:main"))

def show_matured(chat_id, msg_id, tg_id, inv_id):
    u = db.get_user_by_tg(tg_id)
    inv = db.get_investment_by_id(int(inv_id))
    if not inv or inv["user_id"] != u["id"]:
        _edit(chat_id, msg_id, "❌ الاستثمار غير موجود.", kb_back("m:inv")); return
    if inv.get("status") != "matured":
        _edit(chat_id, msg_id, "⚠️ هذا الاستثمار لم ينتهِ بعد.", kb_back("m:inv")); return
    minRA = db.get_min_reinvest_amount()
    mat_date = (inv.get("matured_at") or "")[:10]
    start_date = (inv.get("started_at") or "")[:10]
    can_rein = float(inv["amount"]) >= minRA
    rein_txt = "♻️ إعادة استثمار الكل" + (f" (الحد {money(minRA)})" if not can_rein else "")
    text = (
        f"🎉 <b>انتهت فترة استثمارك!</b>\n\n"
        f"💰 رأس المال: <b>{money(inv['amount'])} USDT</b>\n"
        f"📊 النسبة: {inv['daily_percent']}% يومياً\n"
        f"📅 بدأ: {start_date}\n"
        f"📅 انتهى: {mat_date}\n\n"
        f"اختر ما تريد فعله برأس المال:"
    )
    kb = {"inline_keyboard": [
        [{"text":rein_txt,"callback_data":f"mat:rein:{inv_id}"}],
        [{"text":"💵 سحب الكل → الدخل","callback_data":f"mat:wd:{inv_id}"}],
        [{"text":"🔀 توزيع مخصص","callback_data":f"mat:spl:{inv_id}"}],
        [{"text":"📮 سحب خارجي (BEP20)","callback_data":f"mat:ext:{inv_id}"}],
        [{"text":"🔙 رجوع","callback_data":"m:inv"}],
    ]}
    _edit(chat_id, msg_id, text, kb)

def show_deposit(chat_id, msg_id, tg_id):
    s = db.get_settings()
    wallet = s.get("deposit_wallet") or "-"
    min_amt = min((L["min_amount"] for L in db.get_levels()), default=10)
    bonus = s.get("deposit_bonus_percent", "5")
    text = (
        f"💳 <b>طلب إيداع</b>\n\n"
        f"📮 أرسل USDT (شبكة <b>BEP20</b> فقط):\n"
        f"<code>{esc(wallet)}</code>\n\n"
        f"💰 الحد الأدنى: <b>{money(min_amt)} USDT</b>\n"
        f"🎁 مكافأة الإيداع: <b>{bonus}%</b>\n\n"
        f"⚠️ أي شبكة غير BEP20 = فقدان المبلغ.\n\n"
        f"👇 بعد إتمام التحويل، اضغط الزر:"
    )
    kb = {"inline_keyboard":[
        [{"text":"📷 إرسال لقطة الشاشة","callback_data":"dep:photo"}],
        [{"text":"📋 نسخ العنوان","copy_text":{"text": wallet}}],
        [{"text":"🔙 رجوع","callback_data":"m:main"}],
    ]}
    _edit(chat_id, msg_id, text, kb)

def on_deposit_photo_click(chat_id, msg_id, tg_id):
    _set(tg_id, "dep_photo")
    _edit(chat_id, msg_id,
        "📷 <b>أرسل الآن لقطة شاشة لعملية الإيداع</b>\n\n"
        "تأكد أن اللقطة تُظهر: المبلغ • عنوان المحفظة • حالة العملية",
        kb_cancel("m:main"))

def on_deposit_photo_received(chat_id, user, photo):
    tg_id = user.get("id")
    st = _get(tg_id)
    if not st or st["state"] != "dep_photo": return False
    _set(tg_id, "dep_amount", file_id=photo[-1]["file_id"])
    _send_msg(chat_id,
        "✅ تم استلام اللقطة.\n\n💰 الآن أرسل <b>المبلغ</b> بالـ USDT (مثال: <code>25.5</code>)",
        kb_cancel("m:main"))
    return True

def handle_deposit_amount(chat_id, user, text):
    tg_id = user.get("id")
    st = _get(tg_id)
    if not st or st["state"] != "dep_amount": return False
    try: amt = float(text.strip().replace(",", "."))
    except:
        _send_msg(chat_id, "❌ رقم غير صالح. أرسل المبلغ:"); return True
    if amt <= 0: _send_msg(chat_id, "❌ المبلغ يجب أن يكون > صفر."); return True
    if not db.get_level_for_amount(amt):
        _send_msg(chat_id, "❌ المبلغ لا يناسب أي مستوى."); return True
    u = db.get_user_by_tg(tg_id)
    file_id = st["data"].get("file_id")
    did = db.create_deposit(u["id"], amt, f"BOT_{tg_id}_{int(time.time())}")
    _clear(tg_id)
    _send_msg(chat_id,
        f"✅ <b>تم إرسال طلب الإيداع</b>\n\n"
        f"💰 {money(amt)} USDT\n🆔 #{did}\n⏳ بانتظار الموافقة",
        kb_back("m:main"))
    cap = (f"💳 <b>طلب إيداع جديد</b>\n👤 {esc(u['first_name'])}\n"
           f"🆔 <code>{tg_id}</code>\n💰 <b>{money(amt)} USDT</b>\n#{did}")
    for aid in DEPS["ADMIN_IDS_INT"]:
        _send_photo_by_id(aid, file_id, cap, kb_dep_actions(did))
    return True

def show_withdraw(chat_id, msg_id, tg_id):
    u = db.get_user_by_tg(tg_id)
    minWd = db.get_user_min_withdrawal(u["id"])
    fee = db.get_setting("fee_before_40", "20")
    _set(tg_id, "wd_amount")
    _edit(chat_id, msg_id,
        f"💸 <b>طلب سحب</b>\n\n"
        f"💰 رصيد محفظة الدخل: <b>{money(u['income_balance'])} USDT</b>\n"
        f"🔓 الحد الأدنى: <b>{money(minWd)} USDT</b>\n"
        f"💵 العمولة الحالية: <b>{fee}%</b>\n\n"
        f"👇 أرسل <b>المبلغ</b>:",
        kb_cancel("m:main"))

def handle_withdraw_amount(chat_id, user, text):
    tg_id = user.get("id")
    st = _get(tg_id)
    if not st or st["state"] != "wd_amount": return False
    try: amt = float(text.strip().replace(",", "."))
    except:
        _send_msg(chat_id, "❌ رقم غير صالح."); return True
    u = db.get_user_by_tg(tg_id)
    minWd = db.get_user_min_withdrawal(u["id"])
    if amt < minWd:
        _send_msg(chat_id, f"❌ الحد الأدنى {money(minWd)} USDT."); return True
    if amt > float(u["income_balance"] or 0):
        _send_msg(chat_id, f"❌ الرصيد غير كافٍ."); return True
    _set(tg_id, "wd_wallet", amount=amt)
    _send_msg(chat_id,
        f"💸 المبلغ: <b>{money(amt)} USDT</b>\n\n"
        f"📮 أرسل <b>عنوان محفظة BEP20</b> (يبدأ بـ 0x):",
        kb_cancel("m:main"))
    return True

def handle_withdraw_wallet(chat_id, user, text):
    tg_id = user.get("id")
    st = _get(tg_id)
    if not st or st["state"] != "wd_wallet": return False
    w = text.strip()
    if not (w.startswith("0x") and len(w) >= 20):
        _send_msg(chat_id, "❌ عنوان BEP20 غير صالح."); return True
    amt = float(st["data"]["amount"])
    u = db.get_user_by_tg(tg_id)
    wid, err = db.create_withdrawal(u["id"], amt, w)
    _clear(tg_id)
    if err:
        _send_msg(chat_id, f"❌ {err}", kb_back("m:main"))
        return True
    w_rec = db.get_withdrawal_by_id(wid)
    _send_msg(chat_id,
        f"✅ <b>تم إرسال طلب السحب</b>\n\n"
        f"💰 {money(amt)} USDT\n💵 العمولة: {money(w_rec['fee'])} ({w_rec['fee_percent']}%)\n"
        f"✅ الصافي: <b>{money(w_rec['net_amount'])} USDT</b>\n"
        f"📮 <code>{esc(w)}</code>\n#{wid}\n⏳ بانتظار الموافقة",
        kb_back("m:main"))
    _notify_a(f"💸 طلب سحب #{wid}\n👤 {esc(u['first_name'])}\n💰 {money(amt)} USDT\n📮 <code>{esc(w)}</code>",
              kb_wd_actions(wid))
    return True

def show_profits(chat_id, msg_id, tg_id):
    u = db.get_user_by_tg(tg_id)
    s = db.get_user_profit_summary(u["id"])
    hist = db.get_user_profits(u["id"], limit=10)
    text = (
        f"📈 <b>أرباحي</b>\n\n"
        f"💰 أرباح اليوم: <b>{money(s['today_earned'])} USDT</b>\n"
        f"📊 إجمالي الأرباح: <b>{money(s['total_earned'])} USDT</b>\n"
        f"📅 أيام الاستثمار: <b>{s['investment_days']}</b>\n"
        f"⏳ متبقي: <b>{s['recovery_days_remaining']}</b> يوم\n"
    )
    if hist:
        text += "\n📜 <b>آخر العمليات:</b>\n"
        for x in hist[:8]:
            sign = "+" if float(x["amount"]) >= 0 else ""
            lbl = "🎁" if x["investment_id"] is None else "📈"
            text += f"{lbl} {sign}{money(x['amount'])} — {(x.get('profit_date') or '')}\n"
    _edit(chat_id, msg_id, text, kb_back("m:main"))

def show_referral(chat_id, msg_id, tg_id):
    u = db.get_user_by_tg(tg_id)
    bot_username = DEPS.get("BOT_USERNAME", "")
    link = f"https://t.me/{bot_username}?start=ref_{tg_id}" if bot_username else "-"
    t = db.get_referrals_tree(u["id"])
    text = (
        f"🎁 <b>أرباح الإحالات</b>\n\n"
        f"💰 الإجمالي: <b>{money(u['referral_earnings'])} USDT</b>\n\n"
        f"🥇 المستوى A ({len(t['a'])}): {money(u.get('referral_earnings_a',0))} USDT\n"
        f"🥈 المستوى B ({len(t['b'])}): {money(u.get('referral_earnings_b',0))} USDT\n"
        f"🥉 المستوى C ({len(t['c'])}): {money(u.get('referral_earnings_c',0))} USDT\n\n"
        f"🔗 <b>رابطك:</b>\n<code>{esc(link)}</code>"
    )
    kb = {"inline_keyboard":[
        [{"text":"📋 نسخ الرابط","copy_text":{"text": link}}],
        [{"text":"🔙 رجوع","callback_data":"m:main"}],
    ]}
    _edit(chat_id, msg_id, text, kb)

def show_support(chat_id, msg_id):
    su = db.get_setting("support_username", "").strip()
    if not su:
        _edit(chat_id, msg_id, "❌ الدعم غير متوفر.", kb_back("m:main")); return
    kb = {"inline_keyboard":[
        [{"text":"💬 فتح محادثة","url":f"https://t.me/{su}"}],
        [{"text":"🔙 رجوع","callback_data":"m:main"}],
    ]}
    _edit(chat_id, msg_id, f"💬 <b>الدعم</b>\n\nللتواصل: @{esc(su)}", kb)

def do_reinvest(chat_id, msg_id, tg_id, inv_id):
    inv = db.get_investment_by_id(int(inv_id))
    u = db.get_user_by_tg(tg_id)
    if not inv or inv["user_id"] != u["id"]: return
    minRA = db.get_min_reinvest_amount()
    if float(inv["amount"]) < minRA:
        _edit(chat_id, msg_id,
            f"❌ الحد الأدنى لإعادة الاستثمار {money(minRA)} USDT.\n"
            f"رأس مالك: {money(inv['amount'])} USDT\nاختر خياراً آخر:",
            kb_matured(inv_id)); return
    ok, res, extra = db.decide_matured_investment(int(inv_id), "reinvest")
    if ok:
        _edit(chat_id, msg_id,
            f"♻️ <b>تمت إعادة الاستثمار</b>\n\n💰 {money(inv['amount'])} USDT\n📅 بدأت دورة جديدة.",
            kb_back("m:inv"))
    else:
        _edit(chat_id, msg_id, f"❌ فشل: {res}", kb_matured(inv_id))

def do_withdraw_full(chat_id, msg_id, tg_id, inv_id):
    inv = db.get_investment_by_id(int(inv_id))
    u = db.get_user_by_tg(tg_id)
    if not inv or inv["user_id"] != u["id"]: return
    ok, res, extra = db.decide_matured_investment(int(inv_id), "withdraw")
    if ok:
        _edit(chat_id, msg_id,
            f"💵 <b>تم سحب رأس المال إلى محفظة الدخل</b>\n💰 {money(inv['amount'])} USDT",
            kb_back("m:main"))
    else:
        _edit(chat_id, msg_id, f"❌ فشل: {res}", kb_matured(inv_id))

def start_split(chat_id, msg_id, tg_id, inv_id):
    inv = db.get_investment_by_id(int(inv_id))
    u = db.get_user_by_tg(tg_id)
    if not inv or inv["user_id"] != u["id"]: return
    minRA = db.get_min_reinvest_amount()
    total = float(inv["amount"])
    _set(tg_id, "split_amount", inv_id=int(inv_id), total=total, minRA=minRA)
    _edit(chat_id, msg_id,
        f"🔀 <b>توزيع مخصص</b>\n\n"
        f"💼 رأس المال: <b>{money(total)} USDT</b>\n"
        f"📌 الحد الأدنى لإعادة الاستثمار: <b>{money(minRA)} USDT</b>\n\n"
        f"👇 أرسل المبلغ الذي تريد <b>إعادة استثماره</b>.\n"
        f"<i>اتركه 0 لسحب الكل.</i>",
        kb_cancel("m:inv"))

def handle_split_amount(chat_id, user, text):
    tg_id = user.get("id")
    st = _get(tg_id)
    if not st or st["state"] != "split_amount": return False
    try: ra = float(text.strip().replace(",", "."))
    except:
        _send_msg(chat_id, "❌ رقم غير صالح."); return True
    total = float(st["data"]["total"])
    minRA = float(st["data"]["minRA"])
    inv_id = st["data"]["inv_id"]
    if ra < 0 or ra > total:
        _send_msg(chat_id, f"❌ المبلغ بين 0 و {money(total)}."); return True
    if 0 < ra < minRA:
        _send_msg(chat_id, f"❌ الحد الأدنى {money(minRA)} (أو 0 للسحب الكامل)."); return True
    wa = total - ra
    _set(tg_id, "split_target", inv_id=inv_id, reinvest=ra, withdraw=wa)
    if wa <= 0:
        ok, res, extra = db.decide_matured_split(inv_id, ra, "income", None)
        _clear(tg_id)
        if ok:
            _send_msg(chat_id, f"♻️ <b>تمت إعادة استثمار الكل</b>\n💰 {money(ra)} USDT", kb_back("m:inv"))
        else:
            _send_msg(chat_id, f"❌ فشل: {res}", kb_back("m:inv"))
        return True
    _send_msg(chat_id,
        f"🔀 <b>تفاصيل التوزيع</b>\n\n"
        f"♻️ إعادة استثمار: <b>{money(ra)} USDT</b>\n"
        f"💵 سيُسحب: <b>{money(wa)} USDT</b>\n\n"
        f"👇 اختر وجهة السحب:",
        kb_split_target(inv_id))
    return True

def do_split_income(chat_id, msg_id, tg_id, inv_id):
    st = _get(tg_id)
    if not st or st["state"] != "split_target":
        _edit(chat_id, msg_id, "⏳ انتهت الجلسة.", kb_back("m:inv")); return
    ra = float(st["data"]["reinvest"])
    ok, res, extra = db.decide_matured_split(int(inv_id), ra, "income", None)
    _clear(tg_id)
    if ok:
        _edit(chat_id, msg_id,
            f"✅ <b>تم التوزيع</b>\n\n"
            f"♻️ إعادة استثمار: <b>{money(extra['reinvested'])} USDT</b>\n"
            f"💵 إلى محفظة الدخل: <b>{money(extra['withdrawn'])} USDT</b>",
            kb_back("m:main"))
    else:
        _edit(chat_id, msg_id, f"❌ فشل: {res}", kb_back("m:inv"))

def do_split_external_prompt(chat_id, msg_id, tg_id, inv_id):
    st = _get(tg_id)
    if not st or st["state"] != "split_target": return
    _set(tg_id, "split_wallet",
         inv_id=st["data"]["inv_id"], reinvest=st["data"]["reinvest"], withdraw=st["data"]["withdraw"])
    _edit(chat_id, msg_id,
        f"📮 أرسل الآن <b>عنوان BEP20</b> لسحب <b>{money(st['data']['withdraw'])} USDT</b>:\n\n"
        f"<i>يبدأ بـ 0x</i>",
        kb_cancel("m:inv"))

def handle_split_wallet(chat_id, user, text):
    tg_id = user.get("id")
    st = _get(tg_id)
    if not st or st["state"] != "split_wallet": return False
    w = text.strip()
    if not (w.startswith("0x") and len(w) >= 20):
        _send_msg(chat_id, "❌ عنوان غير صالح."); return True
    inv_id = st["data"]["inv_id"]
    ra = float(st["data"]["reinvest"])
    u = db.get_user_by_tg(tg_id)
    ok, res, extra = db.decide_matured_split(inv_id, ra, "external", w)
    _clear(tg_id)
    if ok:
        _send_msg(chat_id,
            f"✅ <b>تم التوزيع</b>\n\n"
            f"♻️ إعادة استثمار: <b>{money(extra['reinvested'])} USDT</b>\n"
            f"📮 سحب خارجي: <b>{money(extra['withdrawn'])} USDT</b>\n"
            f"🆔 #{extra.get('withdrawal_id')}\n⏳ بانتظار الموافقة",
            kb_back("m:main"))
        _notify_a(f"🔀 سحب رأس مال (مقسّم) — بدون عمولة\n"
                  f"👤 {esc(u['first_name'])}\n🆔 <code>{tg_id}</code>\n"
                  f"♻️ {money(extra['reinvested'])} USDT\n"
                  f"💵 <b>{money(extra['withdrawn'])} USDT</b>\n"
                  f"📮 <code>{esc(w)}</code>\n#{extra.get('withdrawal_id')}",
                  kb_wd_actions(extra.get('withdrawal_id')))
    else:
        _send_msg(chat_id, f"❌ فشل: {res}", kb_back("m:inv"))
    return True

def start_external_full(chat_id, msg_id, tg_id, inv_id):
    inv = db.get_investment_by_id(int(inv_id))
    u = db.get_user_by_tg(tg_id)
    if not inv or inv["user_id"] != u["id"]: return
    _set(tg_id, "mat_ext_wallet", inv_id=int(inv_id), amount=float(inv["amount"]))
    _edit(chat_id, msg_id,
        f"📮 <b>سحب كامل رأس المال خارجياً</b>\n\n"
        f"💰 {money(inv['amount'])} USDT\n💵 بدون عمولة\n\n"
        f"👇 أرسل <b>عنوان محفظة BEP20</b>:",
        kb_cancel("m:inv"))

def handle_external_full_wallet(chat_id, user, text):
    tg_id = user.get("id")
    st = _get(tg_id)
    if not st or st["state"] != "mat_ext_wallet": return False
    w = text.strip()
    if not (w.startswith("0x") and len(w) >= 20):
        _send_msg(chat_id, "❌ عنوان غير صالح."); return True
    inv_id = st["data"]["inv_id"]
    u = db.get_user_by_tg(tg_id)
    ok, res, extra = db.decide_matured_investment(inv_id, "external", w)
    _clear(tg_id)
    if ok:
        _send_msg(chat_id,
            f"✅ <b>تم إرسال طلب السحب الخارجي</b>\n\n"
            f"💰 {money(extra['amount'])} USDT\n📮 <code>{esc(w)}</code>\n"
            f"🆔 #{extra['withdrawal_id']}\n⏳ بانتظار الموافقة",
            kb_back("m:main"))
        _notify_a(f"💰 طلب سحب رأس مال خارجي\n👤 {esc(u['first_name'])}\n"
                  f"🆔 <code>{tg_id}</code>\n💵 <b>{money(extra['amount'])} USDT</b>\n"
                  f"📮 <code>{esc(w)}</code>\n#{extra['withdrawal_id']}",
                  kb_wd_actions(extra['withdrawal_id']))
    else:
        _send_msg(chat_id, f"❌ فشل: {res}", kb_back("m:inv"))
    return True

def show_admin(chat_id, msg_id, tg_id):
    if not _is_admin(tg_id):
        _edit(chat_id, msg_id, "❌ غير مصرح.", kb_back("m:main")); return
    s = db.get_stats()
    inv = db.get_investment_stats()
    t = db.get_today_stats()
    text = (
        f"👑 <b>لوحة الإدارة</b>\n\n"
        f"👥 المستخدمون: <b>{s['users']}</b>\n"
        f"⚡ استثمارات نشطة: <b>{inv['active']}</b>\n"
        f"🎉 منتهية: <b>{inv.get('matured',0)}</b>\n"
        f"⏳ إيداعات معلقة: <b>{s['deposits_pending']}</b>\n"
        f"⏳ سحوبات معلقة: <b>{s['withdrawals_pending']}</b>\n\n"
        f"📅 اليوم:\n"
        f"  • أرباح: {money(t['profit_total'])} USDT\n"
        f"  • إيداعات: {money(t['deposit_total'])} USDT\n"
        f"  • سحوبات: {money(t['withdrawal_total'])} USDT"
    )
    _edit(chat_id, msg_id, text, kb_admin())

def show_admin_deps(chat_id, msg_id, tg_id):
    if not _is_admin(tg_id): return
    deps = db.get_deposits(status="pending")
    if not deps:
        _edit(chat_id, msg_id, "📭 لا توجد إيداعات معلقة.", kb_back("a:home")); return
    _edit(chat_id, msg_id, f"💳 <b>الإيداعات المعلقة ({len(deps)})</b>", kb_back("a:home"))
    for d in deps[:15]:
        cap = (f"💳 <b>إيداع #{d['id']}</b>\n"
               f"👤 {esc(d['first_name'])} (@{esc(d['username'] or '-')})\n"
               f"🆔 <code>{d['telegram_id']}</code>\n"
               f"💰 <b>{money(d['amount'])} USDT</b>\n📅 {d['created_at']}")
        _send_msg(chat_id, cap, kb_dep_actions(d["id"]))

def show_admin_wds(chat_id, msg_id, tg_id):
    if not _is_admin(tg_id): return
    wds = db.get_withdrawals(status="pending")
    if not wds:
        _edit(chat_id, msg_id, "📭 لا توجد سحوبات معلقة.", kb_back("a:home")); return
    _edit(chat_id, msg_id, f"💸 <b>السحوبات المعلقة ({len(wds)})</b>", kb_back("a:home"))
    for w in wds[:15]:
        is_cap = bool(w.get("is_capital"))
        cap = (f"{'💰 سحب رأس مال' if is_cap else '💸 سحب'} #{w['id']}\n"
               f"👤 {esc(w['first_name'])}\n🆔 <code>{w['telegram_id']}</code>\n"
               f"💰 {money(w['amount'])} USDT\n")
        cap += "💵 بدون عمولة\n" if is_cap else f"💵 العمولة: {money(w['fee'])} — الصافي: {money(w['net_amount'])}\n"
        cap += f"📮 <code>{esc(w['wallet_address'])}</code>"
        _send_msg(chat_id, cap, kb_wd_actions(w["id"]))

def admin_run_profits(chat_id, msg_id, tg_id):
    if not _is_admin(tg_id): return
    try:
        n, total, matured = db.calculate_daily_profits()
        msg = f"✅ تم تنفيذ: {n} استثمار ({money(total)} USDT)"
        if matured: msg += f"\n🎉 {matured} منتهي"
        _edit(chat_id, msg_id, msg, kb_back("a:home"))
    except Exception as e:
        _edit(chat_id, msg_id, f"❌ {esc(e)}", kb_back("a:home"))

def admin_add_profit_prompt(chat_id, msg_id, tg_id):
    if not _is_admin(tg_id): return
    _set(tg_id, "adm_add_profit_user")
    _edit(chat_id, msg_id, "➕ <b>إضافة ربح يدوي</b>\n\nأرسل <b>Telegram ID</b>:", kb_cancel("a:home"))

def handle_adm_add_profit_user(chat_id, user, text):
    tg_id = user.get("id")
    st = _get(tg_id)
    if not st or st["state"] != "adm_add_profit_user": return False
    try: target_tg = int(text.strip())
    except: _send_msg(chat_id, "❌ ID غير صالح."); return True
    target = db.get_user_by_tg(target_tg)
    if not target: _send_msg(chat_id, "❌ غير موجود."); return True
    _set(tg_id, "adm_add_profit_amount", target_id=target["id"], target_tg=target_tg)
    _send_msg(chat_id,
        f"👤 {esc(target['first_name'])}\n💰 رصيده: {money(target['income_balance'])} USDT\n\n"
        f"أرسل <b>المبلغ</b>:",
        kb_cancel("a:home"))
    return True

def handle_adm_add_profit_amount(chat_id, user, text):
    tg_id = user.get("id")
    st = _get(tg_id)
    if not st or st["state"] != "adm_add_profit_amount": return False
    try: amt = float(text.strip().replace(",", "."))
    except: _send_msg(chat_id, "❌ رقم غير صالح."); return True
    if amt <= 0: _send_msg(chat_id, "❌ يجب > 0."); return True
    target_id = st["data"]["target_id"]
    target_tg = st["data"]["target_tg"]
    db.manual_add_profit(target_id, amt)
    _clear(tg_id)
    u_after = db.get_user_by_id(target_id)
    _send_msg(chat_id,
        f"✅ تمت الإضافة\n👤 {target_tg}\n💰 +{money(amt)} → الرصيد: {money(u_after['income_balance'])}",
        kb_back("a:home"))
    _notify_u(target_tg, f"🎁 تمت إضافة {money(amt)} USDT لمحفظتك")
    return True

def admin_deduct_prompt(chat_id, msg_id, tg_id):
    if not _is_admin(tg_id): return
    _set(tg_id, "adm_ded_user")
    _edit(chat_id, msg_id, "➖ <b>خصم</b>\n\nأرسل <b>Telegram ID</b>:", kb_cancel("a:home"))

def handle_adm_ded_user(chat_id, user, text):
    tg_id = user.get("id")
    st = _get(tg_id)
    if not st or st["state"] != "adm_ded_user": return False
    try: target_tg = int(text.strip())
    except: _send_msg(chat_id, "❌ ID غير صالح."); return True
    target = db.get_user_by_tg(target_tg)
    if not target: _send_msg(chat_id, "❌ غير موجود."); return True
    _set(tg_id, "adm_ded_amount", target_id=target["id"], target_tg=target_tg)
    _send_msg(chat_id,
        f"👤 {esc(target['first_name'])}\n💰 {money(target['income_balance'])} USDT\n\n"
        f"أرسل <b>المبلغ</b>:",
        kb_cancel("a:home"))
    return True

def handle_adm_ded_amount(chat_id, user, text):
    tg_id = user.get("id")
    st = _get(tg_id)
    if not st or st["state"] != "adm_ded_amount": return False
    try: amt = float(text.strip().replace(",", "."))
    except: _send_msg(chat_id, "❌ رقم غير صالح."); return True
    target_id = st["data"]["target_id"]
    target_tg = st["data"]["target_tg"]
    ok, err = db.manual_deduct_balance(target_id, amt)
    _clear(tg_id)
    if not ok:
        _send_msg(chat_id, f"❌ {err}", kb_back("a:home")); return True
    u_after = db.get_user_by_id(target_id)
    _send_msg(chat_id,
        f"✅ تم الخصم\n👤 {target_tg}\n➖ {money(amt)} → الرصيد: {money(u_after['income_balance'])}",
        kb_back("a:home"))
    _notify_u(target_tg, f"⚠️ تم خصم {money(amt)} USDT")
    return True

def admin_broadcast_prompt(chat_id, msg_id, tg_id):
    if not _is_admin(tg_id): return
    _set(tg_id, "adm_bc")
    _edit(chat_id, msg_id, "📢 <b>رسالة جماعية</b>\n\nأرسل الرسالة:", kb_cancel("a:home"))

def handle_adm_bc(chat_id, user, text):
    tg_id = user.get("id")
    st = _get(tg_id)
    if not st or st["state"] != "adm_bc": return False
    _clear(tg_id)
    import threading
    def worker():
        ids = db.get_all_telegram_ids()
        ok = 0
        for i in ids:
            try:
                _tg("sendMessage", chat_id=i, text=text, parse_mode="HTML")
                ok += 1; time.sleep(0.05)
            except: pass
        _notify_u(tg_id, f"📢 تم الإرسال إلى {ok}/{len(ids)}")
    threading.Thread(target=worker, daemon=True).start()
    _send_msg(chat_id, "⏳ جارٍ الإرسال...", kb_back("a:home"))
    return True

def handle_callback(cq):
    data = cq.get("data", "")
    user = cq.get("from", {})
    msg = cq.get("message", {})
    if not msg: return
    chat_id = msg["chat"]["id"]
    msg_id = msg["message_id"]
    tg_id = user.get("id")
    try: _tg("answerCallbackQuery", callback_query_id=cq.get("id", ""))
    except: pass
    _get_or_create(user)

    if data == "m:main":   return show_main(chat_id, tg_id, msg_id)
    if data == "m:wallet": return show_wallet(chat_id, msg_id, tg_id)
    if data == "m:inv":    return show_investments(chat_id, msg_id, tg_id)
    if data == "m:dep":    return show_deposit(chat_id, msg_id, tg_id)
    if data == "m:wd":     return show_withdraw(chat_id, msg_id, tg_id)
    if data == "m:pf":     return show_profits(chat_id, msg_id, tg_id)
    if data == "m:ref":    return show_referral(chat_id, msg_id, tg_id)
    if data == "m:sup":    return show_support(chat_id, msg_id)
    if data == "dep:photo": return on_deposit_photo_click(chat_id, msg_id, tg_id)

    if data.startswith("mat:open:"): return show_matured(chat_id, msg_id, tg_id, data.split(":")[2])
    if data.startswith("mat:rein:"): return do_reinvest(chat_id, msg_id, tg_id, data.split(":")[2])
    if data.startswith("mat:wd:"):   return do_withdraw_full(chat_id, msg_id, tg_id, data.split(":")[2])
    if data.startswith("mat:spl:"):  return start_split(chat_id, msg_id, tg_id, data.split(":")[2])
    if data.startswith("mat:ext:"):  return start_external_full(chat_id, msg_id, tg_id, data.split(":")[2])
    if data.startswith("spl:inc:"):  return do_split_income(chat_id, msg_id, tg_id, data.split(":")[2])
    if data.startswith("spl:ext:"):  return do_split_external_prompt(chat_id, msg_id, tg_id, data.split(":")[2])

    if not _is_admin(tg_id): return
    if data == "a:home": return show_admin(chat_id, msg_id, tg_id)
    if data == "a:deps": return show_admin_deps(chat_id, msg_id, tg_id)
    if data == "a:wds":  return show_admin_wds(chat_id, msg_id, tg_id)
    if data == "a:run":  return admin_run_profits(chat_id, msg_id, tg_id)
    if data == "a:addp": return admin_add_profit_prompt(chat_id, msg_id, tg_id)
    if data == "a:ded":  return admin_deduct_prompt(chat_id, msg_id, tg_id)
    if data == "a:bc":   return admin_broadcast_prompt(chat_id, msg_id, tg_id)
    if data == "a:stats": return show_admin(chat_id, msg_id, tg_id)

    if data == "a:rep":
        try: DEPS["send_html_report"](tg_id)
        except Exception as e: print("send_html err:", e)
        _edit(chat_id, msg_id, "✅ تم إرسال التقرير.", kb_back("a:home")); return

    if data == "a:csv":
        try: DEPS["send_csv_files"](tg_id)
        except Exception as e: print("send_csv err:", e)
        _edit(chat_id, msg_id, "✅ تم إرسال الملفات.", kb_back("a:home")); return

    if data.startswith("dep:"):
        parts = data.split(":"); act, did = parts[1], int(parts[2])
        dep = db.get_deposit_by_id(did)
        if not dep or dep["status"] != "pending":
            try: _tg("editMessageReplyMarkup", chat_id=chat_id, message_id=msg_id, reply_markup=None)
            except: pass
            return
        u = db.get_user_by_id(dep["user_id"])
        if act == "ok":
            db.approve_deposit(did)
            _send_msg(chat_id, f"✅ تمت الموافقة على #{did}")
            if u: _notify_u(u["telegram_id"], f"✅ تمت الموافقة على إيداعك #{did}")
        elif act == "no":
            db.reject_deposit(did)
            _send_msg(chat_id, f"❌ تم رفض #{did}")
            if u: _notify_u(u["telegram_id"], f"❌ تم رفض إيداعك #{did}")
        try: _tg("editMessageReplyMarkup", chat_id=chat_id, message_id=msg_id, reply_markup=None)
        except: pass
        return

    if data.startswith("wd:"):
        parts = data.split(":"); act, wid = parts[1], int(parts[2])
        w = db.get_withdrawal_by_id(wid)
        if not w or w["status"] != "pending":
            try: _tg("editMessageReplyMarkup", chat_id=chat_id, message_id=msg_id, reply_markup=None)
            except: pass
            return
        u = db.get_user_by_id(w["user_id"])
        if act == "ok":
            db.approve_withdrawal(wid)
            _send_msg(chat_id, f"✅ تمت الموافقة على #{wid}")
            if u: _notify_u(u["telegram_id"], f"✅ تمت الموافقة على سحبك #{wid}")
        elif act == "no":
            db.reject_withdrawal(wid, "رفض إداري")
            _send_msg(chat_id, f"❌ تم رفض #{wid}")
            if u: _notify_u(u["telegram_id"], f"❌ تم رفض سحبك #{wid} وأُعيد لمحفظتك.")
        try: _tg("editMessageReplyMarkup", chat_id=chat_id, message_id=msg_id, reply_markup=None)
        except: pass
        return

def handle_text(chat_id, user, text):
    tg_id = user.get("id")
    _get_or_create(user)
    t = (text or "").strip()

    if t.startswith("/start") or t.startswith("/menu") or t.startswith("/app") or t.startswith("/bot"):
        _clear(tg_id); show_main(chat_id, tg_id); return
    if t.startswith("/cancel"):
        _clear(tg_id); show_main(chat_id, tg_id); return
    if t.startswith("/id"):
        _send_msg(chat_id, f"🆔 <code>{tg_id}</code>\n👑 {_is_admin(tg_id)}", kb_back("m:main"))
        return
    if t.startswith("/webapp") or t.startswith("/app_link"):
        url = _webapp()
        if _valid_webapp_url(url):
            _send_msg(chat_id, f"🌐 <b>رابط التطبيق:</b>\n{esc(url)}")
        else:
            _send_msg(chat_id, "❌ التطبيق غير متاح حالياً.")
        return

    st = _get(tg_id)
    if st:
        s = st["state"]
        if s == "dep_amount":            return handle_deposit_amount(chat_id, user, t)
        if s == "wd_amount":             return handle_withdraw_amount(chat_id, user, t)
        if s == "wd_wallet":             return handle_withdraw_wallet(chat_id, user, t)
        if s == "split_amount":          return handle_split_amount(chat_id, user, t)
        if s == "split_wallet":          return handle_split_wallet(chat_id, user, t)
        if s == "mat_ext_wallet":        return handle_external_full_wallet(chat_id, user, t)
        if s == "adm_add_profit_user":   return handle_adm_add_profit_user(chat_id, user, t)
        if s == "adm_add_profit_amount": return handle_adm_add_profit_amount(chat_id, user, t)
        if s == "adm_ded_user":          return handle_adm_ded_user(chat_id, user, t)
        if s == "adm_ded_amount":        return handle_adm_ded_amount(chat_id, user, t)
        if s == "adm_bc":                return handle_adm_bc(chat_id, user, t)

    show_main(chat_id, tg_id)

def handle_photo(chat_id, user, photo):
    tg_id = user.get("id")
    st = _get(tg_id)
    if st and st["state"] == "dep_photo":
        return on_deposit_photo_received(chat_id, user, photo)
    _send_msg(chat_id, "ℹ️ استخدم القائمة.")

def handle_update(upd):
    try:
        if "callback_query" in upd:
            return handle_callback(upd["callback_query"])
        msg = upd.get("message")
        if not msg: return
        chat_id = msg["chat"]["id"]
        user = msg.get("from", {})
        if "photo" in msg:
            return handle_photo(chat_id, user, msg["photo"])
        if "text" in msg:
            return handle_text(chat_id, user, msg["text"])
    except Exception as e:
        print("bot_ui err:", e)
