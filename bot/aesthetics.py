import re

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message, MessageEntity

from .utils import utf16_len

# aesthetic font — small caps + decorative letters (matches "ʏᴏᴜʀ ᴠɪʙᴇs ꜱєєм ꜱσ ғɪηє ᴛσᴅᴧʏ" style)
FONT = {
    "a": "ᴧ", "b": "ʙ", "c": "ᴄ", "d": "ᴅ", "e": "є", "f": "ғ", "g": "ɢ",
    "h": "ʜ", "i": "ɪ", "j": "ᴊ", "k": "ᴋ", "l": "ʟ", "m": "ᴍ", "n": "η",
    "o": "σ", "p": "ᴘ", "q": "ǫ", "r": "ʀ", "s": "ꜱ", "t": "ᴛ", "u": "υ",
    "v": "ᴠ", "w": "ᴡ", "x": "x", "y": "ʏ", "z": "ᴢ",
}

# keep commands and links untouched
TOKEN_RE = re.compile(r"(/[\w@/.-]+|https?://[^\s()<>]+|t\.me/[\w]+)")


def _convert(text):
    return "".join(FONT.get(c.lower(), c) for c in text or "")


def sty(text):
    """Convert ASCII text to the aesthetic font. Commands and URLs stay raw."""
    out, pos = [], 0
    for m in TOKEN_RE.finditer(text or ""):
        out.append(_convert(text[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(_convert(text[pos:]))
    return "".join(out)


def quoted_text(text):
    """Wrap text in a Telegram blockquote. Returns (text, entities)."""
    return text, [
        MessageEntity(type="blockquote", offset=0, length=utf16_len(text))
    ]


async def send_quoted(target, text, reply_markup=None, extra_entities=None):
    """Send/edit a message inside a blockquote; falls back to a plain reply."""
    ents = [MessageEntity(type="blockquote", offset=0, length=utf16_len(text))]
    if extra_entities:
        ents.extend(extra_entities)
    t = text
    try:
        if isinstance(target, Message):
            await target.answer(t, entities=ents, reply_markup=reply_markup)
        else:
            await target.edit_text(t, entities=ents, reply_markup=reply_markup)
    except TelegramBadRequest:
        if isinstance(target, Message):
            await target.answer(text, reply_markup=reply_markup)
        else:
            try:
                await target.edit_text(text, reply_markup=reply_markup)
            except TelegramBadRequest:
                await target.answer(text, reply_markup=reply_markup)
