"""Utilities for generating, hashing, and verifying zAPI API keys."""

from __future__ import annotations

import hashlib
import secrets

# Length for generated API keys in bytes before hex encoding.
_RAW_KEY_BYTES = 32


def generate_api_key() -> str:
    """Return a cryptographically secure raw API key string."""
    return secrets.token_hex(_RAW_KEY_BYTES)


def hash_api_key(raw_key: str) -> str:
    """Hash an API key using SHA-256 and return the hex digest."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def verify_api_key(raw_key: str, key_hash: str) -> bool:
    """Check whether the provided raw key matches the stored hash."""
    expected_hash = hash_api_key(raw_key)
    return secrets.compare_digest(expected_hash, key_hash)


