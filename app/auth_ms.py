import time
import secrets
import hashlib
import base64
from typing import Optional, Dict, Any
from msal import PublicClientApplication
from app.config import settings
from app.models.db import get_tokens_for_user, save_tokens_for_user

# Use PublicClientApplication with PKCE for web (no client_secret)
CLIENT = PublicClientApplication(
    client_id=settings.MS_CLIENT_ID,
    authority=settings.MS_AUTHORITY
)

# In-memory cache for PKCE code verifiers (keyed by state)
# In production, use Redis or similar for distributed systems
_pkce_cache: Dict[str, str] = {}


def generate_pkce_pair() -> tuple[str, str]:
    """Generate PKCE code verifier and challenge."""
    code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode('utf-8').rstrip('=')
    code_challenge = base64.urlsafe_b64encode(
        hashlib.sha256(code_verifier.encode('utf-8')).digest()
    ).decode('utf-8').rstrip('=')
    return code_verifier, code_challenge


def build_auth_url(state: str, code_challenge: str) -> str:
    """Build Microsoft OAuth authorization URL with PKCE."""
    return CLIENT.get_authorization_request_url(
        scopes=settings.MS_SCOPES.split(),
        redirect_uri=settings.MS_REDIRECT_URI,
        state=state,
        code_challenge=code_challenge,
        code_challenge_method="S256",
        prompt="select_account"
    )


def exchange_code_for_token(code: str, code_verifier: str) -> Dict[str, Any]:
    """Exchange authorization code for tokens using PKCE."""
    res = CLIENT.acquire_token_by_authorization_code(
        code=code,
        scopes=settings.MS_SCOPES.split(),
        redirect_uri=settings.MS_REDIRECT_URI,
        code_verifier=code_verifier,
    )
    
    if "access_token" not in res:
        raise RuntimeError(res.get("error_description", "Auth failed"))
    
    return res


def ensure_fresh_token(user_id: int) -> str:
    """Ensure user has a fresh access token, refreshing if needed."""
    tok = get_tokens_for_user(user_id)
    if not tok or not tok.refresh_token:
        raise RuntimeError("Not authenticated")
    
    # Refresh if expires within 60 seconds
    if tok.expires_at and (tok.expires_at - int(time.time()) < 60):
        res = CLIENT.acquire_token_by_refresh_token(
            tok.refresh_token,
            scopes=settings.MS_SCOPES.split()
        )
        
        if "access_token" not in res:
            raise RuntimeError(f"Refresh failed: {res.get('error_description', 'Unknown error')}")
        
        expires_at = int(time.time()) + int(res.get("expires_in", 3600))
        save_tokens_for_user(
            user_id,
            res["access_token"],
            res.get("refresh_token") or tok.refresh_token,
            expires_at
        )
        return res["access_token"]
    
    if not tok.access_token:
        raise RuntimeError("No access token available")
    
    return tok.access_token


def store_pkce_verifier(state: str, code_verifier: str):
    """Store PKCE code verifier temporarily."""
    _pkce_cache[state] = code_verifier


def get_pkce_verifier(state: str) -> Optional[str]:
    """Get and remove PKCE code verifier."""
    return _pkce_cache.pop(state, None)

