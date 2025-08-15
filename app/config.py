import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
MODEL = os.getenv("MODEL", "gpt-4o-mini")
TZ = os.getenv("TZ", "Europe/Berlin")
CHECKIN_HOUR = int(os.getenv("CHECKIN_HOUR", "9"))
