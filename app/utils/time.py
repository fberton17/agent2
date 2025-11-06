import datetime as dt
import pytz
from app.config import settings

TZ = pytz.timezone(settings.DEFAULT_TIMEZONE)


def now_local() -> dt.datetime:
    """Get current time in default timezone."""
    return dt.datetime.now(TZ)


def add_days(d: dt.datetime, n: int) -> dt.datetime:
    """Add days to a datetime."""
    return d + dt.timedelta(days=n)


def to_local_iso(iso_str: str) -> str:
    """Convert ISO string to local timezone formatted string."""
    try:
        # Handle Z suffix and various formats
        iso_clean = iso_str.replace("Z", "+00:00")
        dtv = dt.datetime.fromisoformat(iso_clean)
        # If naive, assume UTC
        if dtv.tzinfo is None:
            dtv = pytz.utc.localize(dtv)
    except Exception:
        dtv = dt.datetime.now(dt.timezone.utc)
    
    return dtv.astimezone(TZ).strftime("%Y-%m-%d %H:%M")

