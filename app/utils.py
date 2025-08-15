from zoneinfo import ZoneInfo
from datetime import time

def hour_to_time(h:int, tz:str):
    try:
        return time(hour=int(h), tzinfo=ZoneInfo(tz))
    except Exception:
        return time(hour=9, tzinfo=ZoneInfo("Europe/Berlin"))
