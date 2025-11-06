import asyncio
import os
from smolagents import CodeAgent
from app.tools.teams_tools import GetNextMeetingsTool, CreateMeetingTool
from app.config import settings

# Set OpenAI API key for smolagents
os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY

# System prompt with behavior constraints
SYSTEM_PROMPT = f"""
You are a WhatsApp assistant that manages Microsoft Teams meetings.

- Default timezone: {settings.DEFAULT_TIMEZONE}
- Be concise and helpful. Respond in the same language as the user.
- If critical info is missing (time/date/attendees), ask ONE clarifying question.
- When listing meetings, show subject, time, and join link.
- When creating meetings, confirm the details and provide the join link.

Tools available:
1) get_next_meetings(window_days:int) - List upcoming Teams meetings
2) create_meeting(subject:str, start_iso:str, end_iso:str, attendees_emails:list[str]) - Create a Teams meeting

For dates/times, accept natural language (e.g., "tomorrow 10am", "2024-12-25 14:00") and convert to proper format.
"""

# Initialize tools
get_next = GetNextMeetingsTool()
create = CreateMeetingTool()

# Initialize agent
agent = CodeAgent(
    tools=[get_next, create],
    model="gpt-4o",  # or "gpt-4-turbo" if gpt-4o is not available
    system_prompt=SYSTEM_PROMPT,
)


async def agent_handle_text(user, text: str) -> str:
    """
    Handle user text through the agent.
    Returns the agent's response text.
    """
    try:
        # Set user context for tools
        get_next.context = {"user_id": user.id}
        create.context = {"user_id": user.id}
        
        # Run agent (smolagents may be sync, so use thread)
        result = await asyncio.to_thread(agent.run, text)
        return result
    except Exception as e:
        return f"Sorry, I encountered an error: {str(e)}"

