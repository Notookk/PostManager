from sys import prefix

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message, MessageEntity
from bson import ObjectId

from ..aesthetics import send_quoted, sty
from ..database import db
from ..keyboards import (
    action_kb,
    btn,
    channels_list_kb,
    main_menu,
    saved_kb,
    scheduled_kb,
)
from ..poster import send_post
from ..states import PostFSM
from ..utils import fmt_dt, safe_edit, utf16_len

router = Router()

WELCOME_BODY = (
    "ʜᴇʏ ʙᴧʙʏ ✦\n"
    "ʏᴏᴜʀ ᴠɪʙᴇs ꜱєєм ꜱσ ғɪηє ᴛσᴅᴧʏ ~ ʀєᴧᴅʏ ᴛσ ᴄʀєᴧᴛє "
    "ꜱσмєᴛʜɪηɢ ᴀєꜱᴛʜєᴛɪᴄ?\n\n"
    "⊚ ᴛʜɪꜱ ɪꜱ ˹ ᴘᴏꜱᴛ ⋊ ᴍᴧᴋєʀ ˼\n"
    "➻ ᴍᴧᴋє • ʀєυꜱє • ᴘυʙʟɪꜱʜ — ʙєᴧυᴛɪғυʟʟʏ ғσʀмᴧᴛᴛєᴅ ᴘσꜱᴛꜱ ᴛσ ʏᴏυʀ ᴄʜᴧηηєʟ\n"
    "➻ ʙσʟᴅ • ɪᴛᴧʟɪᴄ • ʟɪηᴋꜱ • ꜱᴘσɪʟєʀꜱ • ϙυσᴛєꜱ • ᴘʀємɪυм ємσᴊɪꜱ\n"
    "➻ ᴄσʟσʀєᴅ ʙυᴛᴛσηꜱ • ɪηꜱᴛᴧηᴛ σʀ ꜱᴄʜєᴅυʟєᴅ ᴘυʙʟɪꜱʜ\n\n"
)


def welcome_text(user):
    name = (user.first_name or user.username or "").strip()
    sig = sty(name) if name else "ꜱᴛʀᴧηɢєʀ"
    text = f"{sig} | 🇲🇫\n" + WELCOME_BODY
    link = MessageEntity(
        type="text_link",
        offset=0,
        length=utf16_len(sig),
        url=f"tg://user?id={user.id}",
    )
    return text, link


@router.message(CommandStart())
async def cmd_start(msg: Message, state: FSMContext):
    if await state.get_state() is not None:
        await msg.answer(
            sty("⏳ ʏᴏυ'ʀє ɪη ᴛʜє ᴍɪᴅᴅʟє σғ ᴄʀєᴧᴛɪηɢ ᴀ ᴘσꜱᴛ.\n")
            + "Use /cancel"
            + sty(" σʀ ❌ ᴄᴧηᴄєʟ ᴛσ ᴀʙσʀᴛ ɪᴛ ғɪʀꜱᴛ.")
        )
        return
    await db.upsert_user(msg.from_user)
    text, link = welcome_text(msg.from_user)
    await send_quoted(msg, text, main_menu(), extra_entities=[link])


@router.callback_query(F.data == "menu:home")
async def go_home(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    text, link = welcome_text(cb.from_user)
    await send_quoted(cb.message, text, main_menu(), extra_entities=[link])


@router.message(Command("cancel"))
async def cancel_cmd(msg: Message, state: FSMContext):
    await state.clear()
    await db.clear_draft(msg.from_user.id)
    await msg.answer(sty("❌ ᴄᴧηᴄєʟʟєᴅ. ᴍєηυ:"), reply_markup=main_menu())


@router.callback_query(F.data == "cancel")
async def cancel_cb(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await db.clear_draft(cb.from_user.id)
    await safe_edit(cb.message, sty("❌ ᴄᴧηᴄєʟʟєᴅ. ᴍєηυ:"), main_menu())


@router.callback_query(F.data == "menu:channels")
async def my_channels(cb: CallbackQuery):
    chans = await db.list_channels(cb.from_user.id)
    if not chans:
        text = sty(
            "📡 ησ ᴄʜᴧηηєʟꜱ ᴄσηηєᴄᴛєᴅ ʏєᴛ.\n\n"
            "ᴧᴅᴅ мє ᴀꜱ ᴀᴅмɪη ɪη ʏᴏυʀ ᴄʜᴧηηєʟ, ᴛʜєη ᴛᴧᴘ ʙєʟσᴡ."
        )
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [btn(sty("➕ ᴄσηηєᴄᴛ ᴄʜᴧηηєʟ"), "menu:connect"), btn(sty("🏠 ᴍєηυ"), "menu:home")],
            ]
        )
        await safe_edit(cb.message, text, kb)
        return
    lines = "\n".join(f"• {c['title']}" for c in chans)
    await safe_edit(
        cb.message,
        sty(f"📡 ʏᴏυʀ ᴄσηηєᴄᴛєᴅ ᴄʜᴧηηєʟꜱ:\n{lines}\n\nᴛᴧᴘ 🗑 ᴛσ ʀємσᴠє σηє."),
        channels_list_kb(chans),
    )


@router.callback_query(F.data.startswith("del:"))
async def del_channel(cb: CallbackQuery):
    try:
        cid = int(cb.data.split(":", 1)[1])
    except ValueError:
        return
    await db.remove_channel(cb.from_user.id, cid)
    chans = await db.list_channels(cb.from_user.id)
    if chans:
        lines = "\n".join(f"• {c['title']}" for c in chans)
        await safe_edit(
            cb.message,
            sty(f"📡 ʏᴏυʀ ᴄσηηєᴄᴛєᴅ ᴄʜᴧηηєʟꜱ:\n{lines}\n\nᴛᴧᴘ 🗑 ᴛσ ʀємσᴠє σηє."),
            channels_list_kb(chans),
        )
    else:
        await safe_edit(
            cb.message,
            sty("✅ ᴄʜᴧηηєʟ ʀємσᴠєᴅ.\n\nησ ᴄʜᴧηηєʟꜱ ʟєғᴛ. ᴧᴅᴅ мє ᴀꜱ ᴀᴅмɪη ᴀηᴅ ᴄσηηєᴄᴛ ɪᴛ."),
            main_menu(),
        )


@router.callback_query(F.data == "menu:scheduled")
async def list_scheduled(cb: CallbackQuery):
    items = await db.user_scheduled(cb.from_user.id)
    if not items:
        await safe_edit(cb.message, sty("🗓 ησ ꜱᴄʜєᴅυʟєᴅ ᴘσꜱᴛꜱ."), main_menu())
        return
    lines = []
    for it in items:
        icon = {"pending": "🕐", "sent": "✅", "failed": "❌"}.get(it["status"], "•")
        lines.append(f"{icon} {fmt_dt(it['send_at'])} • {it['media_type']} • {it['status']}")
    text = sty("🗓 ꜱᴄʜєᴅυʟєᴅ ᴘσꜱᴛꜱ:\n\n") + "\n".join(lines) + sty("\n\nᴛᴧᴘ ❌ ᴛσ ᴄᴧηᴄєʟ ᴀ ᴘєηᴅɪηɢ ᴘσꜱᴛ.")
    await safe_edit(cb.message, text, scheduled_kb(items))


@router.callback_query(F.data.startswith("csched:"))
async def cancel_scheduled(cb: CallbackQuery):
    try:
        oid = ObjectId(cb.data.split(":", 1)[1])
    except Exception:
        return
    await db.cancel_scheduled(oid)
    await list_scheduled(cb)


# ---------- saved posts ----------


@router.callback_query(F.data == "menu:saved")
async def saved_posts(cb: CallbackQuery):
    items = await db.list_saved_posts(cb.from_user.id)
    if not items:
        await safe_edit(
            cb.message,
            sty("💾 ησ ꜱᴧᴠєᴅ ᴘσꜱᴛꜱ ʏєᴛ.\n\nᴄʀєᴧᴛє ᴀ ᴘσꜱᴛ — ɪᴛ ɢєᴛꜱ ꜱᴧᴠєᴅ ᴡɪᴛʜ ᴀ ηᴧмє."),
            main_menu(),
        )
        return
    lines = "\n".join(f"• {it['name']}" for it in items)
    await safe_edit(cb.message, sty("💾 ꜱᴧᴠєᴅ ᴘσꜱᴛꜱ:\n") + lines, saved_kb(items))


@router.callback_query(F.data.startswith("dsp:"))
async def del_saved_post(cb: CallbackQuery):
    try:
        oid = ObjectId(cb.data.split(":", 1)[1])
    except Exception:
        return
    post = await db.get_saved_post(oid)
    if not post or post.get("user_id") != cb.from_user.id:
        await cb.answer(sty("⚠️ ᴘσꜱᴛ ησᴛ ғσυηᴅ."))
        return
    await db.delete_saved_post(oid)
    await cb.answer(sty("🗑 ᴘσꜱᴛ ᴅєʟєᴛєᴅ."))
    await saved_posts(cb)


@router.callback_query(F.data.startswith("sp:"))
async def use_saved_post(cb: CallbackQuery, state: FSMContext):
    try:
        oid = ObjectId(cb.data.split(":", 1)[1])
    except Exception:
        return
    post = await db.get_saved_post(oid)
    if not post or post.get("user_id") != cb.from_user.id:
        await cb.answer(sty("⚠️ ᴘσꜱᴛ ησᴛ ғσυηᴅ."))
        return
    draft = {
        "_id": cb.from_user.id,
        "media": post["media"],
        "caption_parts": post.get("caption_parts") or [],
        "caption": post.get("caption", ""),
        "buttons": post.get("buttons") or [],
    }
    await db.save_draft(cb.from_user.id, draft)
    await state.set_state(PostFSM.action)
    try:
        await send_post(
            cb.bot,
            cb.from_user.id,
            draft["media"]["type"],
            draft["media"]["file_id"],
            draft["caption_parts"],
            draft["buttons"],
            spoiler=draft["media"].get("spoiler", False),
        )
    except Exception:
        pass
    await cb.message.edit_text(
        sty("📥 ᴘσꜱᴛ") + f" “{post['name']}” " + sty("ʟσᴧᴅєᴅ — ꜱєηᴛ ᴀʙσᴠє єxᴧᴄᴛʟʏ ᴀꜱ ꜱᴧᴠєᴅ.\n\n🚀 ᴡʜᴧᴛ ηєxᴛ?"),
        reply_markup=action_kb(),
    )
