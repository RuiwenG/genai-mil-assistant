"""Authentication module with bcrypt password hashing.

Stores user credentials as JSON files in data/users/.
Each user file contains: username, hashed password, and linked profile_id.
"""

import json
import bcrypt
from pathlib import Path

USERS_DIR = Path(__file__).parent / "data" / "users"
USERS_DIR.mkdir(parents=True, exist_ok=True)


def signup(username: str, password: str) -> dict:
    """Create a new user account. Returns user info (no password)."""
    username = username.strip().lower()
    if not username or not password:
        raise ValueError("Username and password are required")
    if len(password) < 4:
        raise ValueError("Password must be at least 4 characters")

    path = USERS_DIR / f"{username}.json"
    if path.exists():
        raise ValueError("Username already taken")

    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

    user = {
        "username": username,
        "password_hash": hashed.decode("utf-8"),
        "profile_id": None,
    }
    path.write_text(json.dumps(user, indent=2))

    return {"username": username, "profile_id": None}


def login(username: str, password: str) -> dict:
    """Verify credentials. Returns user info (no password) or raises."""
    username = username.strip().lower()
    path = USERS_DIR / f"{username}.json"
    if not path.exists():
        raise ValueError("Invalid username or password")

    user = json.loads(path.read_text())
    if not bcrypt.checkpw(password.encode("utf-8"), user["password_hash"].encode("utf-8")):
        raise ValueError("Invalid username or password")

    return {"username": user["username"], "profile_id": user.get("profile_id")}


def link_profile(username: str, profile_id: str) -> dict:
    """Link a profile_id to a user account."""
    username = username.strip().lower()
    path = USERS_DIR / f"{username}.json"
    if not path.exists():
        raise ValueError("User not found")

    user = json.loads(path.read_text())
    user["profile_id"] = profile_id
    path.write_text(json.dumps(user, indent=2))

    return {"username": user["username"], "profile_id": profile_id}


def get_user(username: str) -> dict | None:
    """Get user info by username (no password)."""
    username = username.strip().lower()
    path = USERS_DIR / f"{username}.json"
    if not path.exists():
        return None
    user = json.loads(path.read_text())
    return {"username": user["username"], "profile_id": user.get("profile_id")}
