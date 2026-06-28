from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery

from database.db import get_packages, get_package, is_premium, get_setting, create_payment_request, confirm_payment, add_premium, get_payment_request
from keyboards.keyboards import premium_tariff_kb, buy_premium_confirm_kb, payment_sent_kb, admin_confirm_payment_kb, back_kb

router = Router()


@router.callback_query(F.data == "tariff_premium")
@router.callback_query(F.data == "buy_premium")
async def show_premium(call: CallbackQuery):
    packages = await get_packages()
    prem = await is_premium(call.from_user.id)
    status = "✅ Sizda hozirda <b>Premium</b> faol!\n\n" if prem else ""

    if not packages:
        await call.message.edit_text(
            f"{status}⚠️ Hozircha premium paketlar mavjud emas.",
            reply_markup=back_kb("back_main"), parse_mode="HTML"
        )
        return

    text = f"{status}👑 <b>Premium Tariflar</b>\n\n"
    for pkg in packages:
        text += f"💎 <b>{pkg['name']}</b> — {pkg['days']} kun\n"
        text += f"   💰 {pkg['price']:,.0f} so'm\n"
        if pkg['description']:
            text += f"   📝 {pkg['description']}\n"
        text += "\n"

    await call.message.edit_text(text, reply_markup=premium_tariff_kb(packages), parse_mode="HTML")


@router.callback_query(F.data.startswith("buy_pkg:"))
async def buy_package(call: CallbackQuery):
    pkg_id = int(call.data.split(":")[1])
    pkg = await get_package(pkg_id)
    if not pkg:
        await call.answer("❌ Paket topilmadi!", show_alert=True)
        return

    card = await get_setting('card_number') or "Belgilanmagan"
    owner = await get_setting('card_owner') or "Belgilanmagan"

    text = (
        f"💎 <b>{pkg['name']}</b> — {pkg['days']} kun\n"
        f"💰 Narxi: <b>{pkg['price']:,.0f} so'm</b>\n\n"
        f"📋 <b>To'lov ma'lumotlari:</b>\n"
        f"💳 Karta: <code>{card}</code>\n"
        f"👤 Egasi: <b>{owner}</b>\n\n"
        f"⚡ To'lovni amalga oshiring va tasdiqlash tugmasini bosing."
    )
    await call.message.edit_text(text, reply_markup=buy_premium_confirm_kb(pkg_id), parse_mode="HTML")


@router.callback_query(F.data.startswith("confirm_pay:"))
async def confirm_pay(call: CallbackQuery, bot: Bot):
    pkg_id = int(call.data.split(":")[1])
    pkg = await get_package(pkg_id)
    if not pkg:
        await call.answer("❌ Paket topilmadi!", show_alert=True)
        return

    req_id = await create_payment_request(call.from_user.id, pkg_id)

    await call.message.edit_text(
        f"✅ So'rovingiz qabul qilindi!\n\n"
        f"📦 Paket: <b>{pkg['name']}</b>\n"
        f"💰 Summa: <b>{pkg['price']:,.0f} so'm</b>\n\n"
        f"⏳ Admin tasdiqlashini kuting.\n"
        f"🆔 So'rov: <code>#{req_id}</code>",
        reply_markup=payment_sent_kb(req_id), parse_mode="HTML"
    )

    monitor_id = await get_setting('monitor_id')
    if monitor_id:
        try:
            user = call.from_user
            await bot.send_message(
                int(monitor_id),
                f"💳 <b>Yangi Premium So'rovi</b>\n\n"
                f"👤 {user.full_name}\n"
                f"🆔 <code>{user.id}</code>\n"
                f"📦 {pkg['name']} ({pkg['days']} kun)\n"
                f"💰 {pkg['price']:,.0f} so'm\n"
                f"🔢 So'rov: #{req_id}",
                reply_markup=admin_confirm_payment_kb(req_id, user.id),
                parse_mode="HTML"
            )
        except Exception:
            pass


@router.callback_query(F.data.startswith("sent_receipt:"))
async def receipt_sent(call: CallbackQuery):
    await call.answer("✅ Admin tez orada ko'rib chiqadi!", show_alert=True)


@router.callback_query(F.data.startswith("admin_confirm:"))
async def admin_confirm_payment(call: CallbackQuery, bot: Bot):
    parts = call.data.split(":")
    req_id, user_id = int(parts[1]), int(parts[2])
    req = await get_payment_request(req_id)
    if not req:
        await call.answer("❌ Topilmadi!", show_alert=True)
        return
    pkg = await get_package(req['package_id'])
    await add_premium(user_id, pkg['days'], pkg['name'])
    await confirm_payment(req_id)
    await call.message.edit_text(f"✅ Tasdiqlandi! User: {user_id} | Paket: {pkg['name']}", parse_mode="HTML")
    try:
        await bot.send_message(user_id, f"🎉 <b>Premium faollashtirildi!</b>\n\n📦 {pkg['name']} — {pkg['days']} kun\n\nCheksiz kino tomosha qiling! 🎬", parse_mode="HTML")
    except Exception:
        pass
    await call.answer("✅ Premium berildi!")


@router.callback_query(F.data.startswith("admin_reject:"))
async def admin_reject_payment(call: CallbackQuery, bot: Bot):
    parts = call.data.split(":")
    user_id = int(parts[2])
    await call.message.edit_text("❌ To'lov rad etildi.")
    try:
        await bot.send_message(user_id, "❌ To'lovingiz tasdiqlanmadi. To'g'ri miqdor o'tkazganingizni tekshiring.")
    except Exception:
        pass
    await call.answer("❌ Rad etildi.")
