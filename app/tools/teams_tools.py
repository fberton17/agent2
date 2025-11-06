from smolagents import Tool
from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import List, Optional
from app.clients.graph_client import GraphClient
from app.utils.time import now_local, add_days
from app.tools.util_tools import parse_datetime


class NextMeetingsArgs(BaseModel):
    window_days: int = Field(default=7, ge=1, le=30, description="Number of days to look ahead")


class CreateMeetingArgs(BaseModel):
    subject: str = Field(description="Meeting subject/title")
    start_iso: str = Field(description="Start time in ISO format or natural language")
    end_iso: str = Field(description="End time in ISO format or natural language")
    attendees_emails: List[str] = Field(default_factory=list, description="List of attendee email addresses")

    @field_validator('attendees_emails')
    @classmethod
    def validate_emails(cls, v):
        from app.tools.util_tools import validate_email
        for email in v:
            if not validate_email(email):
                raise ValueError(f"Invalid email: {email}")
        return v


class GetNextMeetingsTool(Tool):
    name = "get_next_meetings"
    description = "List upcoming Teams meetings within the next N days. Returns meetings that have Teams join links."
    args_schema = NextMeetingsArgs

    def forward(self, window_days: int = 7, **kwargs) -> str:
        """Execute the tool to get next meetings."""
        user_id = self.context.get("user_id")
        if not user_id:
            return "Error: User context not available."
        
        try:
            client = GraphClient(user_id)
            start_dt = now_local()
            end_dt = add_days(start_dt, window_days)
            
            items = client.list_calendar_teams_meetings(start_dt, end_dt)
            
            if not items:
                return f"No Teams meetings found in the next {window_days} days."
            
            lines = []
            for it in items[:10]:  # Limit to 10 meetings
                join_info = f"Join: {it.get('join_url', '(no link)')}" if it.get('join_url') else "(no join link)"
                lines.append(
                    f"• {it['subject']} — {it['start_local']} → {it['end_local']}\n  {join_info}"
                )
            
            return "\n".join(lines)
        except Exception as e:
            return f"Error fetching meetings: {str(e)}"


class CreateMeetingTool(Tool):
    name = "create_meeting"
    description = "Create a Teams meeting on the user's calendar. Requires subject, start time, end time, and optionally attendee emails."
    args_schema = CreateMeetingArgs

    def forward(self, subject: str, start_iso: str, end_iso: str, attendees_emails: List[str] = None, **kwargs) -> str:
        """Execute the tool to create a meeting."""
        user_id = self.context.get("user_id")
        if not user_id:
            return "Error: User context not available."
        
        if attendees_emails is None:
            attendees_emails = []
        
        try:
            # Parse and normalize datetime strings
            start_dt = parse_datetime(start_iso)
            end_dt = parse_datetime(end_iso)
            
            if not start_dt or not end_dt:
                return "Error: Could not parse start or end time. Please provide times in ISO format or clear natural language."
            
            if end_dt <= start_dt:
                return "Error: End time must be after start time."
            
            # Convert to ISO strings for Graph API
            start_iso_clean = start_dt.isoformat()
            end_iso_clean = end_dt.isoformat()
            
            client = GraphClient(user_id)
            event = client.create_teams_calendar_event(
                subject=subject,
                start_iso=start_iso_clean,
                end_iso=end_iso_clean,
                attendees_emails=attendees_emails
            )
            
            join_info = f"Join: {event.get('join_url', '(no link)')}" if event.get('join_url') else "(no join link)"
            return f"✅ Created: {event['subject']} — {event['start_local']} → {event['end_local']}\n{join_info}"
        except Exception as e:
            return f"Error creating meeting: {str(e)}"

