"""
Cryptographic helpers for Dynamic QR Tokens:
- SHA-256 hashing for secure lookup & verification
- Fernet symmetric encryption for safe active-QR redisplay on page refresh
"""
import base64
import hashlib
import secrets

from cryptography.fernet import Fernet
from django.conf import settings


def generate_opaque_token() -> str:
    """Generate a 256-bit cryptographically secure URL-safe random token."""
    return secrets.token_urlsafe(32)


def hash_token(raw_token: str) -> str:
    """Return the 64-character lowercase SHA-256 hex digest of a raw token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _get_fernet() -> Fernet:
    key = getattr(settings, "QR_ENCRYPTION_KEY", "") or ""
    if key:
        fernet_key = key.encode("utf-8")
    else:
        # Derive a deterministic 32-byte Fernet key from SECRET_KEY when QR_ENCRYPTION_KEY is unset
        digest = hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest()
        fernet_key = base64.urlsafe_b64encode(digest)
    return Fernet(fernet_key)


def encrypt_token(raw_token: str) -> str:
    """Encrypt a raw QR token for temporary storage while the token is ACTIVE."""
    return _get_fernet().encrypt(raw_token.encode("utf-8")).decode("utf-8")


def decrypt_token(encrypted_token: str) -> str:
    """Decrypt a stored active QR token so the owning student can redisplay it."""
    return _get_fernet().decrypt(encrypted_token.encode("utf-8")).decode("utf-8")
