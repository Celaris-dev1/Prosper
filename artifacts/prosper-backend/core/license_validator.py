"""
License Validation - Prosper Client
Validates license with ProsperAuth server on startup.
"""

import os
import logging
import hashlib
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any
import json

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

logger = logging.getLogger(__name__)


class MachineIDGenerator:
    """Generate and store machine ID."""
    
    MACHINE_ID_FILE = Path(".prosper_machine_id")
    
    @staticmethod
    def get_machine_id() -> str:
        """Get or create machine ID."""
        # Try to load from file
        if MachineIDGenerator.MACHINE_ID_FILE.exists():
            return MachineIDGenerator.MACHINE_ID_FILE.read_text().strip()
        
        # Generate new ID based on MAC address
        try:
            mac = uuid.getnode()
            machine_id = hashlib.sha256(str(mac).encode()).hexdigest()
        except Exception as e:
            logger.warning(f"Failed to get MAC address: {e}, using random")
            machine_id = hashlib.sha256(uuid.uuid4().bytes).hexdigest()
        
        # Store for future use
        try:
            MachineIDGenerator.MACHINE_ID_FILE.write_text(machine_id)
            logger.info(f"✓ Stored machine ID: {machine_id[:16]}...")
        except Exception as e:
            logger.warning(f"Could not store machine ID: {e}")
        
        return machine_id


class LicenseValidator:
    """Validate Prosper license with auth server."""
    
    def __init__(
        self,
        auth_server_url: Optional[str] = None,
        timeout: int = 10,
        grace_period_days: int = 7
    ):
        """
        Initialize license validator.
        
        Args:
            auth_server_url: Auth server URL (default: env var)
            timeout: Request timeout in seconds
            grace_period_days: Offline grace period
        """
        self.auth_server_url = (
            auth_server_url or 
            os.getenv("PROSPER_AUTH_SERVER", "https://auth.prosper.prolu.dev")
        ).rstrip("/")
        self.timeout = timeout
        self.grace_period_days = grace_period_days
        self.cache_file = Path(".prosper_license_cache")
        self.last_check_file = Path(".prosper_last_check")
    
    def validate(self) -> bool:
        """
        Validate license.
        
        Returns True if valid, False otherwise.
        """
        license_key = os.getenv("PROSPER_LICENSE_KEY", "").strip()
        
        if not license_key:
            logger.error("❌ PROSPER_LICENSE_KEY not set")
            return False
        
        if not HAS_REQUESTS:
            logger.warning("⚠️ requests library not installed, skipping validation")
            return True
        
        # Get machine ID
        machine_id = MachineIDGenerator.get_machine_id()
        
        # Try online validation
        if self._try_online_validation(license_key, machine_id):
            return True
        
        # Fall back to grace period
        if self._check_grace_period():
            logger.warning("⚠️ Using cached license (offline grace period)")
            return True
        
        logger.error("❌ License validation failed")
        return False
    
    def _try_online_validation(self, license_key: str, machine_id: str) -> bool:
        """Try to validate with auth server."""
        try:
            response = requests.post(
                f"{self.auth_server_url}/api/licenses/validate",
                json={
                    "license_key": license_key,
                    "machine_id": machine_id,
                },
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get("valid"):
                    # Cache the result
                    self._cache_license(data)
                    self._update_last_check()
                    
                    logger.info(f"✓ License valid: {data.get('tier')} tier")
                    logger.info(f"  Seats: {data['seats']['used']}/{data['seats']['total']}")
                    logger.info(f"  Expires: {data.get('days_until_expiry')} days")
                    
                    return True
                else:
                    error = data.get("error", "unknown")
                    logger.error(f"❌ License invalid: {error}")
                    return False
            else:
                logger.warning(f"⚠️ Server error: {response.status_code}")
                return False
                
        except requests.exceptions.ConnectionError:
            logger.warning("⚠️ Cannot connect to auth server (no internet?)")
            return False
        except Exception as e:
            logger.warning(f"⚠️ Validation error: {e}")
            return False
    
    def _check_grace_period(self) -> bool:
        """Check if within grace period."""
        if not self.last_check_file.exists():
            return False
        
        try:
            last_check_str = self.last_check_file.read_text().strip()
            last_check = datetime.fromisoformat(last_check_str)
            
            days_since = (datetime.utcnow() - last_check).days
            
            if days_since <= self.grace_period_days:
                logger.info(f"✓ Grace period active ({days_since}/{self.grace_period_days} days)")
                return True
            else:
                logger.error(f"❌ Grace period expired ({days_since} days)")
                return False
        except Exception as e:
            logger.error(f"❌ Grace period check failed: {e}")
            return False
    
    def _cache_license(self, data: Dict[str, Any]):
        """Cache license data for offline use."""
        try:
            self.cache_file.write_text(json.dumps(data, indent=2))
        except Exception as e:
            logger.warning(f"Could not cache license: {e}")
    
    def _update_last_check(self):
        """Update last validation timestamp."""
        try:
            self.last_check_file.write_text(datetime.utcnow().isoformat())
        except Exception as e:
            logger.warning(f"Could not update last check: {e}")


def require_valid_license(
    auth_server_url: Optional[str] = None,
    skip_if_env: str = "PROSPER_SKIP_LICENSE"
) -> bool:
    """
    Require valid license before startup.
    
    Raises SystemExit if license invalid.
    
    Args:
        auth_server_url: Custom auth server URL
        skip_if_env: Skip validation if this env var is set
    
    Returns:
        True if valid
    """
    # Allow skipping for development
    if os.getenv(skip_if_env):
        logger.warning("⚠️ License validation skipped (dev mode)")
        return True
    
    validator = LicenseValidator(auth_server_url=auth_server_url)
    
    if not validator.validate():
        logger.error("\n" + "="*60)
        logger.error("❌ PROSPER LICENSE VALIDATION FAILED")
        logger.error("="*60)
        logger.error("")
        logger.error("Your Prosper license is invalid or expired.")
        logger.error("")
        logger.error("To fix:")
        logger.error("1. Visit: https://prosper.prolu.dev/buy")
        logger.error("2. Get a license key")
        logger.error("3. Set: export PROSPER_LICENSE_KEY=your_key")
        logger.error("4. Run: python main.py again")
        logger.error("")
        logger.error("For offline use: license is valid for 7 days offline")
        logger.error("")
        logger.error("="*60)
        
        import sys
        sys.exit(1)
    
    return True


__all__ = [
    "MachineIDGenerator",
    "LicenseValidator",
    "require_valid_license",
]
