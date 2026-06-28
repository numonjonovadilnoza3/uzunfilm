from aiogram import Router, F, Bot
from aiogram.types import ChatJoinRequest, CallbackQuery

from keyboards.keyboards import subscribe_kb
from utils.subscription import check_subscription
from database.db import save_join_request, get_socials

router = Router()


@router.chat_join_request()
async def handle_join_request(update: ChatJoinRequest, bot: Bot):
    await save_join_request(update.from_user.id, str(update.chat.id))


@router.callback_query(F.data == "check_sub")
async def recheck_subscription(call: CallbackQuery, bot: Bot):
    not_subbed = await check_subscription(bot, call.from_user.id)
    if not_subbed:
        socials = await get_socials()
        await call.answer("❌ Hali ham barcha kanallarga a'zo bo'lmadingiz!", show_alert=True)
        try:
            await call.message.edit_reply_markup(reply_markup=subscribe_kb(not_subbed, socials))
        except Exception:
            pass
        return
    await call.answer("✅ Obuna tasdiqlandi!")
    from handlers.start import send_main_menu
    await send_main_menu(call, call.from_user.first_name)
