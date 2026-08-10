import logging

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from .utils import BTN_STYLE, parts_to_entities

log = logging.getLogger(__name__)


def build_reply_markup(buttons, fancy=True):
    if not buttons:
        return None
    rows = []
    for b in buttons:
        text = f"{b['emoji']} {b['name']}"
        kw = {"text": text, "url": b["url"]}
        if fancy:
            style = BTN_STYLE.get(b.get("color"))
            if style:
                kw["style"] = style
            if b.get("emoji_id"):
                # premium (custom) emoji renders as the button icon
                kw["text"] = b["name"]
                kw["icon_custom_emoji_id"] = b["emoji_id"]
        rows.append([InlineKeyboardButton(**kw)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def send_post(bot, chat_id, media_type, file_id, caption_parts, buttons, spoiler=False):
    """Send a post. Returns (message, downgraded).

    Premium (custom) emoji is preserved as much as Telegram allows: retries
    step by step — (full caption, fancy buttons) -> (full caption, plain
    buttons) -> (caption without custom emoji, fancy buttons) -> (cleaned,
    plain). downgraded=True means some premium emoji had to be replaced.
    """
    caption, entities = parts_to_entities(caption_parts)
    caption = caption or None
    cleaned = [e for e in entities if e.type != "custom_emoji"]

    has_premium = any(e.type == "custom_emoji" for e in entities) or any(
        b.get("emoji_id") for b in (buttons or [])
    )
    if has_premium:
        combos = [
            (entities, True, False),
            (entities, False, True),
            (cleaned or None, True, True),
            (cleaned or None, False, True),
        ]
    else:
        combos = [(entities, True, False)]

    last_err = None
    for ents, fancy, downgraded in combos:
        try:
            sent = await _send(
                bot, chat_id, media_type, file_id, caption, ents,
                build_reply_markup(buttons, fancy=fancy), spoiler,
            )
            if downgraded:
                log.info(
                    "post to %s succeeded with premium emoji downgraded (fancy=%s, cleaned=%s)",
                    chat_id, fancy, ents is not entities,
                )
            return sent, downgraded
        except TelegramBadRequest as e:
            last_err = e
            log.info(
                "send attempt failed (chat=%s fancy=%s cleaned=%s): %s",
                chat_id, fancy, ents is not entities, e,
            )
    raise last_err


async def _send(bot, chat_id, media_type, file_id, caption, entities, kb, spoiler):
    kw = {"caption_entities": entities or None, "reply_markup": kb}
    if media_type == "photo":
        return await bot.send_photo(chat_id, file_id, caption=caption, has_spoiler=spoiler, **kw)
    if media_type == "video":
        return await bot.send_video(chat_id, file_id, caption=caption, has_spoiler=spoiler, **kw)
    if media_type == "animation":
        return await bot.send_animation(chat_id, file_id, caption=caption, has_spoiler=spoiler, **kw)
    if media_type == "document":
        return await bot.send_document(chat_id, file_id, caption=caption, **kw)
    return await bot.send_message(chat_id, caption or "", entities=entities or None, reply_markup=kb)
