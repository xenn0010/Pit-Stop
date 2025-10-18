"""
API dependencies (auth, database, etc.).
"""

import os
from typing import Optional
from dotenv import load_dotenv
from fastapi import Header, HTTPException, Depends

# Load environment variables FIRST
load_dotenv()

# Debug: print env var at module load time
DEV_MODE_VALUE = os.getenv("DEV_MODE", "NOT_SET")
print(f"[DEBUG] DEV_MODE loaded: {DEV_MODE_VALUE}")


async def get_current_user(
    authorization: Optional[str] = Header(None),
) -> str:
    """Get current user from authorization header.

    For now, this is a simple API key auth.
    In production, use JWT tokens or OAuth.
    """
    # Development mode - allow without auth
    dev_mode = os.getenv("DEV_MODE", "false").lower()
    print(f"[DEBUG] get_current_user: DEV_MODE={dev_mode}, auth={authorization}")
    if dev_mode == "true":
        print("[DEBUG] Allowing dev_user")
        return "dev_user"

    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Missing authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Simple API key auth (replace with JWT in production)
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Invalid authorization header format",
        )

    api_key = authorization.replace("Bearer ", "")

    # Validate API key (in production, check against database)
    valid_keys = os.getenv("API_KEYS", "").split(",")

    if api_key not in valid_keys and api_key != os.getenv("MASTER_API_KEY"):
        raise HTTPException(
            status_code=401,
            detail="Invalid API key",
        )

    # Return user ID (in production, lookup from database)
    return api_key[:8]  # Use first 8 chars as user ID


async def get_db():
    """Get database connection.

    For now, returns None (using in-memory storage).
    In production, return actual database connection.
    """
    # TODO: Implement real database
    return None
