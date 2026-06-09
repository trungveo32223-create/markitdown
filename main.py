import os
import io
import zipfile
import tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from typing import List
from markitdown import MarkItDown

app = FastAPI(title="MarkItDown Web")
md = MarkItDown()

HTML = """
<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>MarkItDown – Convert to Markdown</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'Segoe UI', sans-serif;
      background: #0f1117;
      color: #e2e8f0;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 40px 20px;
    }
    h1 { font-size: 2rem; font-weight: 700; margin-bottom: 6px; }
    h1 span { color: #7c3aed; }
    .subtitle { color: #94a3b8; margin-bottom: 40px; font-size: 0.95rem; }
    .card {
      background: #1e2130;
      border: 1px solid #2d3148;
      border-radius: 16px;
      padding: 32px;
      width: 100%;
      max-width: 760px;
    }
    .drop-zone {
      border: 2px dashed #3b3f5c;
      border-radius: 12px;
      padding: 48px 24px;
      text-align: center;
      cursor: pointer;
      transition: all .2s;
      position: relative;
    }
    .drop-zone:hover, .drop-zone.dragover { border-color: #7c3aed; background: #1a1c2e; }
    .drop-zone input[type=file] {
      position: absolute; inset: 0; opacity: 0; cursor: pointer; width: 100%; height: 100%;
    }
    .drop-icon { font-size: 2.5rem; margin-bottom: 12px; }
    .drop-text { color: #94a3b8; font-size: 0.9rem; margin-top: 6px; }

    /* File list */
    .file-list { margin-top: 16px; display: flex; flex-direction: column; gap: 8px; }
    .file-item {
      display: flex; align-items: center; justify-content: space-between;
      background: #12141f; border: 1px solid #2d3148; border-radius: 8px;
      padding: 10px 14px; font-size: 0.85rem;
    }
    .file-item-name { color: #a78bfa; font-weight: 500; flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; margin-right: 10px; }
    .file-item-status { font-size: 0.8rem; color: #64748b; white-space: nowrap; }
    .file-item-status.done { color: #34d399; }
    .file-item-status.error { color: #f87171; }
    .file-item-status.processing { color: #fbbf24; }
    .remove-btn { background: none; border: none; color: #64748b; cursor: pointer; font-size: 1rem; margin-left: 8px; padding: 0 4px; }
    .remove-btn:hover { color: #f87171; }

    .formats {
      display: flex; flex-wrap: wrap; gap: 8px;
      margin-top: 20px; justify-content: center;
    }
    .fmt-badge {
      background: #2d3148; border-radius: 6px;
      padding: 4px 10px; font-size: 0.75rem; color: #94a3b8;
    }
    .btn {
      width: 100%;
      margin-top: 20px;
      padding: 14px;
      background: #7c3aed;
      color: white;
      border: none;
      border-radius: 10px;
      font-size: 1rem;
      font-weight: 600;
      cursor: pointer;
      transition: background .2s;
    }
    .btn:hover { background: #6d28d9; }
    .btn:disabled { background: #3b3f5c; cursor: not-allowed; }
    .loader {
      display: none; text-align: center;
      margin-top: 16px; color: #94a3b8; font-size: 0.9rem;
    }
    .loader::before {
      content: ''; display: block;
      width: 28px; height: 28px;
      border: 3px solid #3b3f5c; border-top-color: #7c3aed;
      border-radius: 50%; animation: spin .8s linear infinite;
      margin: 0 auto 8px;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    .error-global { color: #f87171; margin-top: 14px; font-size: 0.88rem; display:none; }

    /* Results */
    .result-section { margin-top: 28px; display: none; }
    .result-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
    .result-header h2 { font-size: 1.05rem; color: #a78bfa; }
    .result-tabs { display: flex; gap: 6px; flex-wrap: wrap; }
    .tab-btn {
      padding: 5px 14px; border-radius: 6px; border: 1px solid #3b3f5c;
      background: #12141f; color: #94a3b8; font-size: 0.8rem; cursor: pointer; transition: all .15s;
    }
    .tab-btn.active { background: #7c3aed; border-color: #7c3aed; color: white; }
    .result-box {
      background: #0f1117; border: 1px solid #2d3148; border-radius: 10px;
      padding: 20px; font-family: 'Courier New', monospace; font-size: 0.82rem;
      line-height: 1.7; white-space: pre-wrap; max-height: 380px;
      overflow-y: auto; color: #c7d2fe;
    }
    .action-row { display: flex; gap: 10px; margin-top: 12px; flex-wrap: wrap; }
    .action-btn {
      padding: 8px 18px; background: #2d3148; color: #a78bfa;
      border: 1px solid #3b3f5c; border-radius: 8px; cursor: pointer;
      font-size: 0.85rem; transition: background .2s; white-space: nowrap;
    }
    .action-btn:hover { background: #3b3f5c; }
    .action-btn.primary { background: #7c3aed; border-color: #7c3aed; color: white; }
    .action-btn.primary:hover { background: #6d28d9; }
  </style>
</head>
<body>
  <h1>Mark<span>It</span>Down</h1>
  <p class="subtitle">Chuyển đổi file sang Markdown – powered by Microsoft MarkItDown</p>

  <div class="card">
    <div class="drop-zone" id="dropZone">
      <input type="file" id="fileInput" multiple
        accept=".pdf,.docx,.doc,.pptx,.ppt,.xlsx,.xls,.csv,.html,.htm,.txt,.xml,.jpg,.jpeg,.png,.wav,.mp3" />
      <div class="drop-icon">📂</div>
      <div><strong>Kéo thả nhiều file vào đây</strong> hoặc click để chọn</div>
      <div class="drop-text">Hỗ trợ chọn nhiều file cùng lúc</div>
    </div>

    <div class="file-list" id="fileList"></div>

    <div class="formats">
      <span class="fmt-badge">PDF</span><span class="fmt-badge">DOCX</span>
      <span class="fmt-badge">PPTX</span><span class="fmt-badge">XLSX</span>
      <span class="fmt-badge">CSV</span><span class="fmt-badge">HTML</span>
      <span class="fmt-badge">TXT</span><span class="fmt-badge">JPG/PNG</span>
      <span class="fmt-badge">MP3/WAV</span>
    </div>

    <button class="btn" id="convertBtn" disabled onclick="convertAll()">⚡ Convert tất cả</button>
    <div class="loader" id="loader">Đang xử lý...</div>
    <div class="error-global" id="errorMsg"></div>

    <div class="result-section" id="resultSection">
      <div class="result-header">
        <h2>📋 Kết quả</h2>
        <div class="result-tabs" id="tabs"></div>
      </div>
      <div class="result-box" id="resultBox"></div>
      <div class="action-row" id="actionRow"></div>
    </div>
  </div>

  <script>
    const fileInput = document.getElementById('fileInput');
    const dropZone = document.getElementById('dropZone');
    const convertBtn = document.getElementById('convertBtn');
    const fileListEl = document.getElementById('fileList');
    let selectedFiles = [];
    let results = {}; // filename -> markdown text
    let activeTab = null;

    function renderFileList() {
      fileListEl.innerHTML = '';
      selectedFiles.forEach((f, i) => {
        const item = document.createElement('div');
        item.className = 'file-item';
        item.id = 'file-item-' + i;
        item.innerHTML = `
          <span class="file-item-name" title="${f.name}">${f.name}</span>
          <span class="file-item-status" id="status-${i}">Chờ xử lý</span>
          <button class="remove-btn" onclick="removeFile(${i})" title="Xoá">✕</button>
        `;
        fileListEl.appendChild(item);
      });
      convertBtn.disabled = selectedFiles.length === 0;
    }

    function addFiles(files) {
      const existing = new Set(selectedFiles.map(f => f.name));
      for (const f of files) {
        if (!existing.has(f.name)) selectedFiles.push(f);
      }
      renderFileList();
    }

    function removeFile(i) {
      selectedFiles.splice(i, 1);
      renderFileList();
    }

    fileInput.addEventListener('change', () => addFiles(fileInput.files));
    dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('dragover'); });
    dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
    dropZone.addEventListener('drop', e => {
      e.preventDefault(); dropZone.classList.remove('dragover');
      addFiles(e.dataTransfer.files);
    });

    async function convertAll() {
      if (!selectedFiles.length) return;
      document.getElementById('loader').style.display = 'block';
      document.getElementById('errorMsg').style.display = 'none';
      document.getElementById('resultSection').style.display = 'none';
      convertBtn.disabled = true;
      results = {};

      for (let i = 0; i < selectedFiles.length; i++) {
        const f = selectedFiles[i];
        const statusEl = document.getElementById('status-' + i);
        statusEl.textContent = '⏳ Đang xử lý...';
        statusEl.className = 'file-item-status processing';

        const formData = new FormData();
        formData.append('file', f);
        try {
          const res = await fetch('/convert', { method: 'POST', body: formData });
          const data = await res.json();
          if (!res.ok) throw new Error(data.detail || 'Lỗi');
          results[f.name] = data.markdown;
          statusEl.textContent = '✅ Xong';
          statusEl.className = 'file-item-status done';
        } catch (err) {
          results[f.name] = null;
          statusEl.textContent = '❌ Lỗi: ' + err.message;
          statusEl.className = 'file-item-status error';
        }
      }

      document.getElementById('loader').style.display = 'none';
      convertBtn.disabled = false;
      renderResults();
    }

    function renderResults() {
      const successFiles = Object.keys(results).filter(k => results[k] !== null);
      if (!successFiles.length) return;

      const tabsEl = document.getElementById('tabs');
      const resultBox = document.getElementById('resultBox');
      const actionRow = document.getElementById('actionRow');
      tabsEl.innerHTML = '';
      actionRow.innerHTML = '';

      successFiles.forEach((name, i) => {
        const btn = document.createElement('button');
        btn.className = 'tab-btn' + (i === 0 ? ' active' : '');
        btn.textContent = name.length > 18 ? name.slice(0, 16) + '…' : name;
        btn.title = name;
        btn.onclick = () => switchTab(name);
        tabsEl.appendChild(btn);
      });

      activeTab = successFiles[0];
      resultBox.textContent = results[activeTab];

      // Download current .txt button
      const dlBtn = document.createElement('button');
      dlBtn.className = 'action-btn primary';
      dlBtn.id = 'dlSingle';
      dlBtn.textContent = '⬇ Tải file .txt này';
      dlBtn.onclick = downloadCurrent;
      actionRow.appendChild(dlBtn);

      // Copy button
      const cpBtn = document.createElement('button');
      cpBtn.className = 'action-btn';
      cpBtn.textContent = '📋 Copy';
      cpBtn.onclick = () => {
        navigator.clipboard.writeText(resultBox.textContent);
        cpBtn.textContent = '✅ Đã copy!';
        setTimeout(() => cpBtn.textContent = '📋 Copy', 2000);
      };
      actionRow.appendChild(cpBtn);

      // Download all as ZIP (only if multiple)
      if (successFiles.length > 1) {
        const dlAllBtn = document.createElement('button');
        dlAllBtn.className = 'action-btn';
        dlAllBtn.textContent = '📦 Tải tất cả (.zip)';
        dlAllBtn.onclick = downloadAll;
        actionRow.appendChild(dlAllBtn);
      }

      document.getElementById('resultSection').style.display = 'block';
    }

    function switchTab(name) {
      activeTab = name;
      document.getElementById('resultBox').textContent = results[name];
      document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.title === name || btn.textContent.replace('…','') === name.slice(0,16));
      });
    }

    function downloadCurrent() {
      if (!activeTab || !results[activeTab]) return;
      const baseName = activeTab.replace(/\\.[^.]+$/, '');
      downloadTxt(results[activeTab], baseName + '.txt');
    }

    function downloadTxt(content, filename) {
      const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url; a.download = filename; a.click();
      URL.revokeObjectURL(url);
    }

    async function downloadAll() {
      // Build zip on client side using JSZip
      const script = document.createElement('script');
      script.src = 'https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js';
      script.onload = async () => {
        const zip = new JSZip();
        for (const [name, content] of Object.entries(results)) {
          if (content) {
            const baseName = name.replace(/\\.[^.]+$/, '');
            zip.file(baseName + '.txt', content);
          }
        }
        const blob = await zip.generateAsync({ type: 'blob' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url; a.download = 'markitdown_results.zip'; a.click();
        URL.revokeObjectURL(url);
      };
      document.head.appendChild(script);
    }
  </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML

@app.post("/convert")
async def convert(file: UploadFile = File(...)):
    suffix = os.path.splitext(file.filename)[1] or ".tmp"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        result = md.convert(tmp_path)
        return {"markdown": result.text_content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        os.unlink(tmp_path)
