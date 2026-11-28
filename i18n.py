# i18n.py
LANGS = ('ar', 'en')
DEFAULT_LANG = 'ar'

T = {
    'ar': {
        # ===================== إشعارات المستخدم =====================
        'notif.deposit_approved':
            "💯 <b>إشعار تأكيد إيداع</b> 💯\n\n"
            "مرحباً <b>{name}</b> 👋\n\n"
            "تم تسجيل إيداعك بقيمة ✨ <b>{amount} USDT</b> ✨ بنجاح.\n\n"
            "📊 <b>تفاصيل استثمارك:</b>\n"
            "━━━━━━━━━━━━━━━━━\n"
            "{level_line}\n"
            "⏱️ مدة الاستثمار: <b>{duration} يوم</b>\n"
            "📊 مبلغ الاستثمار: <b>{invest} USDT</b>\n"
            "💰 محفظة الدخل: <b>{income} USDT</b>\n"
            "💵 إجمالي إيداعاتك: <b>{total_dep} USDT</b>\n"
            "━━━━━━━━━━━━━━━━━",
        'notif.level_line': "📈 المستوى: <b>{name}</b> ({pct}% يومياً)",
        'notif.deposit_rejected':
            "😔 <b>نأسف، لم نتمكن من تأكيد إيداعك</b>\n\n"
            "💰 المبلغ: {amount} USDT\n"
            "📷 تم إرسال لقطة الشاشة للإدارة للمراجعة.{support_line}",
        'notif.support_line': "\n\n💬 للتواصل: @{support}",
        'notif.support_line_default': "\n\n💬 للتواصل مع فريق الدعم من خلال البوت.",

        'notif.withdraw_approved':
            "✅ <b>تمت الموافقة على طلب السحب</b>\n\n"
            "💸 سيتم الإرسال في أسرع وقت\n\n"
            "━━━━━━━━━━━━━━━━━\n"
            "💰 المبلغ: <b>{amount} USDT</b>\n"
            "💵 العمولة: {fee} ({pct}%)\n"
            "✅ الصافي: <b>{net} USDT</b>\n"
            "📮 إلى: <code>{wallet}</code>\n"
            "━━━━━━━━━━━━━━━━━",
        'notif.withdraw_rejected':
            "❌ <b>تم رفض طلب السحب</b>{reason_line}\n\n"
            "💸 المبلغ: <b>{amount} USDT</b>\n"
            "↩️ أُعيد إلى محفظة الدخل.",
        'notif.reject_reason': "\n\n📝 <b>السبب:</b> {reason}",

        'notif.matured':
            "🎉 <b>انتهت فترة استثمارك!</b>\n\n"
            "💰 تم إرجاع رأس المال: <b>{amount} USDT</b>\n"
            "📥 إلى محفظة الدخل الخاصة بك.\n\n"
            "📅 بدأ في: {date}\n\n"
            "يمكنك الآن:\n"
            "• 💸 سحب أي مبلغ من محفظتك\n"
            "• ♻️ إعادة استثمار أي مبلغ (الحد الأدنى 20 USDT)\n\n"
            "افتح التطبيق للاختيار.",

        'notif.reinvested':
            "♻️ <b>تمت إعادة استثمار رأس المال</b>\n💰 <b>{amount} USDT</b>\n📅 بدأت دورة جديدة.",
        'notif.withdrawn_income':
            "✅ <b>تم سحب رأس المال إلى محفظة الدخل</b>\n💰 <b>{amount} USDT</b>",
        'notif.external_sent':
            "📮 <b>تم إرسال طلب السحب الخارجي</b>\n"
            "💰 <b>{amount} USDT</b>\n📮 <code>{wallet}</code>\n"
            "🆔 #{wid}\n⏳ بانتظار الموافقة",
        'notif.split_done':
            "🔀 <b>تم تقسيم رأس المال</b>\n"
            "♻️ أُعيد استثمار: <b>{rein} USDT</b>\n"
            "💵 إلى محفظة الدخل: <b>{wd} USDT</b>",

        'notif.manual_profit':
            "🎁 <b>تمت إضافة مكافأة</b>\n"
            "💰 المبلغ: {amount} USDT\n{note_line}"
            "💵 رصيد المحفظة: {balance} USDT",
        'notif.manual_deduct':
            "⚠️ <b>تم خصم مبلغ</b>\n"
            "💸 {amount} USDT\n{note_line}"
            "💵 رصيد المحفظة: {balance} USDT",
        'notif.note_line': "📝 الملاحظة: {note}\n",

        'notif.duration_updated':
            "📅 <b>تم تحديث مدة استثمارك</b>\n⏱️ <b>{days} يوم</b> (افتراضية)",
        'notif.duration_custom':
            "📅 <b>مدة استثمار خاصة</b>\n⏱️ <b>{days} يوم</b>",

        'notif.invest_stopped':
            "⏸️ <b>تم إيقاف استثمارك مؤقتاً</b>\n💰 {amount} USDT",
        'notif.invest_resumed':
            "▶️ <b>تم إعادة تشغيل استثمارك</b>\n💰 {amount} USDT",

        # ===================== إشعارات الأدمن =====================
        'adm.deposit_new':
            "💳 <b>طلب إيداع جديد</b>\n"
            "👤 {name} (@{username})\n"
            "🆔 <code>{tg_id}</code>\n"
            "💰 <b>{amount} USDT</b>\n"
            "🆔 #{id}",
        'adm.withdraw_new':
            "💸 <b>طلب سحب جديد</b>\n"
            "👤 {name} (@{username})\n"
            "🆔 <code>{tg_id}</code>\n"
            "💰 {amount} USDT\n"
            "💵 العمولة: {fee} ({pct}%)\n"
            "✅ الصافي: {net} USDT\n"
            "📮 <code>{wallet}</code>\n#{id}",

        'adm.daily_report':
            "📊 <b>تقرير {date}</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "💰 <b>أرباح اليوم:</b> {profit_count} عملية — <b>{profit_total} USDT</b>\n\n"
            "💳 <b>إيداعات:</b> {dep_count} | {dep_total} USDT\n"
            "💸 <b>سحوبات:</b> {wd_count} | {wd_total} USDT\n\n"
            "⏳ <b>معلقة:</b> إيداع {pend_dep} | سحب {pend_wd}\n\n"
            "⚡ <b>الاستثمارات:</b>\n"
            "  • نشطة: {inv_active} | موقوفة: {inv_stopped}\n"
            "  • منتهية: {inv_matured}\n"
            "  • رأس مال نشط: {inv_amount} USDT\n\n"
            "👥 مستخدمون: {users}\n"
            "💰 أرصدة: {balances} USDT",
    },

    'en': {
        # ===================== User Notifications =====================
        'notif.deposit_approved':
            "💯 <b>Deposit Confirmation</b> 💯\n\n"
            "Hello <b>{name}</b> 👋\n\n"
            "Your deposit of ✨ <b>{amount} USDT</b> ✨ was successful.\n\n"
            "📊 <b>Investment details:</b>\n"
            "━━━━━━━━━━━━━━━━━\n"
            "{level_line}\n"
            "⏱️ Duration: <b>{duration} days</b>\n"
            "📊 Invested: <b>{invest} USDT</b>\n"
            "💰 Income wallet: <b>{income} USDT</b>\n"
            "💵 Total deposits: <b>{total_dep} USDT</b>\n"
            "━━━━━━━━━━━━━━━━━",
        'notif.level_line': "📈 Level: <b>{name}</b> ({pct}% daily)",
        'notif.deposit_rejected':
            "😔 <b>We couldn't confirm your deposit</b>\n\n"
            "💰 Amount: {amount} USDT\n"
            "📷 Screenshot was sent to admin.{support_line}",
        'notif.support_line': "\n\n💬 Contact: @{support}",
        'notif.support_line_default': "\n\n💬 Contact our support team via the bot.",

        'notif.withdraw_approved':
            "✅ <b>Withdrawal approved</b>\n\n"
            "💸 Will be sent shortly\n\n"
            "━━━━━━━━━━━━━━━━━\n"
            "💰 Amount: <b>{amount} USDT</b>\n"
            "💵 Fee: {fee} ({pct}%)\n"
            "✅ Net: <b>{net} USDT</b>\n"
            "📮 To: <code>{wallet}</code>\n"
            "━━━━━━━━━━━━━━━━━",
        'notif.withdraw_rejected':
            "❌ <b>Withdrawal rejected</b>{reason_line}\n\n"
            "💸 <b>{amount} USDT</b>\n↩️ Returned to income wallet.",
        'notif.reject_reason': "\n\n📝 <b>Reason:</b> {reason}",

        'notif.matured':
            "🎉 <b>Your investment has matured!</b>\n\n"
            "💰 Capital returned: <b>{amount} USDT</b>\n"
            "📥 To your income wallet.\n\n"
            "📅 Started on: {date}\n\n"
            "You can now:\n"
            "• 💸 Withdraw any amount\n"
            "• ♻️ Reinvest any amount (min 20 USDT)\n\n"
            "Open the app to choose.",

        'notif.reinvested':
            "♻️ <b>Capital reinvested</b>\n💰 <b>{amount} USDT</b>\n📅 New cycle started.",
        'notif.withdrawn_income':
            "✅ <b>Capital withdrawn to income wallet</b>\n💰 <b>{amount} USDT</b>",
        'notif.external_sent':
            "📮 <b>External withdrawal requested</b>\n"
            "💰 <b>{amount} USDT</b>\n📮 <code>{wallet}</code>\n"
            "🆔 #{wid}\n⏳ Awaiting approval",
        'notif.split_done':
            "🔀 <b>Capital split</b>\n"
            "♻️ Reinvested: <b>{rein} USDT</b>\n"
            "💵 To income wallet: <b>{wd} USDT</b>",

        'notif.manual_profit':
            "🎁 <b>Bonus added</b>\n"
            "💰 Amount: {amount} USDT\n{note_line}"
            "💵 Wallet balance: {balance} USDT",
        'notif.manual_deduct':
            "⚠️ <b>Amount deducted</b>\n"
            "💸 {amount} USDT\n{note_line}"
            "💵 Wallet balance: {balance} USDT",
        'notif.note_line': "📝 Note: {note}\n",

        'notif.duration_updated':
            "📅 <b>Investment duration updated</b>\n⏱️ <b>{days} days</b> (default)",
        'notif.duration_custom':
            "📅 <b>Custom duration set</b>\n⏱️ <b>{days} days</b>",

        'notif.invest_stopped':
            "⏸️ <b>Investment paused</b>\n💰 {amount} USDT",
        'notif.invest_resumed':
            "▶️ <b>Investment resumed</b>\n💰 {amount} USDT",

        # ===================== Admin Notifications =====================
        'adm.deposit_new':
            "💳 <b>New deposit</b>\n"
            "👤 {name} (@{username})\n"
            "🆔 <code>{tg_id}</code>\n"
            "💰 <b>{amount} USDT</b>\n"
            "🆔 #{id}",
        'adm.withdraw_new':
            "💸 <b>New withdrawal</b>\n"
            "👤 {name} (@{username})\n"
            "🆔 <code>{tg_id}</code>\n"
            "💰 {amount} USDT\n"
            "💵 Fee: {fee} ({pct}%)\n"
            "✅ Net: {net} USDT\n"
            "📮 <code>{wallet}</code>\n#{id}",

        'adm.daily_report':
            "📊 <b>Report {date}</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "💰 <b>Profits:</b> {profit_count} ops — <b>{profit_total} USDT</b>\n\n"
            "💳 <b>Deposits:</b> {dep_count} | {dep_total} USDT\n"
            "💸 <b>Withdrawals:</b> {wd_count} | {wd_total} USDT\n\n"
            "⏳ <b>Pending:</b> D {pend_dep} | W {pend_wd}\n\n"
            "⚡ <b>Investments:</b>\n"
            "  • Active: {inv_active} | Stopped: {inv_stopped}\n"
            "  • Matured: {inv_matured}\n"
            "  • Active capital: {inv_amount} USDT\n\n"
            "👥 Users: {users}\n"
            "💰 Balances: {balances} USDT",
    },
}

def t(key, lang=DEFAULT_LANG, **vars):
    if lang not in LANGS:
        lang = DEFAULT_LANG
    txt = T.get(lang, {}).get(key)
    if txt is None:
        txt = T[DEFAULT_LANG].get(key, key)
    if vars:
        for k, v in vars.items():
            txt = txt.replace('{' + k + '}', str(v))
    return txt

def normalize_lang(x):
    x = (x or '').strip().lower()
    if x.startswith('en'):
        return 'en'
    return 'ar'