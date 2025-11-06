import hmac
import hashlib
from fastapi.responses import PlainTextResponse, JSONResponse


def verify_meta_get(mode: str | None, challenge: str | None, token: str | None, expected: str) -> PlainTextResponse | JSONResponse:
    """Verify WhatsApp webhook GET request."""
    if mode == "subscribe" and token == expected:
        return PlainTextResponse(challenge or "", status_code=200)
    return JSONResponse({"error": "forbidden"}, status_code=403)


def verify_signature(raw_body: bytes, signature_header: str | None, app_secret: str) -> bool:
    """Verify WhatsApp webhook POST signature using HMAC SHA256."""
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    
    sig = signature_header.split("=", 1)[1]
    mac = hmac.new(app_secret.encode(), msg=raw_body, digestmod=hashlib.sha256).hexdigest()
    
    return hmac.compare_digest(mac, sig)

