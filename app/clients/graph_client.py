import datetime as dt
import httpx
import time
from typing import List, Dict, Any
from app.auth_ms import ensure_fresh_token
from app.config import settings
from app.utils.time import to_local_iso

GRAPH = "https://graph.microsoft.com/v1.0"


class GraphClient:
    """Microsoft Graph API client for Teams meetings."""

    def __init__(self, user_id: int):
        self.user_id = user_id

    def _auth_headers(self) -> Dict[str, str]:
        """Get authorization headers with fresh token."""
        token = ensure_fresh_token(self.user_id)
        return {
            "Authorization": f"Bearer {token}",
            "Prefer": f'outlook.timezone="{settings.DEFAULT_TIMEZONE}"'
        }

    def list_calendar_teams_meetings(self, start_dt: dt.datetime, end_dt: dt.datetime) -> List[Dict[str, Any]]:
        """List Teams meetings in the calendar view."""
        params = {
            "startDateTime": start_dt.astimezone(dt.timezone.utc).isoformat(),
            "endDateTime": end_dt.astimezone(dt.timezone.utc).isoformat(),
        }
        url = f"{GRAPH}/me/calendarView"
        
        with httpx.Client(timeout=30) as c:
            res = c.get(url, headers=self._auth_headers(), params=params)
            res.raise_for_status()
            value = res.json().get("value", [])
        
        meetings = []
        for ev in value:
            if ev.get("isOnlineMeeting") or ev.get("onlineMeetingProvider") == "teamsForBusiness":
                start = ev["start"]["dateTime"]
                end = ev["end"]["dateTime"]
                online_meeting = ev.get("onlineMeeting") or {}
                join = online_meeting.get("joinUrl") or ev.get("webLink")
                
                attendees = ev.get("attendees", [])
                attendees_count = len(attendees) if attendees else 0
                
                meetings.append({
                    "subject": ev.get("subject", "(no subject)"),
                    "start_local": to_local_iso(start),
                    "end_local": to_local_iso(end),
                    "join_url": join,
                    "attendees_count": attendees_count,
                })
        
        return meetings

    def create_teams_calendar_event(self, subject: str, start_iso: str, end_iso: str, attendees_emails: List[str]) -> Dict[str, Any]:
        """Create a Teams meeting calendar event."""
        body = {
            "subject": subject,
            "start": {"dateTime": start_iso, "timeZone": settings.DEFAULT_TIMEZONE},
            "end": {"dateTime": end_iso, "timeZone": settings.DEFAULT_TIMEZONE},
            "attendees": [{"emailAddress": {"address": e}, "type": "required"} for e in attendees_emails],
            "isOnlineMeeting": True,
            "onlineMeetingProvider": "teamsForBusiness"
        }
        
        url = f"{GRAPH}/me/events"
        
        with httpx.Client(timeout=30) as c:
            res = c.post(url, headers=self._auth_headers(), json=body)
            res.raise_for_status()
            ev = res.json()
        
        online_meeting = ev.get("onlineMeeting") or {}
        join = online_meeting.get("joinUrl") or ev.get("webLink")
        
        return {
            "event_id": ev.get("id"),
            "subject": ev.get("subject"),
            "start_local": to_local_iso(ev["start"]["dateTime"]),
            "end_local": to_local_iso(ev["end"]["dateTime"]),
            "join_url": join,
        }

