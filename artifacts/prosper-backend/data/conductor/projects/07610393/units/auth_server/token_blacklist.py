from datetime import datetime
from models import db, TokenBlacklist

def blacklist_token(jti, expires_at):
    """Add a token to the blacklist."""
    entry = TokenBlacklist(jti=jti, expires_at=datetime.fromtimestamp(expires_at))
    db.session.add(entry)
    db.session.commit()

def is_token_blacklisted(jti):
    """Check if a token is blacklisted."""
    entry = TokenBlacklist.query.filter_by(jti=jti).first()
    if entry:
        # Clean up expired entries
        if entry.expires_at < datetime.utcnow():
            db.session.delete(entry)
            db.session.commit()
            return False
        return True
    return False