import asyncio
import logging
from datetime import datetime, timezone

from .database import db
from .poster import send_post

log = logging.getLogger(__name__)

CHECK_INTERVAL = 15  # seconds


async def scheduler_loop(bot):
    await asyncio.sleep(5)
    while True:
        try:
            for post in await db.due_posts(datetime.now(timezone.utc)):
                try:
                    parts = post.get("caption_parts")
                    if parts is None and post.get("caption"):
                        parts = [{"text": post.get("caption")}]
                    _, downgraded = await send_post(
                        bot,
                        post["channel_id"],
                        post["media_type"],
                        post["file_id"],
                        parts or [],
                        post.get("buttons") or [],
                        spoiler=post.get("spoiler", False),
                    )
                    if downgraded:
                        log.info("post %s sent with premium emoji downgraded to normal", post["_id"])
                    await db.mark_scheduled(post["_id"], "sent")
                except Exception as e:
                    log.warning("scheduled send failed for %s: %s", post["_id"], e)
                    await db.mark_scheduled(post["_id"], "failed", str(e))
        except Exception as e:
            log.exception("scheduler error: %s", e)
        await asyncio.sleep(CHECK_INTERVAL)
