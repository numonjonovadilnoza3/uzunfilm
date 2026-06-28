from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from database.db import get_channels, has_join_request


async def check_subscription(bot: Bot, user_id: int) -> list:
    """Returns channels user is NOT subscribed to."""
    channels = await get_channels()
    not_subscribed = []
    for ch in channels:
        try:
            member = await bot.get_chat_member(chat_id=ch['channel_id'], user_id=user_id)
            if member.status in ('left', 'kicked', 'banned'):
                if ch['join_type'] == 'request':
                    if not await has_join_request(user_id, ch['channel_id']):
                        not_subscribed.append(ch)
                else:
                    not_subscribed.append(ch)
        except TelegramBadRequest:
            if ch['join_type'] == 'request':
                if not await has_join_request(user_id, ch['channel_id']):
                    not_subscribed.append(ch)
            else:
                not_subscribed.append(ch)
        except Exception:
            pass
    return not_subscribed
