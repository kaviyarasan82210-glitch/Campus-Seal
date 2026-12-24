"""Secure password hashing helpers using Argon2id."""

from pwdlib import PasswordHash

# Uses Argon2id with safe modern defaults from pwdlib.
_password_hasher = PasswordHash.recommended()


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password with Argon2id before storing it in the database."""
    if not plain_password:
        raise ValueError("Password cannot be empty.")
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against its stored Argon2id hash."""
    if not plain_password or not hashed_password:
        return False
    return _password_hasher.verify(plain_password, hashed_password)
