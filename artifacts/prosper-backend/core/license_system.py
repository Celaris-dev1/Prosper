"""
License Verification System - Validates Prosper licenses via Paystack
Prosper 4.0 Production Ready
"""

import hashlib
import hmac
import json
import os
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
import requests
from dataclasses import dataclass


@dataclass
class LicenseInfo:
    """License information"""
    key: str
    customer_id: str
    customer_email: str
    scopes: list
    valid: bool
    expiry_date: Optional[datetime] = None
    activated_at: Optional[datetime] = None
    error: Optional[str] = None


class LicenseVerifier:
    """Validates and manages Prosper licenses"""
    
    # License key format: prosper_YYMMDD_[CUSTOMER_ID]_[HASH]_[SCOPES]
    KEY_PREFIX = "prosper_"
    KEY_SEPARATOR = "_"
    
    def __init__(self, api_url: Optional[str] = None, api_secret: Optional[str] = None):
        """
        Initialize license verifier
        
        Args:
            api_url: Your backend API URL for license validation
            api_secret: Secret key for signing requests
        """
        self.api_url = api_url or os.getenv("PROSPER_LICENSE_API_URL", "https://your-api.com")
        self.api_secret = api_secret or os.getenv("PROSPER_LICENSE_SECRET", "")
        self.cache_ttl_seconds = 86400  # 24 hours cache

    def validate_format(self, license_key: str) -> Tuple[bool, Optional[str]]:
        """
        Validate license key format (offline check)
        
        Args:
            license_key: The license key to validate
            
        Returns:
            (is_valid, error_message)
        """
        # Basic format check
        if not license_key.startswith(self.KEY_PREFIX):
            return False, "Invalid license key format: missing prefix"
        
        parts = license_key.split(self.KEY_SEPARATOR)
        if len(parts) < 5:
            return False, "Invalid license key format: missing required parts"
        
        try:
            # parts[0] = "prosper"
            # parts[1] = YYMMDD
            # parts[2] = customer_id
            # parts[3] = hash
            # parts[4:] = scopes (can be comma-separated in parts[4])
            
            date_part = parts[1]
            if len(date_part) != 6:
                return False, "Invalid date format in license key"
            
            # Try to parse date
            datetime.strptime(date_part, "%y%m%d")
            
            # At least one scope required
            if not parts[4]:
                return False, "No scopes specified in license key"
            
            return True, None
        except (ValueError, IndexError) as e:
            return False, f"Invalid license key format: {str(e)}"

    def validate_signature(self, license_key: str, signature: str) -> bool:
        """
        Validate license key signature
        
        Args:
            license_key: The license key
            signature: The signature to verify
            
        Returns:
            Whether the signature is valid
        """
        if not self.api_secret:
            # If no secret configured, skip signature validation
            return True
        
        # Extract hash part from license key
        parts = license_key.split(self.KEY_SEPARATOR)
        if len(parts) < 4:
            return False
        
        expected_sig = hmac.new(
            self.api_secret.encode(),
            license_key.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(signature, expected_sig)

    def validate_online(self, license_key: str) -> LicenseInfo:
        """
        Validate license with online API check
        
        Args:
            license_key: The license key to validate
            
        Returns:
            LicenseInfo with validation result
        """
        # First do format check
        is_valid, error = self.validate_format(license_key)
        if not is_valid:
            return LicenseInfo(
                key=license_key,
                customer_id="",
                customer_email="",
                scopes=[],
                valid=False,
                error=error
            )
        
        try:
            # Call validation API
            response = requests.post(
                f"{self.api_url}/api/licenses/validate",
                json={"license_key": license_key},
                timeout=10,
                headers={"X-API-Secret": self.api_secret} if self.api_secret else {}
            )
            
            if response.status_code == 200:
                data = response.json()
                expiry = None
                if data.get("expiry_date"):
                    expiry = datetime.fromisoformat(data["expiry_date"])
                
                return LicenseInfo(
                    key=license_key,
                    customer_id=data.get("customer_id", ""),
                    customer_email=data.get("customer_email", ""),
                    scopes=data.get("scopes", []),
                    valid=data.get("valid", False),
                    expiry_date=expiry,
                    activated_at=datetime.now(),
                    error=None
                )
            else:
                return LicenseInfo(
                    key=license_key,
                    customer_id="",
                    customer_email="",
                    scopes=[],
                    valid=False,
                    error=f"API returned status {response.status_code}"
                )
        except requests.RequestException as e:
            return LicenseInfo(
                key=license_key,
                customer_id="",
                customer_email="",
                scopes=[],
                valid=False,
                error=f"Network error during validation: {str(e)}"
            )

    def validate_offline(self, license_key: str, cached_info: Optional[Dict] = None) -> LicenseInfo:
        """
        Validate license offline using cached information
        
        Args:
            license_key: The license key
            cached_info: Previously cached validation result
            
        Returns:
            LicenseInfo with validation result
        """
        is_valid, error = self.validate_format(license_key)
        
        if not is_valid:
            return LicenseInfo(
                key=license_key,
                customer_id="",
                customer_email="",
                scopes=[],
                valid=False,
                error=error
            )
        
        if not cached_info:
            return LicenseInfo(
                key=license_key,
                customer_id="",
                customer_email="",
                scopes=[],
                valid=False,
                error="No cached validation data available"
            )
        
        # Check if cache is still valid
        if "activated_at" in cached_info:
            activated = datetime.fromisoformat(cached_info["activated_at"])
            age_seconds = (datetime.now() - activated).total_seconds()
            
            if age_seconds > self.cache_ttl_seconds:
                return LicenseInfo(
                    key=license_key,
                    customer_id="",
                    customer_email="",
                    scopes=[],
                    valid=False,
                    error="Cached validation expired (30+ days)"
                )
        
        # Check expiry
        if "expiry_date" in cached_info:
            expiry = datetime.fromisoformat(cached_info["expiry_date"])
            if datetime.now() > expiry:
                return LicenseInfo(
                    key=license_key,
                    customer_id=cached_info.get("customer_id", ""),
                    customer_email=cached_info.get("customer_email", ""),
                    scopes=cached_info.get("scopes", []),
                    valid=False,
                    error="License has expired"
                )
        
        return LicenseInfo(
            key=license_key,
            customer_id=cached_info.get("customer_id", ""),
            customer_email=cached_info.get("customer_email", ""),
            scopes=cached_info.get("scopes", []),
            valid=True,
            activated_at=datetime.fromisoformat(cached_info.get("activated_at", datetime.now().isoformat())),
            error=None
        )

    def parse_license_key(self, license_key: str) -> Dict:
        """
        Parse license key to extract information
        
        Args:
            license_key: The license key
            
        Returns:
            Dictionary with parsed info
        """
        parts = license_key.split(self.KEY_SEPARATOR)
        
        if len(parts) < 5:
            return {}
        
        return {
            "prefix": parts[0],
            "date": parts[1],
            "customer_id": parts[2],
            "hash": parts[3],
            "scopes_raw": self.KEY_SEPARATOR.join(parts[4:])
        }


class PaystackIntegration:
    """Handles Paystack payment verification for licensing"""
    
    def __init__(self, secret_key: Optional[str] = None):
        """
        Initialize Paystack integration
        
        Args:
            secret_key: Paystack secret key
        """
        self.secret_key = secret_key or os.getenv("PAYSTACK_SECRET_KEY", "")
        self.base_url = "https://api.paystack.co"

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        """
        Verify webhook signature from Paystack
        
        Args:
            payload: Raw request body
            signature: X-Paystack-Signature header
            
        Returns:
            Whether signature is valid
        """
        expected = hmac.new(
            self.secret_key.encode(),
            payload,
            hashlib.sha512
        ).hexdigest()
        
        return hmac.compare_digest(signature, expected)

    def verify_payment(self, reference: str) -> Dict:
        """
        Verify payment status from Paystack
        
        Args:
            reference: Transaction reference
            
        Returns:
            Payment info with status
        """
        try:
            response = requests.get(
                f"{self.base_url}/transaction/verify/{reference}",
                headers={"Authorization": f"Bearer {self.secret_key}"},
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json().get("data", {})
            else:
                return {"status": "error", "message": "Payment verification failed"}
        except requests.RequestException as e:
            return {"status": "error", "message": str(e)}

    def initialize_payment(self, 
                          email: str,
                          amount: int,
                          scopes: list,
                          metadata: Optional[Dict] = None) -> Dict:
        """
        Initialize Paystack payment for license purchase
        
        Args:
            email: Customer email
            amount: Amount in kobo (1 NGN = 100 kobo)
            scopes: List of scopes being purchased
            metadata: Additional metadata
            
        Returns:
            Payment initialization response
        """
        payload = {
            "email": email,
            "amount": amount,
            "metadata": {
                "scopes": scopes,
                **(metadata or {})
            }
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/transaction/initialize",
                json=payload,
                headers={"Authorization": f"Bearer {self.secret_key}"},
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json().get("data", {})
            else:
                return {"status": "error", "message": "Payment initialization failed"}
        except requests.RequestException as e:
            return {"status": "error", "message": str(e)}


# Global instance
_verifier: Optional[LicenseVerifier] = None


def get_license_verifier() -> LicenseVerifier:
    """Get or create global license verifier"""
    global _verifier
    if _verifier is None:
        _verifier = LicenseVerifier()
    return _verifier
