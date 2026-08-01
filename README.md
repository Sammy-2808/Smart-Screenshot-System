# 📸 Smart Screenshot-to-Action System

A Python productivity tool that automatically converts screenshot images into **tasks**, **reminders**, or **notes** using OCR and intelligent text analysis.

---

## 🎯 What It Does

| Input | Output |
|-------|--------|
| Screenshot of an assignment deadline | 📋 **Task** with deadline date |
| Screenshot of a meeting invite | 🔔 **Reminder** with date/time |
| Screenshot of an article or info | 📝 **Note** for reference |

---

## 🗂 Project Structure

```
smart_screenshot_system/
├── main.py             # Entry point — menu, CLI, pipeline orchestration
├── ocr_engine.py       # OCR using pytesseract + OpenCV image preprocessing
├── text_analyzer.py    # Detect dates, times, keywords, deadlines
├── task_classifier.py  # Classify text → Task / Reminder / Note
├── storage.py          # Save/load items from JSON database
├── utils.py            # Text cleaning, display helpers, demo image generator
└── README.md           # This file
```

---

## ⚙️ Requirements

### System
- Python 3.10+
- **Tesseract OCR** (must be installed separately)

### Install Tesseract

**Ubuntu / Debian:**
```bash
sudo apt install tesseract-ocr
```

**macOS:**
```bash
brew install tesseract
```

**Windows:**
Download installer from: https://github.com/UB-Mannheim/tesseract/wiki

### Python Libraries
```bash
pip install pytesseract opencv-python pillow
```

---

## 🚀 Usage

### Option 1 — Interactive Menu
```bash
python main.py
```

### Option 2 — Process a Specific Image
```bash
python main.py --image path/to/screenshot.png
```

### Option 3 — Run the Built-in Demo
```bash
python main.py --demo
```

### Option 4 — View Saved Items
```bash
python main.py --list           # All items
python main.py --list Task      # Only Tasks
python main.py --list Reminder  # Only Reminders
python main.py --list Note      # Only Notes
```

---

## 🔄 How the Pipeline Works

```
Screenshot Image
      ↓
[ocr_engine.py]
  OpenCV preprocessing (grayscale → denoise → threshold)
  pytesseract OCR → raw text
      ↓
[utils.py]
  Clean text (remove noise, fix spacing)
      ↓
[text_analyzer.py]
  Detect: dates, times, deadlines
  Find keywords: submit, meeting, exam, pay…
      ↓
[task_classifier.py]
  Score task vs reminder signals
  Pick category + priority + suggested action
      ↓
[storage.py]
  Save to screenshot_actions.json
      ↓
Display result + list view
```

---

## 📦 Output Format (JSON Database)

Each saved item looks like this:
```json
{
  "id": "a1b2c3d4",
  "text": "Submit your Python project before 25 March 11:59 PM",
  "category": "Task",
  "priority": "High",
  "deadline": "25 March, 11:59 PM",
  "suggested_action": "📋 Submit this by 25 March, 11:59 PM",
  "created_at": "2024-03-20 09:30:00"
}
```

---

## 🧪 Demo Examples

The `--demo` flag processes 4 built-in examples:

1. **Assignment Deadline** → Task (High Priority)
2. **Team Meeting** → Reminder (Medium Priority)  
3. **Invoice Payment** → Task (High Priority, Urgent)
4. **News Article** → Note (Low Priority)

---

## 🔑 Keyword Detection

| Category | Keywords Detected |
|----------|-------------------|
| **Task** | submit, complete, finish, pay, buy, fix, send, upload… |
| **Reminder** | meeting, exam, appointment, interview, birthday, deadline… |
| **Urgency** | urgent, asap, today, critical, overdue, last chance… |

---

## 📝 Notes for Students

- **OCR accuracy** depends heavily on image quality. Clear, high-contrast screenshots work best.
- The JSON database (`screenshot_actions.json`) is created automatically in the project folder.
- You can extend the keyword lists in `text_analyzer.py` to improve detection.
- The classification uses a simple **scoring system** — extend it in `task_classifier.py` for more accuracy.
