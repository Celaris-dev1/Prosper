from .services import AuthService
from .models import DB, User, RevokedToken

db = DB()
auth_service = AuthService(db)

# ... (API routes remain the same, using auth_service and db)