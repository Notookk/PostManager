from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from .aesthetics import sty
from .utils import fmt_dt


def btn(text, cb):
    return InlineKeyboardButton(text=text, callback_data=cb, style=ButtonStyle.SUCCESS)


def main_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [btn(sty("📝 ᴄʀєᴧᴛє ᴘσꜱᴛ"), "menu:create"), btn(sty("🔗 ᴄσηηєᴄᴛ ᴄʜᴧηηєʟ"), "menu:connect")],
            [btn(sty("📡 ᴍʏ ᴄʜᴧηηєʟꜱ"), "menu:channels"), btn(sty("🗓 ꜱᴄʜєᴅυʟєᴅ"), "menu:scheduled")],
            [btn(sty("💾 ꜱᴧᴠєᴅ ᴘσꜱᴛꜱ"), "menu:saved")],
        ]
    )


def cancel_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[btn(sty("❌ ᴄᴧηᴄєʟ"), "cancel")]])


def media_confirm_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [btn(sty("✅ ᴄσηғɪʀм"), "media:ok"), btn(sty("🔄 ʀєꜱєηᴅ"), "media:resend")],
            [btn(sty("❌ ᴄᴧηᴄєʟ"), "cancel")],
        ]
    )


def caption_menu_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [btn(sty("✅ ᴅσηє"), "cap:done"), btn(sty("🗑 ᴄʟєᴧʀ"), "cap:clear")],
            [btn(sty("❌ ᴄᴧηᴄєʟ"), "cancel")],
        ]
    )


def buttons_menu_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [btn(sty("➕ ᴀᴅᴅ ʙυᴛᴛση"), "btn:add"), btn(sty("🗑 ᴄʟєᴧʀ"), "btn:clear")],
            [btn(sty("🔙 ʙᴧᴄᴋ"), "btn:back"), btn(sty("✅ ᴅσηє"), "btn:done")],
            [btn(sty("❌ ᴄᴧηᴄєʟ"), "cancel")],
        ]
    )


def action_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [btn(sty("👁 ᴘʀєᴠɪєᴡ"), "act:preview"), btn(sty("🚀 ꜱєηᴅ ησᴡ"), "act:now")],
            [btn(sty("🕐 ꜱᴄʜєᴅυʟє"), "act:schedule"), btn(sty("✏️ єᴅɪᴛ ᴄᴧᴘᴛɪση"), "act:edit_caption")],
            [btn(sty("🔘 єᴅɪᴛ ʙυᴛᴛσηꜱ"), "act:edit_buttons"), btn(sty("❌ ᴄᴧηᴄєʟ"), "cancel")],
        ]
    )


def channel_select_kb(channels):
    rows = [[btn(sty(f"📡 {c['title']}"), f"ch:{c['_id']}")] for c in channels]
    rows.append([btn(sty("❌ ᴄᴧηᴄєʟ"), "cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_kb(is_scheduled):
    label = sty("🕐 ᴄσηғɪʀм ꜱᴄʜєᴅυʟє") if is_scheduled else sty("🚀 ᴄσηғɪʀм ꜱєηᴅ")
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [btn(label, "confirm:yes")],
            [btn(sty("👁 ᴘʀєᴠɪєᴡ"), "confirm:preview")],
            [btn(sty("🔙 ʙᴧᴄᴋ"), "confirm:back"), btn(sty("❌ ᴄᴧηᴄєʟ"), "cancel")],
        ]
    )


def channels_list_kb(channels):
    rows = [
        [btn(sty(f"📡 {c['title']}"), "noop"), btn("🗑", f"del:{c['_id']}")]
        for c in channels
    ]
    rows.append([btn(sty("➕ ᴄσηηєᴄᴛ ᴄʜᴧηηєʟ"), "menu:connect"), btn(sty("🏠 ᴍєηυ"), "menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def scheduled_kb(items):
    rows = []
    for it in items:
        if it["status"] == "pending":
            rows.append([btn(sty(f"❌ {fmt_dt(it['send_at'])}"), f"csched:{it['_id']}")])
    rows.append([btn(sty("🏠 ᴍєηυ"), "menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def saved_kb(items):
    rows = []
    for it in items:
        name = it["name"]
        rows.append(
            [
                btn(sty(f"💾 {name[:22]}"), f"sp:{it['_id']}"),
                btn("🗑", f"dsp:{it['_id']}"),
            ]
        )
    rows.append([btn(sty("🏠 ᴍєηυ"), "menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
