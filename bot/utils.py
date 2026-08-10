import html
import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message, MessageEntity
from aiogram.utils.text_decorations import html_decoration

from .config import settings

BTN_RE = re.compile(
    r"^\s*\(([^)]*)\)\[([^\]]+)\]\(([^)]+)\)\((blue|green|red)\)\s*$", re.IGNORECASE
)

COLOR_EMOJI = {"blue": "🔵", "green": "🟢", "red": "🔴"}

BTN_STYLE = {"blue": "primary", "green": "success", "red": "danger"}


def strip_html(text):
    return re.sub(r"<[^>]+>", "", text or "")


def utf16_len(s):
    """Length in UTF-16 code units (Telegram entity offsets/lengths are UTF-16 based)."""
    return len((s or "").encode("utf-16-le")) // 2


def part_from_message(text, entities):
    """Capture a message (text + entities) as a caption part, preserving all formatting
    (bold, italic, underline, strike, code, quote, spoiler, links, custom emoji, etc.)."""
    if not text:
        return None
    return {
        "text": text,
        "entities": [e.model_dump(exclude_none=True) for e in (entities or [])],
    }


def part_to_html(part):
    text = part.get("text", "")
    ents = [MessageEntity(**e) for e in (part.get("entities") or [])]
    if not ents:
        return html.escape(text)
    return html_decoration.unparse(text, ents)


def parts_to_caption(parts):
    """Plain text of caption parts."""
    return "\n".join(p.get("text", "") for p in (parts or []))


def parts_to_html(parts):
    """HTML rendering of caption parts (for confirmation/preview displays)."""
    return "\n".join(part_to_html(p) for p in (parts or []))


def parts_to_entities(parts):
    """Combine caption parts into (text, entities) ready for sending."""
    text_parts, raw = [], []
    offset = 0
    parts = parts or []
    for i, p in enumerate(parts):
        t = p.get("text", "")
        text_parts.append(t)
        for e in p.get("entities") or []:
            d = dict(e)
            d["offset"] = int(d.get("offset", 0)) + offset
            raw.append(d)
        offset += utf16_len(t)
        if i < len(parts) - 1:
            offset += 1
    return "\n".join(text_parts), [MessageEntity(**d) for d in raw]


async def send_with_fallback(target, text_html, text_plain, reply_markup=None):
    """Show formatted (HTML) text; fall back to plain text if Telegram rejects it."""
    try:
        if isinstance(target, Message):
            await target.answer(text_html, parse_mode="HTML", reply_markup=reply_markup)
        else:
            await target.edit_text(text_html, parse_mode="HTML", reply_markup=reply_markup)
    except TelegramBadRequest:
        if isinstance(target, Message):
            await target.answer(text_plain, reply_markup=reply_markup)
        else:
            await target.edit_text(text_plain, reply_markup=reply_markup)


def parse_buttons(text, entities=None):
    """Parse button lines -> (buttons, errors).
    Captures premium (custom) emoji ids from message entities, if present."""
    buttons, errors = [], []
    offset = 0
    for i, raw in enumerate(text.splitlines(), 1):
        m = BTN_RE.match(raw)
        if not m:
            errors.append(f"Line {i}: invalid format -> {raw.strip()}")
            offset += utf16_len(raw) + 1
            continue
        emoji, name, url, color = m.groups()
        if not (url.startswith("http://") or url.startswith("https://")):
            errors.append(f"Line {i}: URL must start with http(s)://")
            offset += utf16_len(raw) + 1
            continue
        g_start = offset + utf16_len(raw[: m.start(1)])
        g_end = offset + utf16_len(raw[: m.end(1)])
        emoji_id = None
        if entities:
            for e in entities:
                if (
                    e.type == "custom_emoji"
                    and g_start <= e.offset
                    and e.offset + e.length <= g_end
                ):
                    emoji_id = e.custom_emoji_id
                    break
        buttons.append(
            {
                "emoji": emoji or "🔘",
                "emoji_id": emoji_id,
                "name": name,
                "url": url,
                "color": color.lower(),
            }
        )
        offset += utf16_len(raw) + 1
    return buttons, errors


def local_tz():
    if settings.tz_name:
        try:
            return ZoneInfo(settings.tz_name)
        except Exception:
            pass
    return datetime.now().astimezone().tzinfo


def local_now():
    return datetime.now(local_tz())


def parse_time(text):
    """Parse user time input -> aware UTC datetime or None."""
    text = text.strip().lower()
    now = local_now()
    try:
        m = re.match(
            r"^in\s+(\d+)\s*(sec(ond)?s?|s|min(ute)?s?|m|hour(s)?|hrs?|h|day(s)?|d)$",
            text,
        )
        if m:
            n = int(m.group(1))
            unit = m.group(2)
            if unit.startswith("s"):
                delta = timedelta(seconds=n)
            elif unit.startswith("m"):
                delta = timedelta(minutes=n)
            elif unit.startswith("h"):
                delta = timedelta(hours=n)
            else:
                delta = timedelta(days=n)
            dt = now + delta
        elif re.match(r"^\d{4}-\d{2}-\d{2} \d{1,2}:\d{2}$", text):
            dt = datetime.strptime(text, "%Y-%m-%d %H:%M")
            dt = dt.replace(tzinfo=now.tzinfo)
        elif re.match(r"^\d{1,2}:\d{2}$", text):
            h, m = map(int, text.split(":"))
            dt = now.replace(hour=h, minute=m, second=0, microsecond=0)
            if dt <= now:
                dt += timedelta(days=1)
        else:
            return None
    except ValueError:
        return None
    if dt <= now:
        return None
    return dt.astimezone(timezone.utc)


def fmt_dt(dt):
    return dt.astimezone(local_tz()).strftime("%Y-%m-%d %H:%M")


async def safe_edit(message, text, reply_markup=None):
    """Edit a message; fall back to answering if the edit fails."""
    try:
        await message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest:
        await message.answer(text, reply_markup=reply_markup)
