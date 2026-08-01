"""
task_classifier.py
------------------
AI-powered classifier using Google Gemini API.

Replaces the old keyword-scoring system with a real AI that
understands the meaning and context of the extracted text.

Setup:
  1. Get your free API key from https://aistudio.google.com
  2. Paste it into GEMINI_API_KEY below (or set as environment variable)

Gemini free tier: 1,500 requests/day — plenty for personal use.
"""

import os
import json
import urllib.request
import urllib.error
from text_analyzer import analyze_text


# ─── Configuration ────────────────────────────────────────────────────────────

# Paste your Gemini API key here, OR set environment variable GEMINI_API_KEY
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyA77Aywzvknb1Kz5anxN6cwY7nNAPt7bzY")

# Gemini model to use — gemini-1.5-flash is fast and free
GEMINI_MODEL = "gemini-2.0-flash"

# API endpoint
GEMINI_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
)


# ─── Prompt Template ──────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an intelligent productivity assistant.
You analyze text extracted from screenshots and classify them into actionable items.

You MUST reply with ONLY a valid JSON object — no explanation, no markdown, no extra text.

JSON format:
{
  "category": "Task" or "Reminder" or "Note",
  "priority": "High" or "Medium" or "Low",
  "deadline": "detected date/time as a string, or null if none",
  "summary": "one short sentence summarizing what this is about",
  "suggested_action": "what the user should do next, starting with an emoji"
}

Classification rules:
- Task     → something that needs to be DONE (submit, pay, fix, complete, send, buy, install...)
- Reminder → an EVENT or APPOINTMENT (meeting, exam, birthday, interview, deadline, class...)
- Note     → purely informational, no action or event needed

Priority rules:
- High   → urgent language, today/tonight, overdue, or a hard deadline
- Medium → has a future deadline or is a scheduled event
- Low    → informational, no time pressure
"""


# ─── Gemini API Call ──────────────────────────────────────────────────────────

def _call_gemini(text: str) -> dict | None:
    """
    Send text to Gemini API and get back a classified JSON result.

    Args:
        text: The OCR-extracted text to classify

    Returns:
        Parsed dict from Gemini, or None if the call failed
    """
    if GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE":
        print("[Gemini] No API key set. Falling back to keyword classifier.")
        print("[Gemini] Add your key to task_classifier.py or set GEMINI_API_KEY env var.")
        return None

    # Build the request payload
    user_message = f"{SYSTEM_PROMPT}\n\nText to classify:\n\"\"\"\n{text}\n\"\"\""

    payload = json.dumps({
        "contents": [
            {
                "parts": [{"text": user_message}]
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 300,
        }
    }).encode("utf-8")

    req = urllib.request.Request(
        GEMINI_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            raw = json.loads(response.read().decode("utf-8"))

        # Extract text from Gemini response structure
        gemini_text = raw["candidates"][0]["content"]["parts"][0]["text"].strip()

        # Remove markdown code fences if present
        if gemini_text.startswith("```"):
            lines = gemini_text.split("\n")
            gemini_text = "\n".join(
                line for line in lines
                if not line.strip().startswith("```")
            )

        return json.loads(gemini_text)

    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        print(f"[Gemini] HTTP Error {e.code}: {error_body[:200]}")
        return None

    except urllib.error.URLError as e:
        print(f"[Gemini] Connection error: {e.reason}")
        return None

    except (KeyError, json.JSONDecodeError) as e:
        print(f"[Gemini] Failed to parse response: {e}")
        return None


# ─── Fallback Classifier (keyword-based) ─────────────────────────────────────

def _fallback_classify(text: str) -> dict:
    """
    Original keyword-based classifier used when Gemini is unavailable.
    Acts as a safety net so the app never fully breaks.
    """
    analysis = analyze_text(text)

    task_score = len(analysis['task_keywords']) * 2 + (1 if analysis['has_deadline'] else 0)
    reminder_score = (
        len(analysis['reminder_keywords']) * 2
        + (1 if analysis['dates'] else 0)
        + (1 if analysis['times'] else 0)
    )

    if task_score == 0 and reminder_score == 0:
        category = "Note"
    elif task_score >= reminder_score:
        category = "Task"
    else:
        category = "Reminder"

    if analysis['is_urgent'] or (category == "Task" and analysis['has_deadline']):
        priority = "High"
    elif category in ("Task", "Reminder"):
        priority = "Medium"
    else:
        priority = "Low"

    dt = analysis.get('detected_datetime', '')
    task_kw = analysis.get('task_keywords', [])
    reminder_kw = analysis.get('reminder_keywords', [])

    if category == "Task":
        verb = task_kw[0].capitalize() if task_kw else "Complete"
        action = f"📋 {verb} this by {dt}" if dt else f"📋 {verb} this task"
    elif category == "Reminder":
        event = reminder_kw[0].capitalize() if reminder_kw else "Event"
        action = f"🔔 Set a reminder for this {event} on {dt}" if dt else f"🔔 Add this {event} to your calendar"
    else:
        action = "📝 Save this as a reference note for later"

    return {
        'category': category,
        'priority': priority,
        'deadline': dt or None,
        'summary': text[:100],
        'suggested_action': action,
        '_source': 'fallback'
    }


# ─── Main Classify Function ───────────────────────────────────────────────────

def classify(text: str) -> dict:
    """
    Main classification function — uses Gemini AI, falls back to keywords.

    Args:
        text: Cleaned OCR-extracted text from a screenshot

    Returns:
        Classification result dict with keys:
          category, priority, suggested_action, deadline, analysis, summary
    """
    print("[Classifier] Sending text to Gemini AI...")

    gemini_result = _call_gemini(text)

    if gemini_result:
        print(f"[Classifier] Gemini result: {gemini_result.get('category')} / {gemini_result.get('priority')}")

        analysis = analyze_text(text)
        deadline = gemini_result.get('deadline') or analysis.get('detected_datetime')

        return {
            'category': gemini_result.get('category', 'Note'),
            'priority': gemini_result.get('priority', 'Low'),
            'suggested_action': gemini_result.get('suggested_action', '📝 Save as note'),
            'summary': gemini_result.get('summary', ''),
            'analysis': {
                **analysis,
                'detected_datetime': deadline
            },
            'scores': {'source': 'gemini'}
        }

    else:
        print("[Classifier] Using fallback keyword classifier.")
        fallback = _fallback_classify(text)
        analysis = analyze_text(text)

        return {
            'category': fallback['category'],
            'priority': fallback['priority'],
            'suggested_action': fallback['suggested_action'],
            'summary': fallback['summary'],
            'analysis': analysis,
            'scores': {'source': 'fallback'}
        }


def classify_batch(texts: list[str]) -> list[dict]:
    """Classify multiple texts in one go."""
    return [classify(text) for text in texts]
