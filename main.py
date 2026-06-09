import os
import tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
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
      max-width: 720px;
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
    .file-name { margin-top: 12px; color: #7c3aed; font-weight: 600; font-size: 0.9rem; }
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
    .formats {
      display: flex; flex-wrap: wrap; gap: 8px;
      margin-top: 20px; justify-content: center;
    }
    .fmt-badge {
      background: #2d3148; border-radius: 6px;
      padding: 4px 10px; font-size: 0.75rem; color: #94a3b8;
    }
    .result-section { margin-top: 32px; display: none; }
    .result-section h2 { font-size: 1.1rem; margin-bottom: 12px; color: #a78bfa; }
    .result-box {
      background: #0f1117;
      border: 1px solid #2d3148;
      border-radius: 10px;
      padding: 20px;
      font-family: 'Courier New', monospace;
      font-size: 0.85rem;
      line-height: 1.6;
      white-space: pre-wrap;
      max-height: 400px;
      overflow-y: auto;
      color: #c7d2fe;
    }
    .copy-btn {
      margin-top: 12px;
      padding: 8px 20px;
      background: #2d3148;
      color: #a78bfa;
      border: 1px solid #3b3f5c;
      border-radius: 8px;
      cursor: pointer;
      font-size: 0.85rem;
      transition: background .2s;
    }
    .copy-btn:hover { background: #3b3f5c; }
    .loader {
      display: none;
      text-align: center;
      margin-top: 20px;
      color: #94a3b8;
      font-size: 0.9rem;
    }
    .loader::before {
      content: '';
      display: block;
      width: 32px; height: 32px;
      border: 3px solid #3b3f5c;
      border-top-color: #7c3aed;
      border-radius: 50%;
      animation: spin .8s linear infinite;
      margin: 0 auto 10px;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    .error { color: #f87171; margin-top: 14px; font-size: 0.88rem; display:none; }
  </style>
</head>
<body>
  <h1>Mark<span>It</span>Down</h1>
  <p class="subtitle">Chuyển đổi file sang Markdown – powered by Microsoft MarkItDown</p>

  <div class="card">
    <div class="drop-zone" id="dropZone">
      <input type="file" id="fileInput" accept=".pdf,.docx,.doc,.pptx,.ppt,.xlsx,.xls,.csv,.html,.htm,.txt,.xml,.jpg,.jpeg,.png,.wav,.mp3" />
      <div class="drop-icon">📄</div>
      <div><strong>Kéo thả file vào đây</strong> hoặc click để chọn</div>
      <div class="drop-text">PDF, Word, Excel, PowerPoint, ảnh, audio...</div>
      <div class="file-name" id="fileName"></div>
    </div>

    <div class="formats">
      <span class="fmt-badge">PDF</span><span class="fmt-badge">DOCX</span>
      <span class="fmt-badge">PPTX</span><span class="fmt-badge">XLSX</span>
      <span class="fmt-badge">CSV</span><span class="fmt-badge">HTML</span>
      <span class="fmt-badge">TXT</span><span class="fmt-badge">JPG/PNG</span>
      <span class="fmt-badge">MP3/WAV</span>
    </div>

    <button class="btn" id="convertBtn" disabled onclick="convert()">⚡ Convert to Markdown</button>
    <div class="loader" id="loader">Đang chuyển đổi...</div>
    <div class="error" id="errorMsg"></div>

    <div class="result-section" id="resultSection">
      <h2>📋 Kết quả Markdown</h2>
      <div class="result-box" id="resultBox"></div>
      <button class="copy-btn" onclick="copyResult()">📋 Copy Markdown</button>
    </div>
  </div>

  <script>
    const fileInput = document.getElementById('fileInput');
    const dropZone = document.getElementById('dropZone');
    const convertBtn = document.getElementById('convertBtn');
    const fileName = document.getElementById('fileName');
    let selectedFile = null;

    fileInput.addEventListener('change', () => {
      selectedFile = fileInput.files[0];
      if (selectedFile) {
        fileName.textContent = '✅ ' + selectedFile.name;
        convertBtn.disabled = false;
      }
    });

    dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('dragover'); });
    dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
    dropZone.addEventListener('drop', e => {
      e.preventDefault(); dropZone.classList.remove('dragover');
      selectedFile = e.dataTransfer.files[0];
      if (selectedFile) {
        fileName.textContent = '✅ ' + selectedFile.name;
        convertBtn.disabled = false;
      }
    });

    async function convert() {
      if (!selectedFile) return;
      const loader = document.getElementById('loader');
      const errorMsg = document.getElementById('errorMsg');
      const resultSection = document.getElementById('resultSection');
      const resultBox = document.getElementById('resultBox');

      loader.style.display = 'block';
      convertBtn.disabled = true;
      errorMsg.style.display = 'none';
      resultSection.style.display = 'none';

      const formData = new FormData();
      formData.append('file', selectedFile);

      try {
        const res = await fetch('/convert', { method: 'POST', body: formData });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Lỗi chuyển đổi');
        resultBox.textContent = data.markdown;
        resultSection.style.display = 'block';
      } catch (err) {
        errorMsg.textContent = '❌ ' + err.message;
        errorMsg.style.display = 'block';
      } finally {
        loader.style.display = 'none';
        convertBtn.disabled = false;
      }
    }

    function copyResult() {
      navigator.clipboard.writeText(document.getElementById('resultBox').textContent);
      const btn = document.querySelector('.copy-btn');
      btn.textContent = '✅ Đã copy!';
      setTimeout(() => btn.textContent = '📋 Copy Markdown', 2000);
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
