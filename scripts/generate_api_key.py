#!/usr/bin/env python3
"""CLI utility to generate and persist zAPI API keys."""

from __future__ import annotations

import argparse
import sys

from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal
from app.models.api_key import ApiKey
from app.services.auth import generate_api_key, hash_api_key


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a zAPI API key.")
    parser.add_argument(
        "--label",
        type=str,
        help="Optional label to help identify the API key.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    raw_key = generate_api_key()
    key_hash = hash_api_key(raw_key)

    session = SessionLocal()
    try:
        api_key = ApiKey(key_hash=key_hash, label=args.label)
        session.add(api_key)
        session.commit()
        session.refresh(api_key)
    except SQLAlchemyError as exc:
        session.rollback()
        print(f"Failed to store API key: {exc}", file=sys.stderr)
        return 1
    finally:
        session.close()

    print("API key generated successfully!")
    print(f"Key ID: {api_key.id}")
    if args.label:
        print(f"Label: {args.label}")
    print("\nWARNING: Save this key securely. It will not be shown again.")
    print(raw_key)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())


