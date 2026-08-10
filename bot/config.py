import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    mongo_uri: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    db_name: str = os.getenv("DB_NAME", "post_maker")
    tz_name: str = os.getenv("TZ", "")


settings = Settings()
