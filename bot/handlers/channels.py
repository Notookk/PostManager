from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from ..aesthetics import sty
from ..database import db
from ..keyboards import cancel_kb, main_menu
from ..states import ChannelFSM

router = Router()


@router.callback_query(F.data == "menu:connect")
async def connect_prompt(cb: CallbackQuery, state: FSMContext):
    await state.set_state(ChannelFSM.waiting_channel)
    await cb.message.edit_text(
        sty("🔗 ꜱєηᴅ ᴛʜє ᴄʜᴧηηєʟ ʟɪηᴋ (@υꜱєʀηᴧмє σʀ t.me/υꜱєʀηᴧмє) σʀ ғσʀᴡᴧʀᴅ ᴀηʏ мєꜱꜱᴧɢє ғʀσм ʏᴏυʀ ᴄʜᴧηηєʟ.\n\n")
        + sty("ᴍᴧᴋє ꜱυʀє ɪ'м ᴀη ᴀᴅмɪη ᴛʜєʀє ᴡɪᴛʜ ᴛʜє ")
        + "*Post Messages*"
        + sty(" ᴘєʀмɪꜱꜱɪση."),
        reply_markup=cancel_kb(),
    )


@router.message(ChannelFSM.waiting_channel)
async def on_channel_input(msg: Message, state: FSMContext):
    bot = msg.bot
    chat_id = None
    title = None
    username = None

    origin = msg.forward_origin
    if origin is not None and origin.type == "channel":
        chat_id = origin.chat.id
        title = origin.chat.title
        username = origin.chat.username
    elif msg.text:
        t = msg.text.strip()
        for prefix in ("https://t.me/", "t.me/", "@"):
            if t.startswith(prefix):
                t = t[len(prefix):]
        t = t.split()[0]
        try:
            if t.lstrip("-").isdigit():
                chat = await bot.get_chat(int(t))
            else:
                chat = await bot.get_chat("@" + t)
        except TelegramBadRequest:
            await msg.answer(sty("⚠️ ᴄσυʟᴅη'ᴛ ғɪηᴅ ᴛʜᴧᴛ ᴄʜᴧηηєʟ. ᴄʜєᴄᴋ ᴛʜє ʟɪηᴋ/υꜱєʀηᴧмє ᴀηᴅ ᴛʀʏ ᴀɢᴧɪη."))
            return
        if chat.type != "channel":
            await msg.answer(sty("⚠️ σηʟʏ ᴄʜᴧηηєʟꜱ ᴀʀє ꜱυᴘᴘσʀᴛєᴅ (ησᴛ ɢʀσυᴘꜱ σʀ ꜱυᴘєʀɢʀσυᴘꜱ)."))
            return
        chat_id = chat.id
        title = chat.title
        username = chat.username
    else:
        await msg.answer(sty("ꜱєηᴅ ᴀ ᴄʜᴧηηєʟ ʟɪηᴋ, @υꜱєʀηᴧмє, σʀ ғσʀᴡᴧʀᴅ ᴀ мєꜱꜱᴧɢє ғʀσм ʏᴏυʀ ᴄʜᴧηηєʟ."))
        return

    try:
        member = await bot.get_chat_member(chat_id, bot.id)
    except TelegramBadRequest:
        await msg.answer(sty("⚠️ ɪ ᴄᴧη'ᴛ ᴀᴄᴄєꜱꜱ ᴛʜᴧᴛ ᴄʜᴧηηєʟ. ᴍᴧᴋє ꜱυʀє ɪ'м ᴀη ᴀᴅмɪη ᴛʜєʀє."))
        return

    can_post = member.status == "creator" or (
        member.status == "administrator" and member.can_post_messages
    )
    if not can_post:
        await msg.answer(
            sty("❌ ɪ'м ησᴛ ᴀη ᴀᴅмɪη ᴡɪᴛʜ ")
            + "*Post Messages*"
            + sty(" ᴘєʀмɪꜱꜱɪση ɪη ᴛʜᴧᴛ ᴄʜᴧηηєʟ.\n\n")
            + sty("σᴘєη ᴛʜє ᴄʜᴧηηєʟ → мᴧηᴧɢє ᴄʜᴧηηєʟ → ᴀᴅмɪηɪꜱᴛʀᴧᴛσʀꜱ → ᴀᴅᴅ ᴀᴅмɪη → ")
            + sty("ᴄʜσσꜱє мє → єηᴧʙʟє ")
            + "*Post Messages*"
            + sty(", ᴛʜєη ꜱєηᴅ ᴛʜє ᴄʜᴧηηєʟ ᴀɢᴧɪη."),
            reply_markup=cancel_kb(),
        )
        return

    await db.add_channel(chat_id, title, username, msg.from_user.id)
    await state.clear()
    await msg.answer(
        sty("✅ ᴄσηηєᴄᴛєᴅ ᴛσ ᴄʜᴧηηєʟ ") + f"**{title}**" + sty("!"),
        reply_markup=main_menu(),
    )
