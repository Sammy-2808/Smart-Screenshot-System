"""
main.py
-------
Smart Screenshot-to-Action System
==================================
Entry point for the application.

Usage:
  python main.py                        → Interactive menu
  python main.py --image path/to/img   → Process a specific image
  python main.py --demo                → Run built-in demo
  python main.py --list                → Show all saved items
  python main.py --list Task           → Show only Tasks
"""

import sys
import os
import argparse

# Import our custom modules
from ocr_engine import extract_text
from task_classifier import classify
from storage import save_item, get_all_items, get_items_by_category, get_stats, delete_item
from utils import (
    clean_text, validate_image_path, print_header,
    print_result, print_item_list, create_demo_image, truncate_text
)


# ─── Core Processing Pipeline ─────────────────────────────────────────────────

def process_screenshot(image_path: str, auto_save: bool = True) -> dict | None:
    """
    Full pipeline: image → OCR → analysis → classification → storage.
    
    Args:
        image_path: Path to the screenshot PNG/JPG file
        auto_save:  Whether to automatically save the result to the database
    
    Returns:
        Result dictionary, or None if processing failed
    """
    print_header("Processing Screenshot")
    print(f"📁 Image: {image_path}\n")

    # ── Step 1: Validate the image ──────────────────────────────────────────
    is_valid, error = validate_image_path(image_path)
    if not is_valid:
        print(f"❌ Error: {error}")
        return None

    # ── Step 2: Extract text via OCR ─────────────────────────────────────────
    print("🔍 Running OCR text extraction...")
    raw_text = extract_text(image_path)
    cleaned = clean_text(raw_text)

    if not cleaned:
        print("⚠️  No text could be extracted from this image.")
        print("    Make sure the image contains readable text.")
        return None

    print(f"\n📄 Extracted Text:\n{'─'*40}")
    print(cleaned)
    print('─' * 40)

    # ── Step 3: Classify the text ────────────────────────────────────────────
    print("\n🧠 Analyzing and classifying...")
    result = classify(cleaned)

    # ── Step 4: Display results ──────────────────────────────────────────────
    print_header("Classification Result")
    print_result(result)

    # ── Step 5: Save to database ─────────────────────────────────────────────
    if auto_save:
        analysis = result['analysis']
        saved = save_item(
            text=cleaned,
            category=result['category'],
            priority=result['priority'],
            suggested_action=result['suggested_action'],
            deadline=analysis.get('detected_datetime')
        )
        print(f"\n✅ Saved to database with ID: {saved['id']}")

    return result


# ─── Demo Mode ────────────────────────────────────────────────────────────────

def run_demo():
    """
    Run a demonstration with several example screenshot texts.
    Creates fake screenshot images and processes them.
    """
    print_header("🎬 Demo Mode — Smart Screenshot-to-Action System")

    demo_examples = [
        {
            "label": "Example 1 — Assignment Deadline",
            "text": (
                "CS101 Assignment 3\n"
                "Submit your Python project before 25 March 11:59 PM\n"
                "Upload to the student portal\n"
                "Late submissions will not be accepted"
            )
        },
        {
            "label": "Example 2 — Team Meeting",
            "text": (
                "Weekly Team Standup\n"
                "Meeting scheduled for Monday 9:00 AM\n"
                "Conference Room B\n"
                "Agenda: Sprint review and planning"
            )
        },
        {
            "label": "Example 3 — Invoice Reminder",
            "text": (
                "Invoice #4521\n"
                "Please pay before 30 March 2024\n"
                "Amount due: $250.00\n"
                "Urgent: Overdue accounts will be charged a late fee"
            )
        },
        {
            "label": "Example 4 — News Article (Note)",
            "text": (
                "Python 3.13 Released\n"
                "The Python Software Foundation announced a new version.\n"
                "Key improvements include faster startup and better error messages.\n"
                "Available for download at python.org"
            )
        }
    ]

    results = []

    for i, example in enumerate(demo_examples):
        print(f"\n{'═'*60}")
        print(f"  {example['label']}")
        print('═' * 60)

        # Create a demo image from the text
        img_path = f"demo_screenshot_{i+1}.png"
        create_demo_image(example['text'], img_path)

        # Process the demo image
        result = process_screenshot(img_path, auto_save=True)
        if result:
            results.append(result)

        # Clean up the demo image
        if os.path.exists(img_path):
            os.remove(img_path)

    # Show the saved list after demo
    print_header("📦 All Saved Items (After Demo)")
    show_all_items()


# ─── List / View Items ────────────────────────────────────────────────────────

def show_all_items(category_filter: str = None):
    """
    Display stored items, optionally filtered by category.
    
    Args:
        category_filter: 'Task', 'Reminder', or 'Note' (None = show all)
    """
    if category_filter:
        items = get_items_by_category(category_filter)
        print_header(f"📋 Stored Items — Category: {category_filter}")
    else:
        items = get_all_items()
        print_header("📋 All Stored Items")

    # Show summary stats
    stats = get_stats()
    print(f"  Total: {stats['total']}  |  Tasks: {stats['Task']}  |  "
          f"Reminders: {stats['Reminder']}  |  Notes: {stats['Note']}\n")

    print_item_list(items)


# ─── Interactive Menu ─────────────────────────────────────────────────────────

def interactive_menu():
    """
    Text-based interactive menu for users who prefer guided operation.
    """
    print_header("🖥️  Smart Screenshot-to-Action System")
    print("  Automatically converts screenshots into tasks, reminders, and notes.\n")

    while True:
        print("\n┌─────────────────────────────┐")
        print("│         MAIN MENU           │")
        print("├─────────────────────────────┤")
        print("│  1. Process a screenshot    │")
        print("│  2. Run demo examples       │")
        print("│  3. View all saved items    │")
        print("│  4. Filter by category      │")
        print("│  5. Delete an item          │")
        print("│  6. Exit                    │")
        print("└─────────────────────────────┘")

        choice = input("\nEnter choice (1-6): ").strip()

        if choice == '1':
            path = input("Enter image path (PNG/JPG): ").strip()
            if path:
                process_screenshot(path)
            else:
                print("No path entered.")

        elif choice == '2':
            run_demo()

        elif choice == '3':
            show_all_items()

        elif choice == '4':
            print("\nCategories: Task, Reminder, Note")
            cat = input("Enter category: ").strip().capitalize()
            if cat in ('Task', 'Reminder', 'Note'):
                show_all_items(cat)
            else:
                print("Invalid category.")

        elif choice == '5':
            show_all_items()
            item_id = input("Enter item ID to delete: ").strip()
            if item_id:
                delete_item(item_id)

        elif choice == '6':
            print("\n👋 Goodbye!\n")
            break

        else:
            print("Invalid choice. Please enter 1–6.")


# ─── Main Entry Point ─────────────────────────────────────────────────────────

def main():
    """Parse command-line arguments and route to the appropriate function."""

    parser = argparse.ArgumentParser(
        description="Smart Screenshot-to-Action System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py --demo\n"
            "  python main.py --image screenshot.png\n"
            "  python main.py --list\n"
            "  python main.py --list Task\n"
        )
    )

    parser.add_argument(
        '--image', '-i',
        type=str,
        help='Path to a screenshot image to process'
    )
    parser.add_argument(
        '--demo', '-d',
        action='store_true',
        help='Run the built-in demonstration'
    )
    parser.add_argument(
        '--list', '-l',
        nargs='?',
        const='all',
        metavar='CATEGORY',
        help='List saved items (optionally filter by: Task, Reminder, Note)'
    )

    args = parser.parse_args()

    if args.demo:
        run_demo()

    elif args.image:
        process_screenshot(args.image)

    elif args.list:
        category = None if args.list == 'all' else args.list
        show_all_items(category)

    else:
        # No arguments → launch interactive menu
        interactive_menu()


if __name__ == "__main__":
    main()
