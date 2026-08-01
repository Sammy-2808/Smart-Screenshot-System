"""
storage.py
----------
Handles saving and loading classified items to/from a local JSON file.
Each item stored includes:
  - id           : unique identifier
  - text         : extracted OCR text
  - category     : Task / Reminder / Note
  - priority     : High / Medium / Low
  - deadline     : detected date/time string (if any)
  - suggested_action: what to do
  - created_at   : timestamp when item was added
"""

import json
import os
import uuid
from datetime import datetime
from typing import Optional


# ─── Config ───────────────────────────────────────────────────────────────────

DEFAULT_DB_PATH = "screenshot_actions.json"


# ─── Helper Functions ─────────────────────────────────────────────────────────

def _load_database(db_path: str) -> list[dict]:
    """
    Load all items from the JSON file.
    Returns an empty list if the file doesn't exist or is malformed.
    """
    if not os.path.exists(db_path):
        return []
    try:
        with open(db_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # Ensure data is a list
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, IOError):
        print(f"[Storage Warning] Could not read {db_path}. Starting fresh.")
        return []


def _save_database(items: list[dict], db_path: str) -> bool:
    """
    Save all items to the JSON file (pretty-printed for readability).
    
    Returns:
        True if saved successfully, False otherwise
    """
    try:
        with open(db_path, 'w', encoding='utf-8') as f:
            json.dump(items, f, indent=2, ensure_ascii=False)
        return True
    except IOError as e:
        print(f"[Storage Error] Could not write to {db_path}: {e}")
        return False


# ─── Public API ───────────────────────────────────────────────────────────────

def save_item(
    text: str,
    category: str,
    priority: str,
    suggested_action: str,
    deadline: Optional[str] = None,
    db_path: str = DEFAULT_DB_PATH
) -> dict:
    """
    Save a new classified item to the JSON database.
    
    Args:
        text:             The OCR-extracted text
        category:         Task / Reminder / Note
        priority:         High / Medium / Low
        suggested_action: Human-readable action suggestion
        deadline:         Detected date/time string (optional)
        db_path:          Path to the JSON file
    
    Returns:
        The newly created item dict (with its generated ID)
    """
    items = _load_database(db_path)

    # Build the new item record
    new_item = {
        "id": str(uuid.uuid4())[:8],   # Short unique ID (first 8 chars)
        "text": text.strip(),
        "category": category,
        "priority": priority,
        "deadline": deadline if deadline else "No deadline detected",
        "suggested_action": suggested_action,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    items.append(new_item)
    _save_database(items, db_path)

    print(f"[Storage] Item saved with ID: {new_item['id']}")
    return new_item


def get_all_items(db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    """
    Retrieve all stored items from the database.
    
    Returns:
        List of item dicts, most recent first
    """
    items = _load_database(db_path)
    # Sort by created_at descending (newest first)
    return sorted(items, key=lambda x: x.get('created_at', ''), reverse=True)


def get_items_by_category(
    category: str,
    db_path: str = DEFAULT_DB_PATH
) -> list[dict]:
    """
    Filter items by category (Task / Reminder / Note).
    
    Args:
        category: The category to filter by
        db_path:  Path to the JSON database file
    
    Returns:
        Filtered list of items
    """
    all_items = get_all_items(db_path)
    return [item for item in all_items if item.get('category') == category]


def get_item_by_id(item_id: str, db_path: str = DEFAULT_DB_PATH) -> Optional[dict]:
    """
    Find a single item by its short ID.
    
    Returns:
        The item dict, or None if not found
    """
    all_items = _load_database(db_path)
    for item in all_items:
        if item.get('id') == item_id:
            return item
    return None


def delete_item(item_id: str, db_path: str = DEFAULT_DB_PATH) -> bool:
    """
    Remove an item from the database by its ID.
    
    Returns:
        True if deleted, False if not found
    """
    items = _load_database(db_path)
    original_count = len(items)
    items = [item for item in items if item.get('id') != item_id]

    if len(items) == original_count:
        print(f"[Storage] Item {item_id} not found.")
        return False

    _save_database(items, db_path)
    print(f"[Storage] Item {item_id} deleted.")
    return True


def clear_database(db_path: str = DEFAULT_DB_PATH) -> bool:
    """
    Delete all items from the database (use with caution!).
    
    Returns:
        True if cleared successfully
    """
    return _save_database([], db_path)


def get_stats(db_path: str = DEFAULT_DB_PATH) -> dict:
    """
    Get a summary count of items by category.
    
    Returns:
        Dictionary like {'total': 5, 'Task': 2, 'Reminder': 1, 'Note': 2}
    """
    items = _load_database(db_path)
    stats = {'total': len(items), 'Task': 0, 'Reminder': 0, 'Note': 0}
    for item in items:
        cat = item.get('category', 'Note')
        if cat in stats:
            stats[cat] += 1
    return stats
