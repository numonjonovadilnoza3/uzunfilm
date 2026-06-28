from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart

from database.db import get_or_create_user
from keyboards.keyboards import main_menu_kb, subscribe_kb
from utils.subscription import check_subscription
from database.db import get_socials

router = Router()


async def send_main_menu(target, name: str):
    text = f"👋 Xush kelibsiz, <b>{name}</b>!\n\n📌 Tarif tanlang:"
    if isinstance(target, Message):
        await target.answer(text, reply_markup=main_menu_kb(), parse_mode="HTML")
    else:
        try:
            await target.message.edit_text(text, reply_markup=main_menu_kb(), parse_mode="HTML")
        except Exception:
            await target.message.answer(text, reply_markup=main_menu_kb(), parse_mode="HTML")


@router.message(CommandStart())
async def cmd_start(message: Message, bot: Bot):
    user = message.from_user
    await get_or_create_user(user.id, user.username or "", user.full_name)
    await send_main_menu(message, user.first_name)


@router.callback_query(F.data == "check_sub")
async def check_sub_callback(call: CallbackQuery, bot: Bot):
    not_subbed = await check_subscription(bot, call.from_user.id)
    if not_subbed:
        socials = await get_socials()
        await call.answer("❌ Hali ham obuna bo'lmadingiz!", show_alert=True)
        try:
            await call.message.edit_reply_markup(reply_markup=subscribe_kb(not_subbed, socials))
        except Exception:
            pass
        return
    await call.answer("✅ Obuna tasdiqlandi!")
    await send_main_menu(call, call.from_user.first_name)


@router.callback_query(F.data == "back_main")
async def back_main(call: CallbackQuery):
    await send_main_menu(call, call.from_user.first_name)
