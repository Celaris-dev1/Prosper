"""
Encrypted Database Fields
==========================
Encrypt sensitive data at rest using Fernet (AES-128).
Data is encrypted before storage and decrypted on retrieval.
"""

from cryptography.fernet import Fernet
from sqlalchemy import TypeDecorator, String, LargeBinary
from sqlalchemy.types import TypeEngine
import os
import json
import logging

logger = logging.getLogger(__name__)


class EncryptedString(TypeDecorator):
    """SQLAlchemy type for encrypted string fields"""
    
    impl = String
    cache_ok = True
    
    def __init__(self):
        super().__init__()
        key = os.getenv("ENCRYPTION_KEY")
        if not key:
            raise ValueError(
                "ENCRYPTION_KEY environment variable not set. "
                "Generate with: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
            )
        
        # Ensure key is bytes
        if isinstance(key, str):
            key = key.encode()
        
        self.cipher = Fernet(key)
    
    def process_bind_param(self, value, dialect):
        """Encrypt value before storing"""
        if value is None:
            return None
        
        try:
            plaintext = str(value).encode()
            ciphertext = self.cipher.encrypt(plaintext)
            return ciphertext.decode('utf-8')
        except Exception as e:
            logger.error(f"Encryption error: {e}")
            raise
    
    def process_result_value(self, value, dialect):
        """Decrypt value after retrieval"""
        if value is None:
            return None
        
        try:
            ciphertext = value.encode()
            plaintext = self.cipher.decrypt(ciphertext)
            return plaintext.decode('utf-8')
        except Exception as e:
            logger.error(f"Decryption error: {e}")
            raise


class EncryptedJSON(TypeDecorator):
    """SQLAlchemy type for encrypted JSON fields"""
    
    impl = String
    cache_ok = True
    
    def __init__(self):
        super().__init__()
        key = os.getenv("ENCRYPTION_KEY")
        if not key:
            raise ValueError("ENCRYPTION_KEY environment variable not set")
        
        if isinstance(key, str):
            key = key.encode()
        
        self.cipher = Fernet(key)
    
    def process_bind_param(self, value, dialect):
        """Encrypt JSON before storing"""
        if value is None:
            return None
        
        try:
            json_str = json.dumps(value)
            plaintext = json_str.encode()
            ciphertext = self.cipher.encrypt(plaintext)
            return ciphertext.decode('utf-8')
        except Exception as e:
            logger.error(f"JSON encryption error: {e}")
            raise
    
    def process_result_value(self, value, dialect):
        """Decrypt JSON after retrieval"""
        if value is None:
            return None
        
        try:
            ciphertext = value.encode()
            plaintext = self.cipher.decrypt(ciphertext)
            return json.loads(plaintext.decode('utf-8'))
        except Exception as e:
            logger.error(f"JSON decryption error: {e}")
            raise


class FieldLevelEncryption:
    """Utility for manual field encryption/decryption"""
    
    def __init__(self):
        key = os.getenv("ENCRYPTION_KEY")
        if not key:
            raise ValueError("ENCRYPTION_KEY not set")
        
        if isinstance(key, str):
            key = key.encode()
        
        self.cipher = Fernet(key)
    
    def encrypt_field(self, value: str) -> str:
        """Manually encrypt a field"""
        return self.cipher.encrypt(value.encode()).decode()
    
    def decrypt_field(self, encrypted: str) -> str:
        """Manually decrypt a field"""
        return self.cipher.decrypt(encrypted.encode()).decode()
    
    def encrypt_dict(self, data: dict, fields: list) -> dict:
        """Encrypt specific fields in a dictionary"""
        encrypted = data.copy()
        for field in fields:
            if field in encrypted and encrypted[field]:
                encrypted[field] = self.encrypt_field(str(encrypted[field]))
        return encrypted
    
    def decrypt_dict(self, data: dict, fields: list) -> dict:
        """Decrypt specific fields in a dictionary"""
        decrypted = data.copy()
        for field in fields:
            if field in decrypted and decrypted[field]:
                try:
                    decrypted[field] = self.decrypt_field(decrypted[field])
                except Exception:
                    # Field may not be encrypted
                    pass
        return decrypted


def get_encryption_key() -> bytes:
    """Get encryption key from environment"""
    key = os.getenv("ENCRYPTION_KEY")
    if not key:
        raise ValueError("ENCRYPTION_KEY not set")
    
    if isinstance(key, str):
        key = key.encode()
    
    return key


def generate_encryption_key() -> str:
    """Generate a new encryption key"""
    return Fernet.generate_key().decode()
