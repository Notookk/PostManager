from datetime import datetime, timezone

from motor.motor_asyncio import AsyncIOMotorClient

from .config import settings


class Database:
    def __init__(self):
        self.client = None
        self.db = None

    async def connect(self):
        self.client = AsyncIOMotorClient(settings.mongo_uri)
        self.db = self.client[settings.db_name]

    async def close(self):
        if self.client:
            self.client.close()

    # ---- collections ----
    @property
    def users(self):
        return self.db["users"]

    @property
    def channels(self):
        return self.db["channels"]

    @property
    def drafts(self):
        return self.db["drafts"]

    @property
    def scheduled(self):
        return self.db["scheduled_posts"]

    @property
    def saved(self):
        return self.db["saved_posts"]

    # ---- users ----
    async def upsert_user(self, user):
        await self.users.update_one(
            {"_id": user.id},
            {
                "$set": {
                    "username": user.username,
                    "first_name": user.first_name,
                }
            },
            upsert=True,
        )

    async def get_user(self, user_id):
        return await self.users.find_one({"_id": user_id})

    # ---- drafts ----
    async def get_draft(self, user_id):
        draft = await self.drafts.find_one({"_id": user_id})
        if draft is None:
            draft = {
                "_id": user_id,
                "media": None,
                "caption_parts": [],
                "caption": "",
                "buttons": [],
            }
            await self.drafts.replace_one({"_id": user_id}, draft, upsert=True)
        return draft

    async def save_draft(self, user_id, draft):
        await self.drafts.replace_one({"_id": user_id}, draft, upsert=True)

    async def clear_draft(self, user_id):
        await self.drafts.delete_one({"_id": user_id})

    # ---- channels ----
    async def add_channel(self, chat_id, title, username, user_id):
        await self.channels.update_one(
            {"_id": chat_id},
            {
                "$set": {
                    "title": title,
                    "username": username or "",
                    "added_by": user_id,
                    "added_at": datetime.now(timezone.utc),
                }
            },
            upsert=True,
        )
        await self.users.update_one(
            {"_id": user_id}, {"$addToSet": {"channels": chat_id}}, upsert=True
        )

    async def list_channels(self, user_id):
        user = await self.get_user(user_id)
        if not user or not user.get("channels"):
            return []
        ids = user["channels"]
        cursor = self.channels.find({"_id": {"$in": ids}})
        return await cursor.to_list(length=100)

    async def get_channel(self, chat_id):
        return await self.channels.find_one({"_id": chat_id})

    async def remove_channel(self, user_id, chat_id):
        await self.users.update_one({"_id": user_id}, {"$pull": {"channels": chat_id}})
        await self.channels.delete_one({"_id": chat_id})

    # ---- scheduled posts ----
    async def add_scheduled(self, user_id, channel_id, draft, send_at):
        doc = {
            "user_id": user_id,
            "channel_id": channel_id,
            "media_type": draft["media"]["type"],
            "file_id": draft["media"]["file_id"],
            "spoiler": draft.get("media", {}).get("spoiler", False),
            "caption_parts": draft.get("caption_parts") or [],
            "caption": draft.get("caption", ""),
            "buttons": draft.get("buttons") or [],
            "send_at": send_at,
            "status": "pending",
            "error": None,
            "created_at": datetime.now(timezone.utc),
        }
        res = await self.scheduled.insert_one(doc)
        return res.inserted_id

    async def due_posts(self, now_utc):
        cursor = self.scheduled.find(
            {"status": "pending", "send_at": {"$lte": now_utc}}
        )
        return await cursor.to_list(length=50)

    async def user_scheduled(self, user_id, limit=15):
        cursor = self.scheduled.find({"user_id": user_id}).sort("send_at", 1).limit(limit)
        return await cursor.to_list(length=limit)

    async def mark_scheduled(self, post_id, status, error=None):
        upd = {"status": status}
        if error:
            upd["error"] = str(error)
        await self.scheduled.update_one({"_id": post_id}, {"$set": upd})

    async def cancel_scheduled(self, post_id):
        await self.scheduled.delete_one({"_id": post_id})

    # ---- saved posts ----
    async def save_post(self, user_id, name, draft):
        doc = {
            "user_id": user_id,
            "name": name,
            "media": draft["media"],
            "caption_parts": draft.get("caption_parts") or [],
            "caption": draft.get("caption", ""),
            "buttons": draft.get("buttons") or [],
            "created_at": datetime.now(timezone.utc),
        }
        await self.saved.update_one(
            {"user_id": user_id, "name": name}, {"$set": doc}, upsert=True
        )
        return await self.saved.find_one({"user_id": user_id, "name": name})

    async def list_saved_posts(self, user_id):
        cursor = self.saved.find({"user_id": user_id}).sort("name", 1)
        return await cursor.to_list(length=50)

    async def get_saved_post(self, post_id):
        return await self.saved.find_one({"_id": post_id})

    async def delete_saved_post(self, post_id):
        await self.saved.delete_one({"_id": post_id})


db = Database()
