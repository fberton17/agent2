import secrets
import time
from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.responses import RedirectResponse, PlainTextResponse
from app.utils.verify_meta import verify_meta_get, verify_signature
from app.clients.whatsapp_client import send_whatsapp_text
from app.agents.orchestrator import agent_handle_text
from app.models.db import init_db, get_user_by_phone, create_or_update_user, save_tokens_for_user
from app.auth_ms import (
    generate_pkce_pair,
    build_auth_url,
    exchange_code_for_token,
    store_pkce_verifier,
    get_pkce_verifier
)
from app.config import settings

app = FastAPI(title="WhatsApp-Teams Agent")


@app.on_event("startup")
async def _startup():
    """Initialize database on startup."""
    init_db()


@app.get("/healthz")
async def healthz():
    """Health check endpoint."""
    return {"ok": True}


@app.get("/api/whatsapp")
async def whatsapp_verify(
    mode: str | None = Query(None, alias="hub.mode"),
    challenge: str | None = Query(None, alias="hub.challenge"),
    token: str | None = Query(None, alias="hub.verify_token")
):
    """WhatsApp webhook verification (GET)."""
    return verify_meta_get(mode, challenge, token, settings.WHATSAPP_VERIFY_TOKEN)


@app.post("/api/whatsapp")
async def whatsapp_webhook(request: Request):
    """WhatsApp webhook handler (POST)."""
    raw = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")
    
    if not verify_signature(raw, signature, settings.WHATSAPP_APP_SECRET):
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    payload = await request.json()
    
    # Extract message text and from phone
    entry = payload.get("entry", [{}])[0]
    changes = entry.get("changes", [{}])[0]
    value = changes.get("value", {})
    messages = value.get("messages", [])
    
    if not messages:
        return {"status": "ok"}  # delivery/read events etc.
    
    msg = messages[0]
    from_phone = msg.get("from")
    text = msg.get("text", {}).get("body", "").strip()
    
    if not from_phone or not text:
        return {"status": "ok"}
    
    # Get or create user
    user = get_user_by_phone(from_phone)
    
    if not user or not user.refresh_token:
        # User not authenticated, send onboarding link
        auth_link = f"{settings.APP_BASE_URL}/api/auth/ms/start?phone={from_phone}"
        await send_whatsapp_text(
            from_phone,
            f"👋 Hi! To connect your Microsoft account and manage Teams meetings, please open:\n{auth_link}"
        )
        return {"status": "ok"}
    
    # Delegate to the agent
    try:
        response_text = await agent_handle_text(user, text)
        await send_whatsapp_text(from_phone, response_text)
    except Exception as e:
        await send_whatsapp_text(
            from_phone,
            f"Sorry, I encountered an error processing your request: {str(e)}"
        )
    
    return {"status": "ok"}


@app.get("/api/auth/ms/start")
async def auth_ms_start(phone: str | None = Query(None)):
    """Start Microsoft OAuth flow with PKCE."""
    # Generate state and PKCE pair
    state = secrets.token_urlsafe(32)
    code_verifier, code_challenge = generate_pkce_pair()
    
    # Store code_verifier with state (include phone in state if provided)
    if phone:
        state_with_phone = f"{state}:{phone}"
    else:
        state_with_phone = state
    
    store_pkce_verifier(state_with_phone, code_verifier)
    
    # Build auth URL
    auth_url = build_auth_url(state_with_phone, code_challenge)
    
    return RedirectResponse(url=auth_url)


@app.get("/api/auth/ms/callback")
async def auth_ms_callback(
    code: str | None = Query(None),
    state: str | None = Query(None),
    error: str | None = Query(None)
):
    """Handle Microsoft OAuth callback."""
    if error:
        return PlainTextResponse(f"Authentication error: {error}", status_code=400)
    
    if not code or not state:
        return PlainTextResponse("Missing code or state", status_code=400)
    
    # Get code verifier
    code_verifier = get_pkce_verifier(state)
    if not code_verifier:
        return PlainTextResponse("Invalid or expired state", status_code=400)
    
    # Extract phone from state if present
    phone = None
    if ":" in state:
        parts = state.split(":", 1)
        state_clean = parts[0]
        phone = parts[1] if len(parts) > 1 else None
    else:
        state_clean = state
    
    try:
        # Exchange code for tokens
        token_response = exchange_code_for_token(code, code_verifier)
        
        access_token = token_response["access_token"]
        refresh_token = token_response.get("refresh_token")
        expires_in = token_response.get("expires_in", 3600)
        expires_at = int(time.time()) + expires_in
        
        # Get user info from token response
        # MSAL may include id_token_claims if ID token is decoded, or we can get from account
        account_info = token_response.get("id_token_claims") or {}
        ms_home_account_id = (
            account_info.get("sub") or 
            token_response.get("home_account_id") or
            account_info.get("oid")
        )
        ms_user_id = account_info.get("oid") or account_info.get("sub")
        
        # If phone provided, link account
        if phone:
            user = create_or_update_user(
                phone_number=phone,
                ms_home_account_id=ms_home_account_id,
                ms_user_id=ms_user_id
            )
            save_tokens_for_user(user.id, access_token, refresh_token, expires_at)
            
            # Send confirmation via WhatsApp
            try:
                await send_whatsapp_text(
                    phone,
                    "✅ Your Microsoft account has been connected! You can now manage Teams meetings via WhatsApp."
                )
            except Exception:
                pass  # Don't fail if WhatsApp send fails
        
        return PlainTextResponse(
            "✅ Authentication successful! Your account has been linked. You can close this window.",
            status_code=200
        )
    except Exception as e:
        return PlainTextResponse(f"Authentication failed: {str(e)}", status_code=500)

