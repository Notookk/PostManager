from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from ..aesthetics import sty
from ..database import db
from ..keyboards import (
    action_kb,
    buttons_menu_kb,
    cancel_kb,
    caption_menu_kb,
    media_confirm_kb,
)
from ..states import PostFSM
from ..utils import (
    COLOR_EMOJI,
    parse_buttons,
    part_from_message,
    parts_to_caption,
    parts_to_html,
    send_with_fallback,
    utf16_len,
)

router = Router()


async def show_caption_menu(target, user_id):
    draft = await db.get_draft(user_id)
    parts = draft.get("caption_parts") or []
    text_html = (
        sty(
            "✏️ ᴄᴧᴘᴛɪση — ꜱєηᴅ ʏᴏυʀ ᴛєxᴛ ᴡɪᴛʜ ᴀηʏ ғσʀмᴧᴛᴛɪηɢ ᴀηᴅ ɪᴛ "
            "ᴡɪʟʟ ʙє ᴄᴧᴘᴛυʀєᴅ єxᴧᴄᴛʟʏ (ʙσʟᴅ, ʟɪηᴋꜱ, ꜱᴘσɪʟєʀꜱ, "
            "ϙυσᴛєꜱ, ᴘʀємɪυм ємσᴊɪꜱ…)\n\n"
        )
        + f"ᴄυʀʀєηᴛ ᴄᴧᴘᴛɪση:\n{parts_to_html(parts) or '(empty)'}"
    )
    text_plain = (
        sty(
            "✏️ ᴄᴧᴘᴛɪση — ꜱєηᴅ ʏᴏυʀ ᴛєxᴛ ᴡɪᴛʜ ᴀηʏ ғσʀмᴧᴛᴛɪηɢ ᴀηᴅ ɪᴛ "
            "ᴡɪʟʟ ʙє ᴄᴧᴘᴛυʀєᴅ єxᴧᴄᴛʟʏ (ʙσʟᴅ, ʟɪηᴋꜱ, ꜱᴘσɪʟєʀꜱ, "
            "ϙυσᴛєꜱ, ᴘʀємɪυм ємσᴊɪꜱ…)\n\n"
        )
        + f"ᴄυʀʀєηᴛ ᴄᴧᴘᴛɪση:\n{parts_to_caption(parts) or '(empty)'}"
    )
    await send_with_fallback(target, text_html, text_plain, caption_menu_kb())


async def show_buttons_menu(target, user_id):
    draft = await db.get_draft(user_id)
    buttons = draft.get("buttons") or []
    lines = (
        "\n".join(
            f"{COLOR_EMOJI[b['color']]} {b['emoji']} {b['name']} → {b['url']}"
            for b in buttons
        )
        if buttons
        else sty("(ησηє)")
    )
    text = (
        sty(
            "🔘 ʙυᴛᴛσηꜱ\n\n"
            "ғσʀмᴧᴛ: (ємσᴊɪ)[ηᴧмє](ʟɪηᴋ)(ᴄσʟσʀ)\n"
            "єxᴧмᴘʟє: (🎉)[Visit](https://example.com)(blue)\n"
            "ᴄσʟσʀꜱ: ʙʟυє, ɢʀєєη, ʀєᴅ (ᴘʀємɪυм ємσᴊɪ ꜱυᴘᴘσʀᴛєᴅ)\n\n"
        )
        + f"ᴄυʀʀєηᴛ ʙυᴛᴛσηꜱ:\n{lines}"
    )
    if isinstance(target, Message):
        await target.answer(text, reply_markup=buttons_menu_kb())
    else:
        await target.edit_text(text, reply_markup=buttons_menu_kb())


async def add_caption_part(user_id, part):
    draft = await db.get_draft(user_id)
    parts = draft.get("caption_parts") or []
    parts.append(part)
    draft["caption_parts"] = parts
    draft["caption"] = parts_to_caption(parts)
    await db.save_draft(user_id, draft)
    return draft


# ---------- start ----------


@router.callback_query(F.data == "menu:create")
async def cmd_create(cb: CallbackQuery, state: FSMContext):
    await state.set_state(PostFSM.media)
    await db.save_draft(
        cb.from_user.id,
        {
            "_id": cb.from_user.id,
            "media": None,
            "caption_parts": [],
            "caption": "",
            "buttons": [],
        },
    )
    await cb.message.edit_text(
        sty("📤 ꜱєηᴅ ᴛʜє ᴍєᴅɪᴧ ғσʀ ʏᴏυʀ ᴘσꜱᴛ (ᴘʜσᴛσ, ᴠɪᴅєσ, ɢɪғ σʀ ᴅσᴄυмєηᴛ)."),
        reply_markup=cancel_kb(),
    )


# ---------- media ----------


@router.message(PostFSM.media, F.photo)
async def got_photo(msg: Message, state: FSMContext):
    await media_received(msg, state, "photo", msg.photo[-1].file_id)


@router.message(PostFSM.media, F.video)
async def got_video(msg: Message, state: FSMContext):
    await media_received(msg, state, "video", msg.video.file_id)


@router.message(PostFSM.media, F.animation)
async def got_animation(msg: Message, state: FSMContext):
    await media_received(msg, state, "animation", msg.animation.file_id)


@router.message(PostFSM.media, F.document)
async def got_document(msg: Message, state: FSMContext):
    await media_received(msg, state, "document", msg.document.file_id)


@router.message(PostFSM.media)
async def media_invalid(msg: Message):
    if msg.text:
        part = part_from_message(msg.text, msg.entities)
        if part:
            await add_caption_part(msg.from_user.id, part)
            await msg.answer(
                sty("✏️ ᴄᴧᴘᴛɪση ᴄᴧᴘᴛυʀєᴅ. ησᴡ ꜱєηᴅ ᴛʜє ᴍєᴅɪᴧ (ᴘʜσᴛσ, ᴠɪᴅєσ, ɢɪғ σʀ ᴅσᴄυмєηᴛ)."),
                reply_markup=cancel_kb(),
            )
            return
    await msg.answer(sty("ꜱєηᴅ ᴀ ᴘʜσᴛσ, ᴠɪᴅєσ, ɢɪғ σʀ ᴅσᴄυмєηᴛ.") + " Or use /cancel" + sty("."))


async def media_received(msg, state, media_type, file_id):
    draft = await db.get_draft(msg.from_user.id)
    draft["media"] = {
        "type": media_type,
        "file_id": file_id,
        "spoiler": bool(getattr(msg, "has_media_spoiler", False)),
    }
    part = part_from_message(msg.caption, msg.caption_entities)
    if part:
        draft["caption_parts"] = [part]
        draft["caption"] = parts_to_caption([part])
    await db.save_draft(msg.from_user.id, draft)
    await state.set_state(PostFSM.confirm_media)

    lines = [sty("📎 ᴍєᴅɪᴧ ʀєᴄєɪᴠєᴅ.")]
    if part:
        lines.append(sty("💬 ᴄᴧᴘᴛɪση ᴄᴧᴘᴛυʀєᴅ:\n") + (part["text"] or sty("(ємᴘᴛʏ)")))
    if draft["media"]["spoiler"]:
        lines.append(sty("🔒 ꜱєηᴛ ᴡɪᴛʜ ꜱᴘσɪʟєʀ — ᴡɪʟʟ ʙє ᴘʀєꜱєʀᴠєᴅ."))
    lines.append(sty("ꜱєηᴅ ᴛʜɪꜱ ᴛσ ᴛʜє ᴄʜᴧηηєʟ?"))
    await msg.answer("\n".join(lines), reply_markup=media_confirm_kb())


@router.callback_query(PostFSM.confirm_media, F.data == "media:ok")
async def media_ok(cb: CallbackQuery, state: FSMContext):
    await state.set_state(PostFSM.caption_menu)
    await show_caption_menu(cb.message, cb.from_user.id)


@router.callback_query(PostFSM.confirm_media, F.data == "media:resend")
async def media_resend(cb: CallbackQuery, state: FSMContext):
    await state.set_state(PostFSM.media)
    await cb.message.edit_text(sty("📤 ꜱєηᴅ ᴛʜє ᴍєᴅɪᴧ ᴀɢᴧɪη."), reply_markup=cancel_kb())


# ---------- caption ----------


@router.message(PostFSM.caption_menu, F.text)
async def append_plain_text(msg: Message, state: FSMContext):
    part = part_from_message(msg.text, msg.entities)
    if part is None:
        return
    draft = await add_caption_part(msg.from_user.id, part)
    text_html = sty("✅ ᴄᴧᴘᴛɪση ᴀᴅᴅєᴅ:\n") + (parts_to_html(draft["caption_parts"]) or sty("(ємᴘᴛʏ)"))
    text_plain = sty("✅ ᴄᴧᴘᴛɪση ᴀᴅᴅєᴅ:\n") + (parts_to_caption(draft["caption_parts"]) or sty("(ємᴘᴛʏ)"))
    await send_with_fallback(msg, text_html, text_plain, caption_menu_kb())


@router.message(PostFSM.caption_menu)
async def caption_non_text(msg: Message):
    await msg.answer(sty("ꜱєηᴅ ᴛʜє ᴄᴧᴘᴛɪση ᴀꜱ ᴛєxᴛ (ғσʀмᴧᴛᴛєᴅ ɪғ ʏᴏυ ʟɪᴋє), σʀ ᴛᴧᴘ ᴅσηє."))


@router.callback_query(PostFSM.caption_menu, F.data == "cap:clear")
async def caption_clear(cb: CallbackQuery, state: FSMContext):
    draft = await db.get_draft(cb.from_user.id)
    draft["caption_parts"] = []
    draft["caption"] = ""
    await db.save_draft(cb.from_user.id, draft)
    await cb.message.edit_text(
        sty("🗑 ᴄᴧᴘᴛɪση ᴄʟєᴧʀєᴅ.\n\nꜱєηᴅ ᴛʜє ηєᴡ ᴄᴧᴘᴛɪση σʀ ᴛᴧᴘ ᴅσηє."),
        reply_markup=caption_menu_kb(),
    )


@router.callback_query(PostFSM.caption_menu, F.data == "cap:done")
async def caption_done(cb: CallbackQuery, state: FSMContext):
    draft = await db.get_draft(cb.from_user.id)
    if utf16_len(parts_to_caption(draft.get("caption_parts"))) > 1024:
        await cb.answer(sty("⚠️ ᴄᴧᴘᴛɪση ɪꜱ σᴠєʀ 1024 ᴄʜᴧʀꜱ — ᴛєʟєɢʀᴧм ᴡɪʟʟ ʀєᴊєᴄᴛ ɪᴛ. ᴛʀɪм ɪᴛ."))
    await state.set_state(PostFSM.buttons_menu)
    await show_buttons_menu(cb.message, cb.from_user.id)


# ---------- buttons ----------


@router.callback_query(PostFSM.buttons_menu, F.data == "btn:add")
async def buttons_add(cb: CallbackQuery, state: FSMContext):
    await state.set_state(PostFSM.button_input)
    await cb.message.edit_text(
        sty("ꜱєηᴅ ʙυᴛᴛση ʟɪηє(ꜱ), σηє ᴘєʀ ʟɪηє:\n(ємσᴊɪ)[ηᴧмє](ʟɪηᴋ)(ᴄσʟσʀ)\n\n")
        + sty("єxᴧмᴘʟє:\n")
        + "(🎉)[Visit Site](https://example.com)(blue)\n"
        + "(🛒)[Buy Now](https://shop.com)(green)",
        reply_markup=cancel_kb(),
    )


@router.message(PostFSM.button_input, F.text)
async def buttons_input(msg: Message, state: FSMContext):
    buttons, errors = parse_buttons(msg.text, msg.entities)
    if errors:
        await msg.answer(sty("⚠️ ғɪx ᴛʜєꜱє ʟɪηєꜱ ᴀηᴅ ꜱєηᴅ ᴀɢᴧɪη:\n\n") + "\n".join(errors))
        return
    draft = await db.get_draft(msg.from_user.id)
    draft["buttons"].extend(buttons)
    await db.save_draft(msg.from_user.id, draft)
    await state.set_state(PostFSM.buttons_menu)
    await show_buttons_menu(msg, msg.from_user.id)


@router.message(PostFSM.button_input)
async def buttons_input_non_text(msg: Message):
    await msg.answer(sty("ꜱєηᴅ ᴛʜє ʙυᴛᴛση ʟɪηє(ꜱ) ᴀꜱ ᴛєxᴛ."))


@router.callback_query(PostFSM.buttons_menu, F.data == "btn:clear")
async def buttons_clear(cb: CallbackQuery, state: FSMContext):
    draft = await db.get_draft(cb.from_user.id)
    draft["buttons"] = []
    await db.save_draft(cb.from_user.id, draft)
    await show_buttons_menu(cb.message, cb.from_user.id)


@router.callback_query(PostFSM.buttons_menu, F.data == "btn:back")
async def buttons_back(cb: CallbackQuery, state: FSMContext):
    await state.set_state(PostFSM.caption_menu)
    await show_caption_menu(cb.message, cb.from_user.id)


@router.callback_query(PostFSM.buttons_menu, F.data == "btn:done")
async def buttons_done(cb: CallbackQuery, state: FSMContext):
    await state.set_state(PostFSM.name)
    await cb.message.edit_text(
        sty("💾 ɢɪᴠє ᴛʜɪꜱ ᴘσꜱᴛ ᴀ ηᴧмє ᴛσ ꜱᴧᴠє ɪᴛ.\n\n")
        + sty("ʏᴏυ ᴄᴧη ʀєυꜱє ɪᴛ ᴀηʏᴛɪмє ғʀσм 💾 ꜱᴧᴠєᴅ ᴘσꜱᴛꜱ."),
        reply_markup=cancel_kb(),
    )


@router.message(PostFSM.name, F.text)
async def post_name(msg: Message, state: FSMContext):
    name = msg.text.strip()
    if not name or len(name) > 50:
        await msg.answer(sty("⚠️ ηᴧмє ꜱʜσυʟᴅ ʙє 1-50 ᴄʜᴧʀᴧᴄᴛєʀꜱ. ꜱєηᴅ ɪᴛ ᴀɢᴧɪη:"))
        return
    draft = await db.get_draft(msg.from_user.id)
    await db.save_post(msg.from_user.id, name, draft)
    await state.set_state(PostFSM.action)
    await msg.answer(
        sty("✅ ᴘσꜱᴛ ꜱᴧᴠєᴅ ᴀꜱ") + f" “{name}”.\n\n" + sty("🚀 ᴡʜᴧᴛ ηєxᴛ?"),
        reply_markup=action_kb(),
    )


@router.message(PostFSM.name)
async def post_name_non_text(msg: Message):
    await msg.answer(sty("ꜱєηᴅ ᴛʜє ᴘσꜱᴛ ηᴧмє ᴀꜱ ᴛєxᴛ."))
