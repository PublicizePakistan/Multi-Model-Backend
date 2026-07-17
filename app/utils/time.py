"""app/utils/time.py"""
from datetime import datetime, timezone
import pytz

PKT = pytz.timezone("Asia/Karachi")

def utcnow() -> datetime:
    return datetime.now(timezone.utc)

def pk_now() -> datetime:
    return datetime.now(PKT)
