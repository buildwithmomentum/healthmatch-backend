import os
import base64
import logging
from cryptography.fernet import Fernet

logger = logging.getLogger(__name__)

class EncryptionService:
    """Shared encryption service for PHI data encryption/decryption"""
    
    @staticmethod
    def _get_encryption_key() -> bytes:
        key = os.getenv("PHI_ENCRYPTION_KEY")
        if not key:
            logger.warning("PHI_ENCRYPTION_KEY not set, using default key. This is NOT secure for production!")
            key = Fernet.generate_key()
        else:
            key = key.encode() if isinstance(key, str) else key
        return key

    @staticmethod
    def encrypt_data(data: str) -> str:
        """Encrypt data using AES-256 with Fernet"""
        key = EncryptionService._get_encryption_key()
        fernet = Fernet(key)
        encrypted_data = fernet.encrypt(data.encode())
        return base64.b64encode(encrypted_data).decode()

    @staticmethod
    def decrypt_data(encrypted_data: str) -> str:
        """Decrypt data using AES-256 with Fernet"""
        key = EncryptionService._get_encryption_key()
        fernet = Fernet(key)
        encrypted_bytes = base64.b64decode(encrypted_data.encode())
        decrypted_data = fernet.decrypt(encrypted_bytes)
        return decrypted_data.decode() 