"""Security utilities for API authentication."""
import os
import secrets
from fastapi import Header, HTTPException, status


def verify_api_key(x_api_key: str = Header(...)):
    """Check API key against environment variable."""
    expected_key = os.getenv("ECONOMY_SIM_API_KEY")
    if not expected_key:
        # In production, this should be set; for dev we fail closed
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API key not configured on server",
        )
    if not secrets.compare_digest(x_api_key, expected_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )
    return True