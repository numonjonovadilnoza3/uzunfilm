from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.db import *
from keyboards.keyboards import *

router = Router()


class S(StatesGroup):
    # Movie
    movie_code = State()
    movie_title = State()
    movie_file = State()
    movie_desc = State()
    movie_search_q = State()
    movie_edit_title = State()
    movie_edit_desc = State()
    edit_code = State()
    # Channel
    ch_name = State()
    ch_id = State()
    ch_link = State()
    ch_type = State()
    # Social
    social_name = State()
    social_url = State()
    # Admin
    new_admin_id = State()
    # Package
    pkg_name = State()
    pkg_days = State()
    pkg_price = State()
    pkg_desc = State()
    # Broadcast
    broadcast_msg = State()
    broadcast_fwd = State()
    # Monitor
    monitor_id_input = State()
    card_num_input = State()
    card_owner_input = State()
    movie_channel_input = State()


# ── Entry ─────────────────────────────────────────────────────────────────────
@router.message(Command("admin"))
async def cmd_admin(message: Message):
    if not await is_admin(message.from_user.id): return
    await message.answer("🔐 <b>Admin Panel</b>", reply_markup=admin_panel_kb(), parse_mode="HTML")


@router.callback_query(F.data == "admin_panel")
async def admin_panel(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        await call.answer("❌ Ruxsat yo'q!", show_alert=True); return
    await call.message.edit_text("🔐 <b>Admin Panel</b>", reply_markup=admin_panel_kb(), parse_mode="HTML")


# ── Stats ─────────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "admin_stats")
async def admin_stats(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    total = await get_total_users()
    today = await get_today_users()
    views = await get_total_views()
    premium = await get_premium_users()
    movies = await get_all_movies()
    await call.message.edit_text(
        f"📊 <b>Statistika</b>\n\n"
        f"👥 Jami foydalanuvchilar: <b>{total}</b>\n"
        f"📅 Bugun qo'shildi: <b>{today}</b>\n"
        f"🎬 Jami ko'rishlar: <b>{views}</b>\n"
        f"👑 Premium: <b>{len(premium)}</b>\n"
        f"🎞️ Kinolar: <b>{len(movies)}</b>",
        reply_markup=back_kb(), parse_mode="HTML"
    )


# ── Movies ────────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "admin_movies")
async def admin_movies_menu(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    await call.message.edit_text("🎬 <b>Kinolar Boshqaruvi</b>", reply_markup=admin_movies_kb(), parse_mode="HTML")


@router.callback_query(F.data == "movie_add")
async def movie_add_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(S.movie_code)
    await call.message.edit_text("➕ <b>Yangi Kino</b>\n\n1️⃣ Kino kodini kiriting:", reply_markup=back_kb("admin_movies"), parse_mode="HTML")


@router.message(S.movie_code)
async def movie_code_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    code = message.text.strip()
    existing = await get_movie(code)
    if existing:
        await message.answer(f"⚠️ <code>{code}</code> kodi allaqachon mavjud!", parse_mode="HTML"); return
    await state.update_data(code=code)
    await state.set_state(S.movie_title)
    await message.answer("2️⃣ Kino nomini kiriting:")


@router.message(S.movie_title)
async def movie_title_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    await state.update_data(title=message.text.strip())
    await state.set_state(S.movie_file)
    await message.answer("3️⃣ Kino faylini yuboring (video yoki document):")


@router.message(S.movie_file, F.video | F.document)
async def movie_file_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    file_id = message.video.file_id if message.video else message.document.file_id
    await state.update_data(file_id=file_id)
    await state.set_state(S.movie_desc)
    await message.answer("4️⃣ Tavsif kiriting (/skip — o'tkazib yuborish):")


@router.message(S.movie_desc)
async def movie_desc_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    desc = "" if message.text == "/skip" else message.text.strip()
    data = await state.get_data()
    await state.clear()
    await add_movie(data['code'], data['title'], data['file_id'], desc)
    await message.answer(f"✅ Kino qo'shildi!\n🔢 Kod: <code>{data['code']}</code>\n🎬 Nom: {data['title']}", parse_mode="HTML", reply_markup=admin_movies_kb())


@router.callback_query(F.data == "movie_list")
async def movie_list(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    movies = await get_all_movies()
    if not movies:
        await call.message.edit_text("🎬 Kinolar yo'q.", reply_markup=back_kb("admin_movies")); return
    kb = InlineKeyboardBuilder()
    for m in movies[:20]:
        status = "🟢" if m['is_active'] else "🔴"
        kb.button(text=f"{status} [{m['code']}] {m['title']}", callback_data=f"movie_view:{m['code']}")
    kb.button(text="🔙 Orqaga", callback_data="admin_movies")
    kb.adjust(1)
    await call.message.edit_text(f"🎬 <b>Kinolar</b> ({len(movies)} ta)", reply_markup=kb.as_markup(), parse_mode="HTML")


@router.callback_query(F.data.startswith("movie_view:"))
async def movie_view(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    code = call.data.split(":")[1]
    import aiosqlite
    from config import DB_PATH
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM movies WHERE code=?", (code,)) as cur:
            movie = await cur.fetchone()
    if not movie:
        await call.answer("❌ Topilmadi!", show_alert=True); return
    status = "🟢 Faol" if movie['is_active'] else "🔴 O'chirilgan"
    text = f"🎬 <b>{movie['title']}</b>\n\n🔢 Kod: <code>{movie['code']}</code>\n📌 Holat: {status}"
    if movie['description']:
        text += f"\n📝 {movie['description']}"
    await call.message.edit_text(text, reply_markup=movie_edit_kb(movie['code'], movie['is_active']), parse_mode="HTML")


@router.callback_query(F.data.startswith("movie_toggle:"))
async def movie_toggle(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    code = call.data.split(":")[1]
    import aiosqlite
    from config import DB_PATH
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM movies WHERE code=?", (code,)) as cur:
            movie = await cur.fetchone()
    if not movie: return
    await update_movie(code, movie['title'], movie['description'] or "", 0 if movie['is_active'] else 1)
    await call.answer("✅ Holat o'zgartirildi!")
    await movie_view(call)


@router.callback_query(F.data.startswith("movie_delete:"))
async def movie_delete(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    code = call.data.split(":")[1]
    await delete_movie(code)
    await call.answer("✅ O'chirildi!")
    await call.message.edit_text("✅ Kino o'chirildi.", reply_markup=back_kb("admin_movies"))


@router.callback_query(F.data.startswith("movie_edit:"))
async def movie_edit_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    code = call.data.split(":")[1]
    await state.update_data(edit_code=code)
    await state.set_state(S.movie_edit_title)
    await call.message.edit_text("✏️ Yangi nomini kiriting (/skip — o'zgartirmaslik):", reply_markup=back_kb(f"movie_view:{code}"))


@router.message(S.movie_edit_title)
async def movie_edit_title(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    await state.update_data(new_title=message.text.strip())
    await state.set_state(S.movie_edit_desc)
    await message.answer("✏️ Yangi tavsifini kiriting (/skip — o'zgartirmaslik):")


@router.message(S.movie_edit_desc)
async def movie_edit_desc_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    data = await state.get_data()
    await state.clear()
    code = data['edit_code']
    import aiosqlite
    from config import DB_PATH
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM movies WHERE code=?", (code,)) as cur:
            movie = await cur.fetchone()
    if not movie:
        await message.answer("❌ Topilmadi!"); return
    new_title = movie['title'] if data['new_title'] == '/skip' else data['new_title']
    new_desc = movie['description'] or "" if message.text == '/skip' else message.text.strip()
    await update_movie(code, new_title, new_desc, movie['is_active'])
    await message.answer(f"✅ Kino yangilandi!\n🔢 Kod: <code>{code}</code>", parse_mode="HTML", reply_markup=admin_movies_kb())


@router.callback_query(F.data == "movie_search")
async def movie_search_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(S.movie_search_q)
    await call.message.edit_text("🔍 Qidiruv so'zini kiriting:", reply_markup=back_kb("admin_movies"))


@router.message(S.movie_search_q)
async def movie_search_results(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    await state.clear()
    results = await search_movies(message.text.strip())
    if not results:
        await message.answer("❌ Topilmadi.", reply_markup=admin_movies_kb()); return
    kb = InlineKeyboardBuilder()
    for m in results[:10]:
        status = "🟢" if m['is_active'] else "🔴"
        kb.button(text=f"{status} [{m['code']}] {m['title']}", callback_data=f"movie_view:{m['code']}")
    kb.button(text="🔙 Orqaga", callback_data="admin_movies")
    kb.adjust(1)
    await message.answer(f"🔍 <b>{len(results)}</b> ta natija", reply_markup=kb.as_markup(), parse_mode="HTML")


# ── Channels ──────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "admin_channels")
async def admin_channels_menu(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    await call.message.edit_text("📢 <b>Kanallar Boshqaruvi</b>", reply_markup=admin_channels_kb(), parse_mode="HTML")


@router.callback_query(F.data == "channel_add")
async def channel_add_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(S.ch_name)
    await call.message.edit_text("📢 <b>Kanal Qo'shish</b>\n\n1️⃣ Kanal nomini kiriting:", reply_markup=back_kb("admin_channels"), parse_mode="HTML")


@router.message(S.ch_name)
async def ch_name_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    await state.update_data(ch_name=message.text.strip())
    await state.set_state(S.ch_id)
    await message.answer("2️⃣ Kanal ID sini kiriting:\nMisol: <code>-1001234567890</code>", parse_mode="HTML")


@router.message(S.ch_id)
async def ch_id_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    await state.update_data(ch_id=message.text.strip())
    await state.set_state(S.ch_link)
    await message.answer("3️⃣ Invite linkini kiriting:\nMisol: <code>https://t.me/kanalnom</code>", parse_mode="HTML")


@router.message(S.ch_link)
async def ch_link_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    await state.update_data(ch_link=message.text.strip())
    await state.set_state(S.ch_type)
    await message.answer("4️⃣ Kanal turini tanlang:", reply_markup=channel_type_kb())


@router.callback_query(F.data.startswith("ch_type:"), S.ch_type)
async def ch_type_input(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    ch_type = call.data.split(":")[1]
    data = await state.get_data()
    await state.clear()
    await add_channel(data['ch_id'], data['ch_name'], data['ch_link'], ch_type)
    type_label = "Ommaviy 📢" if ch_type == 'public' else "Zayafka 🔒"
    await call.message.edit_text(
        f"✅ <b>Kanal qo'shildi!</b>\n\n📛 {data['ch_name']}\n🆔 <code>{data['ch_id']}</code>\n📌 {type_label}\n\n⚠️ Botni kanalga <b>admin</b> sifatida qo'shing!",
        reply_markup=back_kb("admin_channels"), parse_mode="HTML"
    )


@router.callback_query(F.data == "channel_list")
async def channel_list(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    channels = await get_channels()
    if not channels:
        await call.message.edit_text("📢 Kanallar yo'q.", reply_markup=back_kb("admin_channels")); return
    kb = InlineKeyboardBuilder()
    for ch in channels:
        icon = "📢" if ch['join_type'] == 'public' else "🔒"
        kb.button(text=f"{icon} {ch['channel_name']}", callback_data=f"ch_view:{ch['channel_id']}")
    kb.button(text="🔙 Orqaga", callback_data="admin_channels")
    kb.adjust(1)
    await call.message.edit_text(f"📢 <b>Kanallar</b> ({len(channels)} ta)", reply_markup=kb.as_markup(), parse_mode="HTML")


@router.callback_query(F.data.startswith("ch_view:"))
async def ch_view(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    ch_id = call.data.split(":", 1)[1]
    channels = await get_channels()
    ch = next((c for c in channels if c['channel_id'] == ch_id), None)
    if not ch:
        await call.answer("❌ Topilmadi!", show_alert=True); return
    kb = InlineKeyboardBuilder()
    kb.button(text="🗑️ O'chirish", callback_data=f"ch_delete:{ch_id}")
    kb.button(text="🔙 Orqaga", callback_data="channel_list")
    kb.adjust(2)
    type_label = "Ommaviy 📢" if ch['join_type'] == 'public' else "Zayafka 🔒"
    await call.message.edit_text(
        f"📢 <b>{ch['channel_name']}</b>\n🆔 <code>{ch['channel_id']}</code>\n🔗 {ch['invite_link']}\n📌 {type_label}",
        reply_markup=kb.as_markup(), parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("ch_delete:"))
async def ch_delete(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    ch_id = call.data.split(":", 1)[1]
    await delete_channel(ch_id)
    await call.answer("✅ O'chirildi!")
    await call.message.edit_text("✅ Kanal o'chirildi.", reply_markup=back_kb("admin_channels"))


# ── Social Links ──────────────────────────────────────────────────────────────
@router.callback_query(F.data == "social_add")
async def social_add_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(S.social_name)
    await call.message.edit_text("🌐 <b>Ijtimoiy Tarmoq Qo'shish</b>\n\n1️⃣ Nomini kiriting (masalan: Instagram, YouTube):", reply_markup=back_kb("admin_channels"), parse_mode="HTML")


@router.message(S.social_name)
async def social_name_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    await state.update_data(social_name=message.text.strip())
    await state.set_state(S.social_url)
    await message.answer("2️⃣ Havolasini kiriting:\nMisol: <code>https://instagram.com/sizning_sahifa</code>", parse_mode="HTML")


@router.message(S.social_url)
async def social_url_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    data = await state.get_data()
    await state.clear()
    await add_social(data['social_name'], message.text.strip())
    await message.answer(f"✅ <b>{data['social_name']}</b> qo'shildi!", parse_mode="HTML", reply_markup=admin_channels_kb())


@router.callback_query(F.data == "social_list")
async def social_list(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    socials = await get_socials()
    if not socials:
        await call.message.edit_text("🌐 Ijtimoiy tarmoqlar yo'q.", reply_markup=back_kb("admin_channels")); return
    kb = InlineKeyboardBuilder()
    for s in socials:
        kb.button(text=f"🌐 {s['name']}", callback_data=f"social_delete:{s['id']}")
    kb.button(text="🔙 Orqaga", callback_data="admin_channels")
    kb.adjust(1)
    await call.message.edit_text(f"🌐 <b>Ijtimoiy Tarmoqlar</b> ({len(socials)} ta)\n\nO'chirish uchun bosing:", reply_markup=kb.as_markup(), parse_mode="HTML")


@router.callback_query(F.data.startswith("social_delete:"))
async def social_delete(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    social_id = int(call.data.split(":")[1])
    await delete_social(social_id)
    await call.answer("✅ O'chirildi!")
    await social_list(call)


# ── Admins ────────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "admin_admins")
async def admin_admins_menu(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    await call.message.edit_text("👮 <b>Adminlar</b>", reply_markup=admin_admins_kb(), parse_mode="HTML")


@router.callback_query(F.data == "admin_add")
async def admin_add_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(S.new_admin_id)
    await call.message.edit_text("👮 Foydalanuvchi ID sini kiriting:", reply_markup=back_kb("admin_admins"))


@router.message(S.new_admin_id)
async def new_admin_id_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    await state.clear()
    try:
        uid = int(message.text.strip())
        await add_admin(uid)
        await message.answer(f"✅ Admin qo'shildi!\n🆔 <code>{uid}</code>", parse_mode="HTML", reply_markup=admin_admins_kb())
    except ValueError:
        await message.answer("❌ Noto'g'ri ID!", reply_markup=admin_admins_kb())


@router.callback_query(F.data == "admin_list")
async def admin_list(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    admins = await get_admins()
    from config import ADMIN_IDS
    text = f"👮 <b>Adminlar</b>\n\n🔑 Asosiy: {', '.join(f'<code>{a}</code>' for a in ADMIN_IDS)}\n\n"
    kb = InlineKeyboardBuilder()
    for a in admins:
        text += f"• <code>{a['user_id']}</code>\n"
        kb.button(text=f"❌ {a['user_id']}", callback_data=f"admin_remove:{a['user_id']}")
    if not admins:
        text += "Qo'shimcha adminlar yo'q."
    kb.button(text="🔙 Orqaga", callback_data="admin_admins")
    kb.adjust(2)
    await call.message.edit_text(text, reply_markup=kb.as_markup(), parse_mode="HTML")


@router.callback_query(F.data.startswith("admin_remove:"))
async def admin_remove(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    uid = int(call.data.split(":")[1])
    await remove_admin(uid)
    await call.answer(f"✅ O'chirildi!")
    await admin_list(call)


# ── Premium ───────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "admin_premium")
async def admin_premium_menu(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    await call.message.edit_text("👑 <b>Premium Boshqaruvi</b>", reply_markup=admin_premium_kb(), parse_mode="HTML")


@router.callback_query(F.data == "pkg_manage")
async def pkg_manage_menu(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    await call.message.edit_text("📦 <b>Paketlar</b>", reply_markup=pkg_manage_kb(), parse_mode="HTML")


@router.callback_query(F.data == "pkg_add")
async def pkg_add_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(S.pkg_name)
    await call.message.edit_text("📦 1️⃣ Paket nomini kiriting:", reply_markup=back_kb("pkg_manage"))


@router.message(S.pkg_name)
async def pkg_name_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    await state.update_data(pkg_name=message.text.strip())
    await state.set_state(S.pkg_days)
    await message.answer("2️⃣ Nech kunlik?")


@router.message(S.pkg_days)
async def pkg_days_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    try:
        await state.update_data(pkg_days=int(message.text.strip()))
        await state.set_state(S.pkg_price)
        await message.answer("3️⃣ Narxini kiriting (so'mda):")
    except ValueError:
        await message.answer("❌ Faqat raqam!")


@router.message(S.pkg_price)
async def pkg_price_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    try:
        await state.update_data(pkg_price=float(message.text.strip()))
        await state.set_state(S.pkg_desc)
        await message.answer("4️⃣ Tavsif kiriting (/skip):")
    except ValueError:
        await message.answer("❌ Faqat raqam!")


@router.message(S.pkg_desc)
async def pkg_desc_input(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    data = await state.get_data()
    await state.clear()
    desc = "" if message.text == "/skip" else message.text.strip()
    await add_package(data['pkg_name'], data['pkg_days'], data['pkg_price'], desc)
    await message.answer(f"✅ Paket qo'shildi!\n📦 {data['pkg_name']} — {data['pkg_days']} kun\n💰 {data['pkg_price']:,.0f} so'm", parse_mode="HTML", reply_markup=pkg_manage_kb())


@router.callback_query(F.data == "pkg_list")
async def pkg_list(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    packages = await get_packages()
    if not packages:
        await call.message.edit_text("📦 Paketlar yo'q.", reply_markup=back_kb("pkg_manage")); return
    kb = InlineKeyboardBuilder()
    text = "📦 <b>Paketlar</b>\n\n"
    for pkg in packages:
        text += f"• <b>{pkg['name']}</b> — {pkg['days']} kun | {pkg['price']:,.0f} so'm\n"
        kb.button(text=f"🗑️ {pkg['name']}", callback_data=f"pkg_delete:{pkg['id']}")
    kb.button(text="🔙 Orqaga", callback_data="pkg_manage")
    kb.adjust(2)
    await call.message.edit_text(text, reply_markup=kb.as_markup(), parse_mode="HTML")


@router.callback_query(F.data.startswith("pkg_delete:"))
async def pkg_delete(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    await delete_package(int(call.data.split(":")[1]))
    await call.answer("✅ O'chirildi!")
    await pkg_list(call)


@router.callback_query(F.data == "premium_users_list")
async def premium_users_list(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    users = await get_premium_users()
    if not users:
        await call.message.edit_text("👑 Premium foydalanuvchilar yo'q.", reply_markup=back_kb("admin_premium")); return
    text = f"👑 <b>Premium Foydalanuvchilar</b> ({len(users)} ta)\n\n"
    for u in users[:20]:
        name = u['full_name'] or u['username'] or f"ID:{u['user_id']}"
        text += f"• {name} — {u['package_name']} (tugaydi: {u['expires_at'][:10]})\n"
    await call.message.edit_text(text, reply_markup=back_kb("admin_premium"), parse_mode="HTML")


# ── Monitor ───────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "monitor_settings")
async def monitor_settings_menu(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    mid = await get_setting('monitor_id') or "Belgilanmagan"
    card = await get_setting('card_number') or "Belgilanmagan"
    owner = await get_setting('card_owner') or "Belgilanmagan"
    await call.message.edit_text(
        f"💳 <b>Monitor Sozlamalari</b>\n\n🆔 Monitor ID: <code>{mid}</code>\n💳 Karta: <code>{card}</code>\n👤 Egasi: {owner}",
        reply_markup=monitor_settings_kb(), parse_mode="HTML"
    )


@router.callback_query(F.data == "set_monitor_id")
async def set_monitor_id(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(S.monitor_id_input)
    await call.message.edit_text("🆔 Monitor Telegram ID sini kiriting:", reply_markup=back_kb("monitor_settings"))


@router.message(S.monitor_id_input)
async def monitor_id_save(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    await state.clear()
    await set_setting('monitor_id', message.text.strip())
    await message.answer("✅ Monitor ID saqlandi!", reply_markup=monitor_settings_kb())


@router.callback_query(F.data == "set_card_number")
async def set_card_number(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(S.card_num_input)
    await call.message.edit_text("💳 Karta raqamini kiriting:", reply_markup=back_kb("monitor_settings"))


@router.message(S.card_num_input)
async def card_num_save(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    await state.clear()
    await set_setting('card_number', message.text.strip())
    await message.answer("✅ Karta raqami saqlandi!", reply_markup=monitor_settings_kb())


@router.callback_query(F.data == "set_card_owner")
async def set_card_owner(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(S.card_owner_input)
    await call.message.edit_text("👤 Ism familiyani kiriting:", reply_markup=back_kb("monitor_settings"))


@router.message(S.card_owner_input)
async def card_owner_save(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id): return
    await state.clear()
    await set_setting('card_owner', message.text.strip())
    await message.answer("✅ Saqlandi!", reply_markup=monitor_settings_kb())


# ── Broadcast ─────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_menu(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    await call.message.edit_text("📣 <b>Habar Yuborish</b>", reply_markup=admin_broadcast_kb(), parse_mode="HTML")


@router.callback_query(F.data == "broadcast_normal")
async def broadcast_normal_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(S.broadcast_msg)
    await call.message.edit_text("📝 Yubormoqchi bo'lgan habaringizni yuboring:", reply_markup=back_kb("admin_broadcast"))


@router.message(S.broadcast_msg)
async def broadcast_send(message: Message, state: FSMContext, bot: Bot):
    if not await is_admin(message.from_user.id): return
    await state.clear()
    users = await get_all_users()
    success = fail = 0
    status_msg = await message.answer(f"📤 Yuborilmoqda... 0/{len(users)}")
    for i, user in enumerate(users):
        try:
            await message.copy_to(user['id'])
            success += 1
        except Exception:
            fail += 1
        if (i + 1) % 20 == 0:
            try:
                await status_msg.edit_text(f"📤 {i+1}/{len(users)}")
            except Exception:
                pass
    await status_msg.edit_text(f"✅ <b>Yuborildi!</b>\n✅ {success}\n❌ {fail}", parse_mode="HTML")


@router.callback_query(F.data == "broadcast_forward")
async def broadcast_forward_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(S.broadcast_fwd)
    await call.message.edit_text("↩️ Forward qilmoqchi bo'lgan habarni yuboring:", reply_markup=back_kb("admin_broadcast"))


@router.message(S.broadcast_fwd)
async def broadcast_forward_send(message: Message, state: FSMContext, bot: Bot):
    if not await is_admin(message.from_user.id): return
    await state.clear()
    users = await get_all_users()
    success = fail = 0
    status_msg = await message.answer(f"📤 Forward yuborilmoqda... 0/{len(users)}")
    for i, user in enumerate(users):
        try:
            await bot.forward_message(chat_id=user['id'], from_chat_id=message.chat.id, message_id=message.message_id)
            success += 1
        except Exception:
            fail += 1
        if (i + 1) % 20 == 0:
            try:
                await status_msg.edit_text(f"📤 {i+1}/{len(users)}")
            except Exception:
                pass
    await status_msg.edit_text(f"✅ <b>Forward yuborildi!</b>\n✅ {success}\n❌ {fail}", parse_mode="HTML")


# ── Settings ──────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "admin_settings")
async def admin_settings_menu(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    can_share = await get_can_share()
    share_status = "✅ Yoqiq" if can_share else "❌ O'chiq"
    await call.message.edit_text(
        f"⚙️ <b>Sozlamalar</b>\n\n🔐 Habar ulashish: {share_status}",
        reply_markup=admin_settings_kb(can_share), parse_mode="HTML"
    )


@router.callback_query(F.data == "toggle_share")
async def toggle_share(call: CallbackQuery):
    if not await is_admin(call.from_user.id): return
    current = await get_can_share()
    await set_can_share(0 if current else 1)
    await call.answer("✅ O'zgartirildi!")
    await admin_settings_menu(call)


# ── Kino Kanali ───────────────────────────────────────────────────────────────
@router.callback_query(F.data == "movie_channel_set")
async def movie_channel_set(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    from database.db import get_movie_channel
    current = await get_movie_channel() or "Belgilanmagan"
    await state.set_state(S.movie_channel_input)
    await call.message.edit_text(
        f"📺 <b>Kino Kanali</b>\n\n"
        f"Hozirgi: <code>{current}</code>\n\n"
        f"Yangi kanal ID sini kiriting:\n"
        f"Misol: <code>-1001234567890</code>\n\n"
        f"⚠️ Botni kanalga <b>admin</b> qilib qo'shing!",
        reply_markup=back_kb("admin_channels"),
        parse_mode="HTML"
    )


@router.message(S.movie_channel_input)
async def movie_channel_save(message: Message, state: FSMContext, bot: Bot):
    if not await is_admin(message.from_user.id): return
    await state.clear()
    channel_id = message.text.strip()
    try:
        chat = await bot.get_chat(channel_id)
        from database.db import set_movie_channel
        await set_movie_channel(channel_id)
        await message.answer(
            f"✅ Kino kanali saqlandi!\n📺 <b>{chat.title}</b>",
            parse_mode="HTML",
            reply_markup=admin_channels_kb()
        )
    except Exception:
        await message.answer(
            "❌ Kanal topilmadi! ID to'g'riligini va botni admin qilganingizni tekshiring.",
            reply_markup=admin_channels_kb()
        )
