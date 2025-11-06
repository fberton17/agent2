from datetime import datetime
from dateutil import parser as date_parser
from typing import Optional
import pytz
from app.config import settings

TZ = pytz.timezone(settings.DEFAULT_TIMEZONE)


def parse_datetime(text: str, reference: Optional[datetime] = None) -> Optional[datetime]:
    """
    Parse natural language or ISO datetime string.
    Returns datetime in default timezone.
    """
    if not text:
        return None
    
    ref = reference or datetime.now(TZ)
    
    try:
        # Try ISO format first
        dt = date_parser.parse(text)
        # If naive, assume local timezone
        if dt.tzinfo is None:
            dt = TZ.localize(dt)
        else:
            dt = dt.astimezone(TZ)
        return dt
    except Exception:
        return None


def validate_email(email: str) -> bool:
    """Basic email validation."""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

