import hashlib
import secrets

from fastapi import Depends, HTTPException, Security
from fastapi.security import APIKeyHeader

from app.config import Settings, get_settings

header = APIKeyHeader(name="x-api-key", auto_error=False)


async def verify_api_key(api_key: str | None = Security(header),
                         settings: Settings = Depends(get_settings)) -> str:
    """Return an owner id for a valid key."""
    if not api_key:
        raise HTTPException(401, "Missing API key")
    matches = [secrets.compare_digest(api_key.encode(), key.encode())
               for key in settings.api_keys]
    if not any(matches):
        raise HTTPException(403, "Invalid API key")
    return hashlib.sha256(api_key.encode()).hexdigest()
