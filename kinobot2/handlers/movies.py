from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.db import get_movie, get_today_views, add_view, is_premium, get_socials, get_movie_channel
from utils.subscription import check_subscription
from keyboards.keyboards import subscribe_kb
from config import FREE_DAILY_LIMIT

router = Router()


class MovieStates(StatesGroup):
    waiting_code = State()


@router.callback_query(F.data == "tariff_free")
async def free_tariff_menu(call: CallbackQuery, state: FSMContext, bot: Bot):
    not_subbed = await check_subscription(bot, call.from_user.id)
    if not_subbed:
        socials = await get_socials()
        await call.message.edit_text(
            "⚠️ Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling:",
            reply_markup=subscribe_kb(not_subbed, socials),
            parse_mode="HTML"
        )
        return
    await state.set_state(MovieStates.waiting_code)
    await call.message.edit_text("🎬 Kino kodini yuboring:", parse_mode="HTML")


@router.message(MovieStates.waiting_code)
async def process_movie_code(message: Message, state: FSMContext, bot: Bot):
    code = message.text.strip()

    not_subbed = await check_subscription(bot, message.from_user.id)
    if not_subbed:
        await state.clear()
        socials = await get_socials()
        await message.answer(
            "⚠️ Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling:",
            reply_markup=subscribe_kb(not_subbed, socials),
            parse_mode="HTML"
        )
        return

    prem = await is_premium(message.from_user.id)

    if not prem:
        today_views = await get_today_views(message.from_user.id)
        if today_views >= FREE_DAILY_LIMIT:
            kb = InlineKeyboardBuilder()
            kb.button(text="👑 Premium Olish", callback_data="buy_premium")
            kb.button(text="🔙 Bosh menu", callback_data="back_main")
            kb.adjust(1)
            await state.clear()
            await message.answer(
                "🎁 Bugungi kinolar tugadi! Ertaga yangi kinolar sizni kutadi.\n\n"
                "👑 <b>Premium</b> bilan cheksiz tomosha qiling!",
                reply_markup=kb.as_markup(),
                parse_mode="HTML"
            )
            return

    movie = await get_movie(code)
    if not movie:
        await message.answer("❌ Kino topilmadi! Kodni tekshiring.")
        return

    await add_view(message.from_user.id, code)

    caption = f"🎬 <b>{movie['title']}</b>"
    if movie['description']:
        caption += f"\n\n📝 {movie['description']}"

    try:
        await bot.send_video(
            chat_id=message.chat.id,
            video=movie['file_id'],
            caption=caption,
            parse_mode="HTML",
            protect_content=True
        )
    except Exception:
        try:
            await bot.send_document(
                chat_id=message.chat.id,
                document=movie['file_id'],
                caption=caption,
                parse_mode="HTML",
                protect_content=True
            )
        except Exception:
            await message.answer("❌ Kino yuborishda xatolik yuz berdi.")
