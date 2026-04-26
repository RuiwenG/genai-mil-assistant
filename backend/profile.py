"""Layer 1: User/Unit Profile Management.

Stores persistent profiles so the assistant knows who it's talking to.
Profiles are stored as JSON files in data/profiles/.
"""

import json
import uuid
from pathlib import Path

PROFILES_DIR = Path(__file__).parent / "data" / "profiles"
PROFILES_DIR.mkdir(parents=True, exist_ok=True)


def create_profile(profile_data: dict) -> dict:
    """Create a new user profile and persist it."""
    profile_id = str(uuid.uuid4())[:8]
    profile = {
        "id": profile_id,
        "branch": profile_data.get("branch", ""),
        "rank": profile_data.get("rank", ""),
        "role": profile_data.get("role", ""),
        "installation": profile_data.get("installation", ""),
        "unit": profile_data.get("unit", ""),
        "mos": profile_data.get("mos", ""),
        "additional_context": profile_data.get("additional_context", ""),
    }
    _save_profile(profile_id, profile)
    return profile


def get_profile(profile_id: str) -> dict | None:
    """Load a profile by ID."""
    path = PROFILES_DIR / f"{profile_id}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text())


def update_profile(profile_id: str, updates: dict) -> dict | None:
    """Update an existing profile."""
    profile = get_profile(profile_id)
    if not profile:
        return None
    for key, val in updates.items():
        if key in profile and key != "id":
            profile[key] = val
    _save_profile(profile_id, profile)
    return profile


def list_profiles() -> list[dict]:
    """List all stored profiles."""
    profiles = []
    for path in PROFILES_DIR.glob("*.json"):
        profiles.append(json.loads(path.read_text()))
    return profiles


def delete_profile(profile_id: str) -> bool:
    """Delete a profile."""
    path = PROFILES_DIR / f"{profile_id}.json"
    if path.exists():
        path.unlink()
        return True
    return False


def _save_profile(profile_id: str, profile: dict):
    """Write profile to disk."""
    path = PROFILES_DIR / f"{profile_id}.json"
    path.write_text(json.dumps(profile, indent=2))
