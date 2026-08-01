"""
text_analyzer.py
----------------
Analyzes extracted text to detect:
- Dates and times
- Deadlines
- Keywords that indicate action or events
"""

import re
from datetime import datetime, date
from typing import Optional


# ─── Keyword Lists ────────────────────────────────────────────────────────────

# Action words that suggest a TASK (something needs to be DONE)
TASK_KEYWORDS = [
    "submit", "complete", "finish", "do", "send", "upload", "pay",
    "buy", "fix", "resolve", "write", "prepare", "review", "update",
    "fill", "register", "confirm", "attend", "call", "email", "download",
    "install", "create", "build", "check", "verify", "approve", "sign"
]

# Event/appointment words that suggest a REMINDER
REMINDER_KEYWORDS = [
    "meeting", "appointment", "exam", "interview", "event", "conference",
    "seminar", "webinar", "birthday", "anniversary", "deadline", "due",
    "schedule", "class", "lecture", "session", "ceremony", "presentation",
    "demo", "call", "standup", "sync", "huddle"
]

# Urgency words that raise the priority of any category
URGENCY_KEYWORDS = [
    "urgent", "asap", "immediately", "critical", "important",
    "today", "tonight", "now", "overdue", "last chance", "final"
]


# ─── Date / Time Regex Patterns ───────────────────────────────────────────────

DATE_PATTERNS = [
    # e.g. 25 March, 25 March 2024, March 25, March 25 2024
    r'\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|'
    r'September|October|November|December)\s*(\d{4})?\b',

    r'\b(January|February|March|April|May|June|July|August|'
    r'September|October|November|December)\s+(\d{1,2}),?\s*(\d{4})?\b',

    # e.g. 25/03/2024, 03-25-2024, 2024-03-25
    r'\b(\d{1,2})[\/\-\.](\d{1,2})[\/\-\.](\d{2,4})\b',
    r'\b(\d{4})[\/\-\.](\d{1,2})[\/\-\.](\d{1,2})\b',

    # Relative dates
    r'\b(today|tomorrow|yesterday|next\s+\w+|this\s+\w+)\b',

    # Days of week
    r'\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b',
]

TIME_PATTERNS = [
    # e.g. 11:59 PM, 9:00 AM, 23:00
    r'\b(\d{1,2}):(\d{2})\s*(AM|PM|am|pm)?\b',
    # e.g. 11PM, 9am
    r'\b(\d{1,2})\s*(AM|PM|am|pm)\b',
    # Descriptive
    r'\b(midnight|noon|morning|afternoon|evening|night)\b',
]

DEADLINE_PATTERNS = [
    r'\bbefore\b',
    r'\bby\b',
    r'\bdue\b',
    r'\bdeadline\b',
    r'\bno later than\b',
    r'\bbefore\s+\d',
    r'\buntil\b',
]


# ─── Analysis Functions ───────────────────────────────────────────────────────

def find_dates(text: str) -> list[str]:
    """
    Search for date patterns in the text.
    
    Args:
        text: Cleaned OCR text
    
    Returns:
        List of date strings found (e.g. ["25 March", "2024-03-25"])
    """
    found = []
    for pattern in DATE_PATTERNS:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            if isinstance(match, tuple):
                # Join non-empty parts of the tuple
                date_str = ' '.join(part for part in match if part).strip()
            else:
                date_str = match.strip()
            if date_str and date_str not in found:
                found.append(date_str)
    return found


def find_times(text: str) -> list[str]:
    """
    Search for time patterns in the text.
    
    Args:
        text: Cleaned OCR text
    
    Returns:
        List of time strings found (e.g. ["11:59 PM", "9am"])
    """
    found = []
    for pattern in TIME_PATTERNS:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            if isinstance(match, tuple):
                time_str = ' '.join(part for part in match if part).strip()
            else:
                time_str = match.strip()
            if time_str and time_str not in found:
                found.append(time_str)
    return found


def has_deadline(text: str) -> bool:
    """
    Check if the text contains any deadline-related phrases.
    
    Returns:
        True if deadline language is detected
    """
    for pattern in DEADLINE_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False


def find_keywords(text: str) -> dict:
    """
    Scan text for task keywords, reminder keywords, and urgency words.
    
    Returns:
        Dictionary with:
          - 'task_keywords': list of matched task words
          - 'reminder_keywords': list of matched reminder words
          - 'urgency_keywords': list of matched urgency words
    """
    text_lower = text.lower()
    results = {
        'task_keywords': [],
        'reminder_keywords': [],
        'urgency_keywords': []
    }

    for kw in TASK_KEYWORDS:
        # Use word boundary to avoid partial matches (e.g. "submit" but not "submittal")
        if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
            results['task_keywords'].append(kw)

    for kw in REMINDER_KEYWORDS:
        if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
            results['reminder_keywords'].append(kw)

    for kw in URGENCY_KEYWORDS:
        if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
            results['urgency_keywords'].append(kw)

    return results


def analyze_text(text: str) -> dict:
    """
    Master analysis function — runs all detectors on the extracted text.
    
    Args:
        text: Cleaned text from OCR
    
    Returns:
        A comprehensive analysis dictionary with all detected information
    """
    dates = find_dates(text)
    times = find_times(text)
    keywords = find_keywords(text)
    deadline_present = has_deadline(text)

    # Build a human-readable datetime string from detected parts
    detected_datetime = None
    if dates or times:
        parts = []
        if dates:
            parts.append(dates[0])   # Use first detected date
        if times:
            parts.append(times[0])   # Use first detected time
        detected_datetime = ', '.join(parts)

    return {
        'dates': dates,
        'times': times,
        'task_keywords': keywords['task_keywords'],
        'reminder_keywords': keywords['reminder_keywords'],
        'urgency_keywords': keywords['urgency_keywords'],
        'has_deadline': deadline_present,
        'detected_datetime': detected_datetime,
        'is_urgent': len(keywords['urgency_keywords']) > 0
    }
