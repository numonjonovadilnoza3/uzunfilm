from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="🆓 Tekin Tarif", callback_data="tariff_free")
    kb.button(text="👑 Premium Tarif", callback_data="tariff_premium")
    kb.adjust(2)
    return kb.as_markup()


def subscribe_kb(channels, socials=None):
    kb = InlineKeyboardBuilder()
    for ch in channels:
        if ch['join_type'] == 'request':
            label = f"🔒 {ch['channel_name']}"
        else:
            label = f"📢 {ch['channel_name']}"
        kb.button(text=label, url=ch['invite_link'])
    if socials:
        for s in socials:
            kb.button(text=f"🌐 {s['name']}", url=s['url'])
    kb.button(text="✅ Tekshirish", callback_data="check_sub")
    kb.adjust(1)
    return kb.as_markup()


def premium_tariff_kb(packages):
    kb = InlineKeyboardBuilder()
    for pkg in packages:
        kb.button(text=f"💎 {pkg['name']} — {pkg['days']} kun | {pkg['price']:,.0f} so'm", callback_data=f"buy_pkg:{pkg['id']}")
    kb.button(text="🔙 Orqaga", callback_data="back_main")
    kb.adjust(1)
    return kb.as_markup()


def buy_premium_confirm_kb(pkg_id):
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ To'lovni amalga oshirdim", callback_data=f"confirm_pay:{pkg_id}")
    kb.button(text="🔙 Orqaga", callback_data="tariff_premium")
    kb.adjust(1)
    return kb.as_markup()


def payment_sent_kb(req_id):
    kb = InlineKeyboardBuilder()
    kb.button(text="📨 Chekni yubordim", callback_data=f"sent_receipt:{req_id}")
    kb.button(text="🔙 Orqaga", callback_data="tariff_premium")
    kb.adjust(1)
    return kb.as_markup()


def admin_confirm_payment_kb(req_id, user_id):
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Tasdiqlash", callback_data=f"admin_confirm:{req_id}:{user_id}")
    kb.button(text="❌ Rad etish", callback_data=f"admin_reject:{req_id}:{user_id}")
    kb.adjust(2)
    return kb.as_markup()


# ── Admin Panel ──────────────────────────────────────────────────────────────
def admin_panel_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="📊 Statistika", callback_data="admin_stats")
    kb.button(text="🎬 Kinolar", callback_data="admin_movies")
    kb.button(text="📢 Kanallar", callback_data="admin_channels")
    kb.button(text="👑 Premium", callback_data="admin_premium")
    kb.button(text="📣 Habar Yuborish", callback_data="admin_broadcast")
    kb.button(text="👮 Adminlar", callback_data="admin_admins")
    kb.button(text="⚙️ Sozlamalar", callback_data="admin_settings")
    kb.adjust(2)
    return kb.as_markup()


def admin_movies_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Kino Qo'shish", callback_data="movie_add")
    kb.button(text="🔍 Kino Qidirish", callback_data="movie_search")
    kb.button(text="📋 Barcha Kinolar", callback_data="movie_list")
    kb.button(text="🔙 Admin Panel", callback_data="admin_panel")
    kb.adjust(2)
    return kb.as_markup()


def admin_channels_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Kanal Qo'shish", callback_data="channel_add")
    kb.button(text="🌐 Ijtimoiy Tarmoq Qo'shish", callback_data="social_add")
    kb.button(text="📋 Kanallar Ro'yxati", callback_data="channel_list")
    kb.button(text="🌍 Ijtimoiy Tarmoqlar", callback_data="social_list")
    kb.button(text="📺 Kino Kanali", callback_data="movie_channel_set")
    kb.button(text="🔙 Admin Panel", callback_data="admin_panel")
    kb.adjust(2)
    return kb.as_markup()


def admin_premium_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="📦 Paketlar Boshqaruvi", callback_data="pkg_manage")
    kb.button(text="👥 Premium Foydalanuvchilar", callback_data="premium_users_list")
    kb.button(text="💳 Monitor Sozlamalari", callback_data="monitor_settings")
    kb.button(text="🔙 Admin Panel", callback_data="admin_panel")
    kb.adjust(2)
    return kb.as_markup()


def admin_broadcast_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="📝 Oddiy Habar", callback_data="broadcast_normal")
    kb.button(text="↩️ Forward Habar", callback_data="broadcast_forward")
    kb.button(text="🔙 Admin Panel", callback_data="admin_panel")
    kb.adjust(2)
    return kb.as_markup()


def admin_settings_kb(can_share):
    share_text = "🔓 Ulashish Yoqiq" if can_share else "🔒 Ulashish O'chiq"
    kb = InlineKeyboardBuilder()
    kb.button(text=share_text, callback_data="toggle_share")
    kb.button(text="🔙 Admin Panel", callback_data="admin_panel")
    kb.adjust(1)
    return kb.as_markup()


def admin_admins_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Admin Qo'shish", callback_data="admin_add")
    kb.button(text="📋 Adminlar Ro'yxati", callback_data="admin_list")
    kb.button(text="🔙 Admin Panel", callback_data="admin_panel")
    kb.adjust(2)
    return kb.as_markup()


def pkg_manage_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Paket Qo'shish", callback_data="pkg_add")
    kb.button(text="📋 Paketlar Ro'yxati", callback_data="pkg_list")
    kb.button(text="🔙 Premium", callback_data="admin_premium")
    kb.adjust(2)
    return kb.as_markup()


def monitor_settings_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="🆔 Monitor ID", callback_data="set_monitor_id")
    kb.button(text="💳 Karta Raqami", callback_data="set_card_number")
    kb.button(text="👤 Ism Familiya", callback_data="set_card_owner")
    kb.button(text="🔙 Premium", callback_data="admin_premium")
    kb.adjust(2)
    return kb.as_markup()


def movie_edit_kb(code, is_active):
    kb = InlineKeyboardBuilder()
    status_text = "🔴 O'chirish" if is_active else "🟢 Yoqish"
    kb.button(text="✏️ Tahrirlash", callback_data=f"movie_edit:{code}")
    kb.button(text=status_text, callback_data=f"movie_toggle:{code}")
    kb.button(text="🗑️ O'chirish", callback_data=f"movie_delete:{code}")
    kb.button(text="🔙 Orqaga", callback_data="movie_list")
    kb.adjust(2)
    return kb.as_markup()


def back_kb(callback="admin_panel"):
    kb = InlineKeyboardBuilder()
    kb.button(text="🔙 Orqaga", callback_data=callback)
    return kb.as_markup()


def channel_type_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="📢 Ommaviy", callback_data="ch_type:public")
    kb.button(text="🔒 Zayafka (Private)", callback_data="ch_type:request")
    kb.adjust(2)
    return kb.as_markup()
