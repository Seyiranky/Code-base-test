import logging
from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings

log = logging.getLogger(__name__)


class EncryptionService:
    """Service for encrypting and decrypting sensitive data using Fernet."""

    def __init__(self):
        encryption_key = getattr(settings, "ENCRYPTION_KEY", None)

        if not encryption_key:
            log.warning(
                "ENCRYPTION_KEY is not configured. "
                "Encryption features will be disabled."
            )
            self.cipher = None
            return

        try:
            self.cipher = Fernet(encryption_key.encode())
        except Exception as exc:
            log.critical(f"Failed to initialize encryption service: {exc}")
            self.cipher = None

    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext string."""
        if not self.cipher:
            log.warning("Encryption service not initialized, returning plaintext")
            return plaintext
        
        if plaintext is None:
            raise ValueError("Cannot encrypt None value")

        try:
            token = self.cipher.encrypt(str(plaintext).encode())
            return token.decode()
        except Exception as exc:
            log.exception(f"Encryption operation failed: {exc}")
            return plaintext

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt ciphertext string."""
        if not self.cipher:
            log.warning("Encryption service not initialized, returning ciphertext")
            return ciphertext
        
        if ciphertext is None:
            raise ValueError("Cannot decrypt None value")

        try:
            value = self.cipher.decrypt(ciphertext.encode())
            return value.decode()
        except InvalidToken:
            log.warning("Attempted to decrypt invalid or tampered token")
            return ciphertext
        except Exception as exc:
            log.exception(f"Decryption operation failed: {exc}")
            return ciphertext

    def encrypt_dict(self, data: dict, fields: list) -> dict:
        """Encrypt specified fields in a dictionary."""
        result = data.copy()

        for field in fields:
            value = result.get(field)
            if value:
                result[field] = self.encrypt(value)

        return result

    def decrypt_dict(self, data: dict, fields: list) -> dict:
        """Decrypt specified fields in a dictionary."""
        result = data.copy()

        for field in fields:
            value = result.get(field)
            if value:
                result[field] = self.decrypt(value)

        return result


encryption_service = EncryptionService()