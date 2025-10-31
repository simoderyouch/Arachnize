import os
from typing import Optional
from datetime import datetime, timedelta, timezone
import jwt
import logging

logger = logging.getLogger(__name__)


class AuthService:
    """Centralized auth service (DI-friendly) for token and secret validation."""

    def __init__(self):
        self.jwt_algorithm = "HS256"
        self.jwt_secret = os.getenv("JWT_SECRET_KEY", "your-secret-key")
        self.api_secret = os.getenv("API_SECRET")

    def get_user_id_from_token(self, token: str) -> Optional[str]:
        """Extract user_id (sub) from Clerk JWT without signature verification by default."""
        try:
            decoded = jwt.decode(token, options={"verify_signature": False})
            return decoded.get("sub") or decoded.get("user_id")
        except jwt.InvalidTokenError:
            logger.warning("Invalid JWT provided")
            return None
        except Exception as e:
            logger.error(f"JWT decode error: {e}")
            return None

    def verify_api_secret(self, authorization_header: Optional[str]) -> bool:
        """Validate Bearer API secret for system-triggered actions (e.g., cron)."""
        if not authorization_header or not authorization_header.startswith("Bearer "):
            return False
        token = authorization_header.split(" ", 1)[1]
        return bool(self.api_secret) and token == self.api_secret

    def create_token(self, user_id: str, expires_in_hours: int = 24) -> str:
        """Create a signed JWT (if needed for internal use)."""
        payload = {
            "sub": user_id,
            "exp": datetime.now(timezone.utc) + timedelta(hours=expires_in_hours),
            "iat": datetime.now(timezone.utc),
        }
        return jwt.encode(payload, self.jwt_secret, algorithm=self.jwt_algorithm)


