import httpx
from app.config import settings

BASE = "https://graph.facebook.com/v21.0"


async def send_whatsapp_text(to_phone: str, text: str):
    """Send a text message via WhatsApp Cloud API."""
    url = f"{BASE}/{settings.WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {"Authorization": f"Bearer {settings.WHATSAPP_TOKEN}"}
    data = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": "text",
        "text": {"body": text[:4000]}  # WhatsApp limit
    }
    
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post(url, headers=headers, json=data)
        r.raise_for_status()
        return r.json()

