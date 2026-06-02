import json
import os
from typing import List, Dict

# Path to the JSON file storing opportunities
_STORAGE_FILE = os.path.join(os.path.dirname(__file__), "opportunities.json")


def load_opportunities() -> List[Dict]:
    """Load opportunities from the JSON storage file.

    Returns an empty list if the file does not exist or cannot be parsed.
    """
    if not os.path.exists(_STORAGE_FILE):
        return []
    try:
        with open(_STORAGE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
    except Exception:
        # If any error occurs (e.g., malformed JSON), return empty list
        return []
    return []


def save_opportunities(opportunities: List[Dict]) -> None:
    """Save a list of opportunity dictionaries to the JSON storage file.

    Overwrites any existing data.
    """
    try:
        with open(_STORAGE_FILE, "w", encoding="utf-8") as f:
            json.dump(opportunities, f, ensure_ascii=False, indent=2)
    except Exception as e:
        # Log to console – in production you might use proper logging
        print(f"[storage] Failed to save opportunities: {e}")


_USERS_FILE = os.path.join(os.path.dirname(__file__), "users.json")


def load_users() -> List[Dict]:
    """Load registered users from the JSON storage file."""
    if not os.path.exists(_USERS_FILE):
        return []
    try:
        with open(_USERS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
    except Exception:
        return []
    return []


def save_users(users: List[Dict]) -> None:
    """Save the list of registered users to the JSON storage file."""
    try:
        with open(_USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[storage] Failed to save users: {e}")
