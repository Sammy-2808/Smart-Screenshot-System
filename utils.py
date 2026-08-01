"""
utils.py
--------
Utility functions used across the project:
  - Text cleaning
  - Console display helpers
  - Image validation
  - Demo image generator (for testing without a real screenshot)
"""

import re
import os
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont


# ─── Text Cleaning ────────────────────────────────────────────────────────────

def clean_text(raw_text: str) -> str:
    """
    Clean and normalize raw OCR output.
    OCR often produces extra spaces, weird characters, and broken lines.
    
    Args:
        raw_text: The raw string returned by pytesseract
    
    Returns:
        A cleaned, readable string
    """
    if not raw_text:
        return ""

    # Remove non-printable characters (but keep standard punctuation)
    text = re.sub(r'[^\x20-\x7E\n]', '', raw_text)

    # Replace multiple spaces/tabs with a single space
    text = re.sub(r'[ \t]+', ' ', text)

    # Remove lines that are just whitespace or single characters (OCR noise)
    lines = text.split('\n')
    cleaned_lines = [
        line.strip()
        for line in lines
        if len(line.strip()) > 1   # Skip empty or single-char lines
    ]

    # Rejoin and strip extra blank lines
    text = '\n'.join(cleaned_lines)
    text = re.sub(r'\n{3,}', '\n\n', text)   # Max 2 consecutive blank lines

    return text.strip()


def truncate_text(text: str, max_chars: int = 200) -> str:
    """
    Truncate long text for display purposes.
    
    Args:
        text:      The full text string
        max_chars: Maximum characters to show
    
    Returns:
        Truncated string with "..." appended if needed
    """
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rstrip() + "..."


# ─── Validation ───────────────────────────────────────────────────────────────

def validate_image_path(image_path: str) -> tuple[bool, str]:
    """
    Check that the provided path points to a valid, supported image file.
    
    Args:
        image_path: File path to validate
    
    Returns:
        Tuple of (is_valid: bool, error_message: str)
        error_message is empty string if valid
    """
    # Check file exists
    if not os.path.exists(image_path):
        return False, f"File not found: {image_path}"

    # Check file extension
    supported = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp'}
    _, ext = os.path.splitext(image_path.lower())
    if ext not in supported:
        return False, f"Unsupported format '{ext}'. Supported: {', '.join(supported)}"

    # Check it's a valid image (try opening with PIL)
    try:
        with Image.open(image_path) as img:
            img.verify()   # Checks for corruption
        return True, ""
    except Exception as e:
        return False, f"Invalid or corrupted image: {e}"


# ─── Console Display ──────────────────────────────────────────────────────────

def print_header(title: str):
    """Print a formatted section header to the console."""
    width = 60
    print("\n" + "═" * width)
    print(f"  {title}")
    print("═" * width)


def print_result(result: dict):
    """
    Pretty-print a classification result to the console.
    
    Args:
        result: The dict returned by task_classifier.classify()
    """
    analysis = result.get('analysis', {})
    category = result.get('category', 'Note')
    priority = result.get('priority', 'Low')

    # Category emoji
    emoji_map = {'Task': '📋', 'Reminder': '🔔', 'Note': '📝'}
    emoji = emoji_map.get(category, '📝')

    # Priority color codes (ANSI — works in most terminals)
    priority_colors = {
        'High':   '\033[91m',   # Red
        'Medium': '\033[93m',   # Yellow
        'Low':    '\033[92m',   # Green
    }
    reset = '\033[0m'
    color = priority_colors.get(priority, '')

    print(f"\n{emoji}  Category    : {color}{category}{reset}")
    print(f"⚡  Priority    : {color}{priority}{reset}")
    print(f"📅  Deadline    : {analysis.get('detected_datetime', 'None detected')}")
    print(f"💡  Action      : {result.get('suggested_action', '')}")

    if analysis.get('task_keywords'):
        print(f"🔑  Task Words  : {', '.join(analysis['task_keywords'])}")
    if analysis.get('reminder_keywords'):
        print(f"📆  Event Words : {', '.join(analysis['reminder_keywords'])}")
    if analysis.get('urgency_keywords'):
        print(f"🚨  Urgency     : {', '.join(analysis['urgency_keywords'])}")


def print_item_list(items: list[dict]):
    """
    Display a list of stored items in a clean table format.
    
    Args:
        items: List of item dicts from storage
    """
    if not items:
        print("\n  (No items found)\n")
        return

    print(f"\n{'ID':^10} {'Category':^12} {'Priority':^10} {'Deadline':^22} {'Created':^20}")
    print("─" * 78)

    for item in items:
        print(
            f"{item.get('id', '?'):^10} "
            f"{item.get('category', '?'):^12} "
            f"{item.get('priority', '?'):^10} "
            f"{item.get('deadline', 'None')[:22]:^22} "
            f"{item.get('created_at', '?')[:20]:^20}"
        )
        # Show truncated text below each row
        text_preview = truncate_text(item.get('text', ''), 70)
        print(f"  └─ {text_preview}")
        print()


# ─── Demo Image Generator ─────────────────────────────────────────────────────

def create_demo_image(text: str, output_path: str = "demo_screenshot.png") -> str:
    """
    Generate a simple white image with black text for demonstration.
    This simulates a real screenshot so users can test the system
    without needing an actual screenshot image.
    
    Args:
        text:        The text to write into the fake screenshot
        output_path: Where to save the generated image
    
    Returns:
        The path to the saved image
    """
    # Create a white canvas (800×300 pixels)
    width, height = 800, 300
    img = Image.new('RGB', (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Try to use a nice font, fall back to default if unavailable
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    except (IOError, AttributeError):
        font = ImageFont.load_default()

    # Draw each line of text
    margin = 30
    y_pos = margin
    line_height = 35

    for line in text.split('\n'):
        draw.text((margin, y_pos), line.strip(), fill=(30, 30, 30), font=font)
        y_pos += line_height
        if y_pos > height - margin:
            break   # Don't draw outside the canvas

    img.save(output_path)
    print(f"[Utils] Demo image saved: {output_path}")
    return output_path


def format_timestamp(dt: datetime = None) -> str:
    """
    Format a datetime object as a readable string.
    
    Args:
        dt: datetime object (defaults to now)
    
    Returns:
        Formatted string like "2024-03-25 11:59 PM"
    """
    if dt is None:
        dt = datetime.now()
    return dt.strftime("%Y-%m-%d %I:%M %p")
