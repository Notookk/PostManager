from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from ..aesthetics import send_quoted, sty
from ..database import db
from ..keyboards import (
    action_kb,
    btn,
    buttons_menu_kb,
    cancel_kb,
    caption_menu_kb,
    channel_select_kb,
    confirm_kb,
    main_menu,
)
from ..poster import send_post
from ..states import PostFSM
from ..utils import (
    COLOR_EMOJI,
    fmt_dt,
    parse_time,
    parts_to_caption,
    parts_to_html,
    send_with_fallback,
)

router = Router()


async def show_confirm(target, state, user_id, bot):
    await state.set_state(PostFSM.confirm)
    draft = await db.get_draft(user_id)
    data = await state.get_data()
    channel = await db.get_channel(data.get("target"))
    buttons = draft.get("buttons") or []

    preview_caption = draft.get("caption_parts") or []
    try:
        await send_post(
            bot,
            user_id,
            draft["media"]["type"],
            draft["media"]["file_id"],
            preview_caption,
            buttons,
            spoiler=draft["media"].get("spoiler", False),
        )
    except Exception:
        pass
    btn_lines = (
        "\n".join(
            f"{COLOR_EMOJI[b['color']]} {b['emoji']} {b['name']} → {b['url']}"
            for b in buttons
        )
        if buttons
        else sty("(ησηє)")
    )
    parts = [
        sty("📋 ᴘσꜱᴛ ꜱυᴍᴍᴧʀʏ"),
        sty("📤 ᴛʏᴘє: ") + draft["media"]["type"],
        sty("📡 ᴄʜᴧηηєʟ: ") + (channel["title"] if channel else "unknown"),
    ]
    if data.get("scheduled"):
        parts.append(sty("🕐 ꜱᴄʜєᴅυʟєᴅ: ") + fmt_dt(data["send_at"]))
    else:
        parts.append(sty("🕐 ꜱєηᴅ: ɪᴍмєᴅɪᴧᴛєʟʏ"))
    if draft["media"].get("spoiler"):
        parts.append(sty("🔒 ᴍєᴅɪᴧ ꜱᴘσɪʟєʀ: ʏєꜱ"))
    parts.append(sty("🔘 ʙυᴛᴛσηꜱ:\n") + btn_lines)
    parts.append(sty("💬 ᴄᴧᴘᴛɪση:\n") + (parts_to_caption(preview_caption) or sty("(ησηє)")))
    parts.append(sty("\nᴄσηғɪʀм ᴛσ ᴘυʙʟɪꜱʜ."))

    kb = confirm_kb(bool(data.get("scheduled")))
    await send_quoted(target, "\n".join(parts), kb)


async def go_channel_step(cb: CallbackQuery, state: FSMContext):
    chans = await db.list_channels(cb.from_user.id)
    if not chans:
        await state.set_state(PostFSM.action)
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [btn("➕ Connect Channel", "menu:connect")],
                [btn("❌ Cancel", "cancel")],
            ]
        )
        await cb.message.edit_text(
            sty("⚠️ ησ ᴄʜᴧηηєʟꜱ ᴄσηηєᴄᴛєᴅ ʏєᴛ. ᴄσηηєᴄᴛ σηє ғɪʀꜱᴛ."), reply_markup=kb
        )
        return
    if len(chans) == 1:
        await state.update_data(target=chans[0]["_id"])
        await show_confirm(cb.message, state, cb.from_user.id, cb.bot)
        return
    await state.set_state(PostFSM.channel)
    await cb.message.edit_text(
        sty("📡 ꜱєʟєᴄᴛ ᴛʜє ᴄʜᴧηηєʟ ᴛσ ᴘσꜱᴛ ᴛσ:"), reply_markup=channel_select_kb(chans)
    )


async def go_channel_step_msg(msg: Message, state: FSMContext):
    chans = await db.list_channels(msg.from_user.id)
    if not chans:
        await state.set_state(PostFSM.action)
        await msg.answer(
            sty("⚠️ ησ ᴄʜᴧηηєʟꜱ ᴄσηηєᴄᴛєᴅ ʏєᴛ. ᴄσηηєᴄᴛ σηє ғɪʀꜱᴛ."), reply_markup=main_menu()
        )
        return
    if len(chans) == 1:
        await state.update_data(target=chans[0]["_id"])
        await show_confirm(msg, state, msg.from_user.id, msg.bot)
        return
    await state.set_state(PostFSM.channel)
    await msg.answer(
        sty("📡 ꜱєʟєᴄᴛ ᴛʜє ᴄʜᴧηηєʟ ᴛσ ᴘσꜱᴛ ᴛσ:"), reply_markup=channel_select_kb(chans)
    )


# ---------- action menu ----------


@router.callback_query(PostFSM.action, F.data == "act:now")
async def act_now(cb: CallbackQuery, state: FSMContext):
    await state.update_data(scheduled=False, send_at=None)
    await go_channel_step(cb, state)


@router.callback_query(PostFSM.action, F.data == "act:schedule")
async def act_schedule(cb: CallbackQuery, state: FSMContext):
    await state.update_data(scheduled=True)
    await state.set_state(PostFSM.schedule_time)
    await cb.message.edit_text(
        sty("🕐 ᴡʜєη ꜱʜσυʟᴅ ᴛʜє ᴘσꜱᴛ ʙє ꜱєηᴛ?\n\n")
        + sty("ғσʀмᴧᴛꜱ:\n")
        + sty("• 2026-08-10 18:30\n• 18:30 (ᴛσᴅᴧʏ, σʀ ᴛσмσʀʀσᴡ ɪғ ᴘᴧꜱᴛ)\n")
        + sty("• ɪη 2 ʜσυʀꜱ / ɪη 30 мɪη / ɪη 1 ᴅᴧʏ"),
        reply_markup=cancel_kb(),
    )


@router.message(PostFSM.schedule_time, F.text)
async def schedule_time(msg: Message, state: FSMContext):
    dt = parse_time(msg.text)
    if dt is None:
        await msg.answer(
            sty("⚠️ ᴄσυʟᴅη'ᴛ ᴘᴧʀꜱє ᴛʜᴧᴛ ᴛɪмє. єxᴧмᴘʟєꜱ:\n")
            + sty("• 2026-08-10 18:30\n• 18:30\n• ɪη 2 ʜσυʀꜱ\n• ɪη 30 мɪη")
        )
        return
    await state.update_data(send_at=dt)
    await go_channel_step_msg(msg, state)


@router.message(PostFSM.schedule_time)
async def schedule_time_non_text(msg: Message):
    await msg.answer(
        sty("ꜱєηᴅ ᴛʜє ᴛɪмє ᴀꜱ ᴛєxᴛ (є.ɢ. 18:30, 2026-08-10 18:30, ɪη 2 ʜσυʀꜱ).")
    )


@router.callback_query(PostFSM.action, F.data == "act:edit_caption")
async def act_edit_caption(cb: CallbackQuery, state: FSMContext):
    await state.set_state(PostFSM.caption_menu)
    draft = await db.get_draft(cb.from_user.id)
    parts = draft.get("caption_parts") or []
    text_html = (
        sty(
            "✏️ ᴄᴧᴘᴛɪση — ꜱєηᴅ ʏᴏυʀ ᴛєxᴛ ᴡɪᴛʜ ᴀηʏ ғσʀмᴧᴛᴛɪηɢ ᴀηᴅ ɪᴛ "
            "ᴡɪʟʟ ʙє ᴄᴧᴘᴛυʀєᴅ єxᴧᴄᴛʟʏ.\n\n"
        )
        + f"ᴄυʀʀєηᴛ ᴄᴧᴘᴛɪση:\n{parts_to_html(parts) or '(empty)'}"
    )
    text_plain = (
        sty(
            "✏️ ᴄᴧᴘᴛɪση — ꜱєηᴅ ʏᴏυʀ ᴛєxᴛ ᴡɪᴛʜ ᴀηʏ ғσʀмᴧᴛᴛɪηɢ ᴀηᴅ ɪᴛ "
            "ᴡɪʟʟ ʙє ᴄᴧᴘᴛυʀєᴅ єxᴧᴄᴛʟʏ.\n\n"
        )
        + f"ᴄυʀʀєηᴛ ᴄᴧᴘᴛɪση:\n{parts_to_caption(parts) or '(empty)'}"
    )
    await send_with_fallback(cb.message, text_html, text_plain, caption_menu_kb())


@router.callback_query(PostFSM.action, F.data == "act:preview")
async def act_preview(cb: CallbackQuery, state: FSMContext):
    await send_preview(cb, cb.from_user.id)


@router.callback_query(PostFSM.confirm, F.data == "confirm:preview")
async def confirm_preview(cb: CallbackQuery, state: FSMContext):
    await send_preview(cb, cb.from_user.id)


async def send_preview(cb, user_id):
    draft = await db.get_draft(user_id)
    if not draft.get("media"):
        await cb.answer(sty("⚠️ ησ ᴘσꜱᴛ ʏєᴛ."))
        return
    try:
        await send_post(
            cb.bot,
            user_id,
            draft["media"]["type"],
            draft["media"]["file_id"],
            draft.get("caption_parts") or [],
            draft.get("buttons") or [],
            spoiler=draft["media"].get("spoiler", False),
        )
        await cb.answer(sty("👁 ᴘʀєᴠɪєᴡ ꜱєηᴛ ᴀʙσᴠє — єxᴧᴄᴛʟʏ ʜσᴡ ɪᴛ ᴡɪʟʟ ʙє ᴘσꜱᴛєᴅ."))
    except Exception as e:
        await cb.answer(sty("❌ ᴘʀєᴠɪєᴡ ғᴧɪʟєᴅ: ") + f"{e}")


@router.callback_query(PostFSM.action, F.data == "act:edit_buttons")
async def act_edit_buttons(cb: CallbackQuery, state: FSMContext):
    await state.set_state(PostFSM.buttons_menu)
    draft = await db.get_draft(cb.from_user.id)
    buttons = draft.get("buttons") or []
    lines = (
        "\n".join(
            f"{COLOR_EMOJI[b['color']]} {b['emoji']} {b['name']} → {b['url']}"
            for b in buttons
        )
        if buttons
        else sty("(ησηє)")
    )
    await cb.message.edit_text(
        sty("🔘 ʙυᴛᴛσηꜱ\n\nᴄυʀʀєηᴛ ʙυᴛᴛσηꜱ:\n") + lines, reply_markup=buttons_menu_kb()
    )


# ---------- channel select ----------


@router.callback_query(PostFSM.channel, F.data.startswith("ch:"))
async def channel_selected(cb: CallbackQuery, state: FSMContext):
    try:
        cid = int(cb.data.split(":", 1)[1])
    except ValueError:
        return
    await state.update_data(target=cid)
    await show_confirm(cb.message, state, cb.from_user.id, cb.bot)


# ---------- confirm ----------


@router.callback_query(PostFSM.confirm, F.data == "confirm:back")
async def confirm_back(cb: CallbackQuery, state: FSMContext):
    await state.set_state(PostFSM.action)
    await cb.message.edit_text(sty("🚀 ᴡʜᴧᴛ ηєxᴛ?"), reply_markup=action_kb())


@router.callback_query(PostFSM.confirm, F.data == "confirm:yes")
async def confirm_yes(cb: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    draft = await db.get_draft(cb.from_user.id)
    user_id = cb.from_user.id
    channel = await db.get_channel(data.get("target"))
    if channel is None:
        await cb.message.answer(sty("⚠️ ᴛʜᴧᴛ ᴄʜᴧηηєʟ ɪꜱ ησ ʟσηɢєʀ ᴄσηηєᴄᴛєᴅ. ᴄσηηєᴄᴛ ɪᴛ ᴀɢᴧɪη."))
        await state.clear()
        await db.clear_draft(user_id)
        return

    try:
        if data.get("scheduled"):
            send_at = data.get("send_at")
            await db.add_scheduled(user_id, channel["_id"], draft, send_at)
            await state.clear()
            await db.clear_draft(user_id)
            await cb.message.answer(
                sty("🕐 ᴘσꜱᴛ ꜱᴄʜєᴅυʟєᴅ ғσʀ") + f" {fmt_dt(send_at)}.\n\n" + sty("ʏᴏυ ᴄᴧη ꜱєє ɪᴛ υηᴅєʀ ꜱᴄʜєᴅυʟєᴅ ᴘσꜱᴛꜱ."),
                reply_markup=main_menu(),
            )
        else:
            _, downgraded = await send_post(
                cb.bot,
                channel["_id"],
                draft["media"]["type"],
                draft["media"]["file_id"],
                draft.get("caption_parts") or [],
                draft.get("buttons") or [],
                spoiler=draft["media"].get("spoiler", False),
            )
            note = (
                sty(
                    "\n\nℹ️ ᴛєʟєɢʀᴧм ᴅσєꜱη'ᴛ ᴀʟʟσᴡ ᴘʀємɪυм ємσᴊɪ ɪη ᴄʜᴧηηєʟ "
                    "ᴘσꜱᴛꜱ — ᴛʜєʏ ᴡєʀє ꜱєηᴛ ᴀꜱ ησʀмᴧʟ ємσᴊɪ ɪηꜱᴛєᴧᴅ."
                )
                if downgraded
                else ""
            )
            await state.clear()
            await db.clear_draft(user_id)
            await cb.message.answer(
                sty("✅ ᴘσꜱᴛ ᴘυʙʟɪꜱʜєᴅ!") + note, reply_markup=main_menu()
            )
    except Exception as e:
        await state.set_state(PostFSM.action)
        await cb.message.answer(sty("❌ ꜱєηᴅ ғᴧɪʟєᴅ: ") + f"{e}", reply_markup=action_kb())
