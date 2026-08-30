import jwt
import logging

logger = logging.getLogger(__name__)

def verify_token(token: str, secret: str) -> dict:
    """Verify a JWT and return its payload."""
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise Exception("Token expired")
    except jwt.InvalidTokenError as e:
        raise Exception(f"Invalid token: {e}")