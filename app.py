"""
app.py
------
Flask web application for the Smart Screenshot-to-Action System.
Run with: python app.py
Then open: http://localhost:5000
"""

import os
import uuid
from flask import Flask, request, jsonify, Response
from werkzeug.utils import secure_filename

from ocr_engine import extract_text
from task_classifier import classify
from storage import save_item, get_all_items, get_items_by_category, get_stats, delete_item
from utils import clean_text, validate_image_path

app = Flask(__name__)

# ─── Config ───────────────────────────────────────────────────────────────────
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'webp'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ─── HTML Template ────────────────────────────────────────────────────────────
HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SnapAction — Screenshot to Action</title>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<<style>
  :root {
    --bg:       #0d1117;
    --surface:  #161b22;
    --surface2: #1c2128;
    --border:   #2d333b;
    --border2:  #373e47;
    --text:     #cdd9e5;
    --muted:    #768390;
    --faint:    #444c56;

    --teal:     #2ea9a1;
    --teal-glow:rgba(46,169,161,0.15);
    --amber:    #d4a72c;
    --rose:     #e5534b;
    --slate:    #6cb6ff;

    --task:     #e5534b;
    --reminder: #d4a72c;
    --note:     #2ea9a1;
    --high:     #e5534b;
    --medium:   #d4a72c;
    --low:      #2ea9a1;
  }

  *, *::before, *::after { margin: 0; padding: 0; box-sizing: border-box; }

  body {
    background: var(--bg);
    color: var(--text);
    font-family: 'IBM Plex Sans', 'Segoe UI', sans-serif;
    min-height: 100vh;
    overflow-x: hidden;
    font-size: 14px;
    line-height: 1.6;
  }

  body::before {
    content: '';
    position: fixed;
    inset: 0;
    background-image: radial-gradient(circle, rgba(46,169,161,0.04) 1px, transparent 1px);
    background-size: 28px 28px;
    pointer-events: none;
    z-index: 0;
  }

  .container {
    max-width: 1120px;
    margin: 0 auto;
    padding: 0 28px;
    position: relative;
    z-index: 1;
  }

  header {
    padding: 26px 0 20px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 36px;
  }

  .header-inner {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  .logo {
    display: flex;
    align-items: center;
    gap: 13px;
  }

  .logo-icon {
    width: 40px;
    height: 40px;
    background: var(--surface2);
    border: 1px solid var(--border2);
    border-radius: 9px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 19px;
    box-shadow: 0 0 0 1px rgba(46,169,161,0.1), 0 4px 12px rgba(0,0,0,0.4);
  }

  .logo-text {
    font-size: 20px;
    font-weight: 700;
    color: var(--text);
    letter-spacing: -0.3px;
  }

  .logo-text span { color: var(--teal); }

  .badge {
    font-size: 10px;
    padding: 4px 12px;
    border-radius: 20px;
    border: 1px solid var(--border);
    color: var(--muted);
    letter-spacing: 1.2px;
    text-transform: uppercase;
    background: var(--surface);
  }

  .stats-bar {
    display: flex;
    gap: 12px;
    margin-bottom: 32px;
    flex-wrap: wrap;
  }

  .stat-chip {
    padding: 10px 18px;
    border-radius: 8px;
    border: 1px solid var(--border);
    background: var(--surface);
    font-size: 12px;
    display: flex;
    align-items: center;
    gap: 12px;
    transition: border-color 0.2s;
  }

  .stat-chip:hover { border-color: var(--border2); }

  .stat-chip .num {
    font-size: 22px;
    font-weight: 700;
    line-height: 1;
  }

  .stat-chip .lbl {
    font-size: 11px;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.7px;
    margin-top: 2px;
  }

  .stat-chip.tasks    .num { color: var(--rose); }
  .stat-chip.reminders .num { color: var(--amber); }
  .stat-chip.notes    .num { color: var(--teal); }
  .stat-chip.total    .num { color: var(--slate); }

  .layout {
    display: grid;
    grid-template-columns: 400px 1fr;
    gap: 24px;
    align-items: start;
  }

  @media (max-width: 860px) {
    .layout { grid-template-columns: 1fr; }
  }

  .panel {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    overflow: hidden;
  }

  .panel-header {
    padding: 16px 20px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    gap: 9px;
  }

  .panel-header h2 {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    color: var(--muted);
  }

  .panel-body { padding: 20px; }

  .drop-zone {
    border: 1.5px dashed var(--border2);
    border-radius: 9px;
    padding: 36px 20px;
    text-align: center;
    cursor: pointer;
    transition: border-color 0.2s, background 0.2s;
    position: relative;
    background: var(--bg);
  }

  .drop-zone:hover,
  .drop-zone.dragover {
    border-color: var(--teal);
    background: var(--teal-glow);
  }

  .drop-zone input[type="file"] {
    position: absolute;
    inset: 0;
    opacity: 0;
    cursor: pointer;
    width: 100%;
    height: 100%;
  }

  .drop-icon { font-size: 34px; margin-bottom: 10px; display: block; }

  .drop-title {
    font-size: 14px;
    font-weight: 600;
    color: var(--text);
    margin-bottom: 5px;
  }

  .drop-sub { font-size: 11px; color: var(--muted); }

  #preview-area { margin-top: 14px; display: none; }

  #preview-img {
    width: 100%;
    border-radius: 7px;
    border: 1px solid var(--border);
    max-height: 170px;
    object-fit: cover;
  }

  .file-name {
    margin-top: 7px;
    font-size: 11px;
    color: var(--muted);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .btn-process {
    width: 100%;
    margin-top: 16px;
    padding: 13px;
    background: var(--teal);
    border: none;
    border-radius: 8px;
    color: #0a1a19;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.4px;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    transition: background 0.2s, transform 0.15s, box-shadow 0.2s;
    box-shadow: 0 3px 16px rgba(46,169,161,0.25);
  }

  .btn-process:hover {
    background: #33bdb5;
    transform: translateY(-1px);
    box-shadow: 0 6px 22px rgba(46,169,161,0.35);
  }

  .btn-process:active { transform: translateY(0); }

  .btn-process:disabled {
    background: var(--surface2);
    color: var(--faint);
    cursor: not-allowed;
    transform: none;
    box-shadow: none;
  }

  .spinner {
    width: 15px; height: 15px;
    border: 2px solid rgba(10,26,25,0.3);
    border-top-color: #0a1a19;
    border-radius: 50%;
    animation: spin 0.65s linear infinite;
    display: none;
  }

  @keyframes spin { to { transform: rotate(360deg); } }

  #result-card {
    margin-top: 16px;
    display: none;
    background: var(--surface2);
    border-radius: 9px;
    border: 1px solid var(--border2);
    overflow: hidden;
    animation: slideUp 0.25s ease;
  }

  @keyframes slideUp {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: translateY(0); }
  }

  .result-header {
    padding: 12px 16px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid var(--border);
  }

  .category-badge {
    font-size: 11px;
    font-weight: 700;
    padding: 4px 11px;
    border-radius: 20px;
    letter-spacing: 0.5px;
    text-transform: uppercase;
  }

  .cat-Task     { background: rgba(229,83,75,0.12);  color: var(--rose);  border: 1px solid rgba(229,83,75,0.25); }
  .cat-Reminder { background: rgba(212,167,44,0.12); color: var(--amber); border: 1px solid rgba(212,167,44,0.25); }
  .cat-Note     { background: rgba(46,169,161,0.12); color: var(--teal);  border: 1px solid rgba(46,169,161,0.25); }

  .priority-dot {
    width: 7px; height: 7px;
    border-radius: 50%;
    display: inline-block;
    margin-right: 6px;
  }

  .pri-High   { background: var(--high);   box-shadow: 0 0 5px var(--high); }
  .pri-Medium { background: var(--medium); }
  .pri-Low    { background: var(--low); }

  .result-body { padding: 14px 16px; }

  .result-row {
    display: flex;
    gap: 8px;
    margin-bottom: 10px;
    font-size: 12px;
    align-items: flex-start;
  }

  .result-label { color: var(--muted); min-width: 72px; flex-shrink: 0; }
  .result-value { color: var(--text); line-height: 1.5; }

  .extracted-text {
    font-size: 11px;
    color: var(--muted);
    background: var(--bg);
    border-radius: 6px;
    padding: 9px 11px;
    max-height: 80px;
    overflow-y: auto;
    line-height: 1.6;
    border: 1px solid var(--border);
  }

  .filter-tabs {
    display: flex;
    gap: 6px;
    margin-bottom: 18px;
    flex-wrap: wrap;
  }

  .tab {
    padding: 5px 13px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.6px;
    cursor: pointer;
    border: 1px solid var(--border);
    background: transparent;
    color: var(--muted);
    transition: all 0.15s;
    text-transform: uppercase;
  }

  .tab:hover { border-color: var(--teal); color: var(--teal); }
  .tab.active { background: var(--teal); border-color: var(--teal); color: #0a1a19; font-weight: 700; }

  .items-list { display: flex; flex-direction: column; gap: 8px; }

  .item-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 14px 16px;
    transition: border-color 0.15s, background 0.15s;
    position: relative;
    overflow: hidden;
    animation: slideUp 0.2s ease;
  }

  .item-card::before {
    content: '';
    position: absolute;
    left: 0; top: 0; bottom: 0;
    width: 3px;
  }

  .item-card.Task::before     { background: var(--rose); }
  .item-card.Reminder::before { background: var(--amber); }
  .item-card.Note::before     { background: var(--teal); }

  .item-card:hover { border-color: var(--border2); background: var(--surface2); }

  .item-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 7px;
  }

  .item-meta { display: flex; align-items: center; gap: 8px; }

  .item-text {
    font-size: 12px;
    color: var(--muted);
    line-height: 1.5;
    overflow: hidden;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
  }

  .item-action { font-size: 12px; color: var(--text); margin-top: 5px; }

  .item-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 10px;
    padding-top: 8px;
    border-top: 1px solid var(--border);
  }

  .item-date { font-size: 10px; color: var(--faint); }

  .btn-delete {
    background: transparent;
    border: 1px solid transparent;
    color: var(--faint);
    cursor: pointer;
    font-size: 10px;
    padding: 3px 8px;
    border-radius: 5px;
    transition: all 0.15s;
    text-transform: uppercase;
    letter-spacing: 0.3px;
  }

  .btn-delete:hover { border-color: var(--rose); color: var(--rose); }

  .empty-state {
    text-align: center;
    padding: 52px 24px;
    color: var(--muted);
    font-size: 13px;
  }

  .empty-state .empty-icon { font-size: 30px; margin-bottom: 12px; opacity: 0.5; }

  .error-msg {
    color: var(--rose);
    font-size: 12px;
    margin-top: 12px;
    padding: 10px 12px;
    background: rgba(229,83,75,0.08);
    border-radius: 7px;
    border: 1px solid rgba(229,83,75,0.2);
    display: none;
  }

  ::-webkit-scrollbar { width: 4px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: var(--border2); border-radius: 2px; }
</style>
</head>
<body>

<div class="glow-orb glow-orb-1"></div>
<div class="glow-orb glow-orb-2"></div>

<div class="container">
  <header>
    <div class="header-inner">
      <div class="logo">
        <div class="logo-icon">📸</div>
        <div>
          <div class="logo-text">Snap<span>Action</span></div>
        </div>
      </div>
      <div class="badge">Screenshot → Action</div>
    </div>
  </header>

  <!-- Stats -->
  <div class="stats-bar" id="stats-bar">
    <div class="stat-chip total"><span class="num" id="stat-total">0</span> Total</div>
    <div class="stat-chip tasks"><span class="num" id="stat-tasks">0</span> Tasks</div>
    <div class="stat-chip reminders"><span class="num" id="stat-reminders">0</span> Reminders</div>
    <div class="stat-chip notes"><span class="num" id="stat-notes">0</span> Notes</div>
  </div>

  <div class="layout">

    <!-- Upload Panel -->
    <div>
      <div class="panel">
        <div class="panel-header">
          <span>⬆</span>
          <h2>Upload Screenshot</h2>
        </div>
        <div class="panel-body">
          <div class="drop-zone" id="drop-zone">
            <input type="file" id="file-input" accept=".png,.jpg,.jpeg,.bmp,.webp">
            <span class="drop-icon">🖼️</span>
            <div class="drop-title">Drop screenshot here</div>
            <div class="drop-sub">PNG, JPG, JPEG, BMP, WEBP · Max 16MB</div>
          </div>

          <div id="preview-area">
            <img id="preview-img" alt="Preview">
            <div class="file-name" id="file-name"></div>
          </div>

          <div class="error-msg" id="error-msg"></div>

          <button class="btn-process" id="process-btn" onclick="processImage()" disabled>
            <div class="spinner" id="spinner"></div>
            <span id="btn-text">⚡ Analyse Screenshot</span>
          </button>

          <!-- Result -->
          <div id="result-card">
            <div class="result-header">
              <div id="result-category" class="category-badge"></div>
              <div id="result-priority" style="font-size:12px;color:var(--muted)"></div>
            </div>
            <div class="result-body">
              <div class="result-row">
                <span class="result-label">📅 Deadline</span>
                <span class="result-value" id="result-deadline"></span>
              </div>
              <div class="result-row">
                <span class="result-label">💡 Action</span>
                <span class="result-value" id="result-action"></span>
              </div>
              <div class="result-row" style="flex-direction:column;gap:6px;">
                <span class="result-label">📄 Extracted Text</span>
                <div class="extracted-text" id="result-text"></div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Items Panel -->
    <div>
      <div class="panel">
        <div class="panel-header">
          <span>📋</span>
          <h2>Saved Actions</h2>
        </div>
        <div class="panel-body">
          <div class="filter-tabs">
            <button class="tab active" onclick="filterItems('all', this)">All</button>
            <button class="tab" onclick="filterItems('Task', this)">Tasks</button>
            <button class="tab" onclick="filterItems('Reminder', this)">Reminders</button>
            <button class="tab" onclick="filterItems('Note', this)">Notes</button>
          </div>
          <div class="items-list" id="items-list"></div>
        </div>
      </div>
    </div>

  </div>
</div>

<script>
  let allItems = [];
  let currentFilter = 'all';
  let selectedFile = null;

  // ── File selection ──────────────────────────────────────────────────────────
  const fileInput = document.getElementById('file-input');
  const dropZone = document.getElementById('drop-zone');

  fileInput.addEventListener('change', e => {
    if (e.target.files[0]) handleFile(e.target.files[0]);
  });

  dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('dragover'); });
  dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
  dropZone.addEventListener('drop', e => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
  });

  function handleFile(file) {
    selectedFile = file;
    document.getElementById('file-name').textContent = file.name;
    const reader = new FileReader();
    reader.onload = e => {
      document.getElementById('preview-img').src = e.target.result;
      document.getElementById('preview-area').style.display = 'block';
    };
    reader.readAsDataURL(file);
    document.getElementById('process-btn').disabled = false;
    document.getElementById('result-card').style.display = 'none';
    document.getElementById('error-msg').style.display = 'none';
  }

  // ── Process image ───────────────────────────────────────────────────────────
  async function processImage() {
    if (!selectedFile) return;

    const btn = document.getElementById('process-btn');
    const spinner = document.getElementById('spinner');
    const btnText = document.getElementById('btn-text');

    btn.disabled = true;
    spinner.style.display = 'block';
    btnText.textContent = 'Analysing...';
    document.getElementById('error-msg').style.display = 'none';

    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const res = await fetch('/process', { method: 'POST', body: formData });
      const data = await res.json();

      if (data.error) {
        showError(data.error);
      } else {
        showResult(data);
        await loadItems();
        await loadStats();
      }
    } catch (err) {
      showError('Connection error. Make sure the server is running.');
    } finally {
      btn.disabled = false;
      spinner.style.display = 'none';
      btnText.textContent = '⚡ Analyse Screenshot';
    }
  }

  function showResult(data) {
    const card = document.getElementById('result-card');
    const catEl = document.getElementById('result-category');
    catEl.textContent = { Task: '📋 Task', Reminder: '🔔 Reminder', Note: '📝 Note' }[data.category] || data.category;
    catEl.className = 'category-badge cat-' + data.category;

    const priEl = document.getElementById('result-priority');
    priEl.innerHTML = `<span class="priority-dot pri-${data.priority}"></span>${data.priority} Priority`;

    document.getElementById('result-deadline').textContent = data.deadline || 'None detected';
    document.getElementById('result-action').textContent = data.suggested_action;
    document.getElementById('result-text').textContent = data.text;

    card.style.display = 'block';
  }

  function showError(msg) {
    const el = document.getElementById('error-msg');
    el.textContent = '❌ ' + msg;
    el.style.display = 'block';
  }

  // ── Load items ──────────────────────────────────────────────────────────────
  async function loadItems() {
    const res = await fetch('/items');
    allItems = await res.json();
    renderItems();
  }

  async function loadStats() {
    const res = await fetch('/stats');
    const s = await res.json();
    document.getElementById('stat-total').textContent = s.total;
    document.getElementById('stat-tasks').textContent = s.Task;
    document.getElementById('stat-reminders').textContent = s.Reminder;
    document.getElementById('stat-notes').textContent = s.Note;
  }

  function filterItems(cat, btn) {
    currentFilter = cat;
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    btn.classList.add('active');
    renderItems();
  }

  function renderItems() {
    const list = document.getElementById('items-list');
    const filtered = currentFilter === 'all'
      ? allItems
      : allItems.filter(i => i.category === currentFilter);

    if (filtered.length === 0) {
      list.innerHTML = `<div class="empty-state">
        <div class="empty-icon">🗂️</div>
        No ${currentFilter === 'all' ? '' : currentFilter + ' '}items yet.<br>Upload a screenshot to get started.
      </div>`;
      return;
    }

    list.innerHTML = filtered.map(item => `
      <div class="item-card ${item.category}" id="card-${item.id}">
        <div class="item-top">
          <div class="item-meta">
            <span class="category-badge cat-${item.category}" style="font-size:11px;padding:3px 10px;">
              ${{ Task: '📋', Reminder: '🔔', Note: '📝' }[item.category]} ${item.category}
            </span>
            <span style="font-size:11px;color:var(--muted);">
              <span class="priority-dot pri-${item.priority}"></span>${item.priority}
            </span>
          </div>
        </div>
        <div class="item-text">${escHtml(item.text)}</div>
        <div class="item-action">${escHtml(item.suggested_action)}</div>
        <div class="item-footer">
          <span class="item-date">📅 ${item.deadline} · ${item.created_at}</span>
          <button class="btn-delete" onclick="deleteItem('${item.id}')">✕ delete</button>
        </div>
      </div>
    `).join('');
  }

  async function deleteItem(id) {
    await fetch('/delete/' + id, { method: 'DELETE' });
    await loadItems();
    await loadStats();
  }

  function escHtml(str) {
    return String(str)
      .replace(/&/g,'&amp;').replace(/</g,'&lt;')
      .replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  }

  // ── Init ────────────────────────────────────────────────────────────────────
  loadItems();
  loadStats();
</script>
</body>
</html>'''


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return Response(HTML, mimetype='text/html')


@app.route('/process', methods=['POST'])
def process():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Unsupported file type. Use PNG, JPG, or JPEG.'}), 400

    # Save uploaded file temporarily
    filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    try:
        # Run OCR pipeline
        raw_text = extract_text(filepath)
        cleaned = clean_text(raw_text)

        if not cleaned:
            return jsonify({'error': 'No readable text found in this image. Try a clearer screenshot.'}), 400

        # Classify
        result = classify(cleaned)
        analysis = result['analysis']

        # Save to database
        saved = save_item(
            text=cleaned,
            category=result['category'],
            priority=result['priority'],
            suggested_action=result['suggested_action'],
            deadline=analysis.get('detected_datetime')
        )

        return jsonify({
            'id': saved['id'],
            'text': cleaned,
            'category': result['category'],
            'priority': result['priority'],
            'suggested_action': result['suggested_action'],
            'deadline': analysis.get('detected_datetime') or 'None detected',
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

    finally:
        # Clean up uploaded file
        if os.path.exists(filepath):
            os.remove(filepath)


@app.route('/items')
def items():
    return jsonify(get_all_items())


@app.route('/items/<category>')
def items_by_category(category):
    return jsonify(get_items_by_category(category))


@app.route('/stats')
def stats():
    return jsonify(get_stats())


@app.route('/delete/<item_id>', methods=['DELETE'])
def delete(item_id):
    success = delete_item(item_id)
    return jsonify({'success': success})


# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("\n SnapAction Web App")
    print("─" * 30)
    print("  Open in browser: http://localhost:5000")
    print("  Press CTRL+C to stop\n")
    app.run(debug=True, port=5000)
