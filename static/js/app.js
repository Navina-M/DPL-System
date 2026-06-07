let selectedFile = null;
let lastResult = null;

// ─── Drag & Drop ────────────────────────────────────────────────────────────
function handleDragOver(e) {
  e.preventDefault();
  document.getElementById("dropzone").classList.add("dragging");
}
function handleDragLeave(e) {
  document.getElementById("dropzone").classList.remove("dragging");
}
function handleDrop(e) {
  e.preventDefault();
  document.getElementById("dropzone").classList.remove("dragging");
  const files = e.dataTransfer.files;
  if (files.length) setFile(files[0]);
}
function handleFileSelect(e) {
  if (e.target.files.length) setFile(e.target.files[0]);
}

function setFile(file) {
  const allowed = ["pdf","doc","docx","jpg","jpeg","png","bmp","tiff"];
  const ext = file.name.split(".").pop().toLowerCase();
  if (!allowed.includes(ext)) {
    showToast("File type not supported. Please upload PDF, DOCX, or image files.", "error");
    return;
  }
  selectedFile = file;
  document.getElementById("fileName").textContent = file.name;
  document.getElementById("fileSize").textContent = formatSize(file.size);
  document.getElementById("fileInfo").classList.remove("d-none");
  document.getElementById("scanBtn").classList.remove("d-none");
}

function formatSize(bytes) {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / 1024 / 1024).toFixed(2) + " MB";
}

// ─── Scan ────────────────────────────────────────────────────────────────────
async function startScan() {
  if (!selectedFile) return;
  const btn = document.getElementById("scanBtn");
  btn.disabled = true;
  document.getElementById("scanProgress").classList.remove("d-none");
  document.getElementById("placeholderState").classList.add("d-none");
  document.getElementById("resultsSection").classList.add("d-none");

  const steps = ["step1","step2","step3","step4"];
  let stepIdx = 0;
  const stepTimer = setInterval(() => {
    if (stepIdx > 0) markStepDone(steps[stepIdx - 1]);
    if (stepIdx < steps.length) markStepActive(steps[stepIdx++]);
  }, 700);

  const form = new FormData();
  form.append("file", selectedFile);

  try {
    const res = await fetch("/scan", { method: "POST", body: form });
    const data = await res.json();
    clearInterval(stepTimer);
    steps.forEach(s => markStepDone(s));

    await sleep(400);
    document.getElementById("scanProgress").classList.add("d-none");
    btn.disabled = false;

    if (!res.ok) {
      showToast(data.error || "Scan failed.", "error");
      document.getElementById("placeholderState").classList.remove("d-none");
      return;
    }

    lastResult = data;
    renderResults(data);
  } catch (err) {
    clearInterval(stepTimer);
    btn.disabled = false;
    document.getElementById("scanProgress").classList.add("d-none");
    document.getElementById("placeholderState").classList.remove("d-none");
    showToast("Network error: " + err.message, "error");
  }
}

function markStepActive(id) {
  const el = document.getElementById(id);
  if (el) { el.classList.add("active"); el.classList.remove("done"); }
}
function markStepDone(id) {
  const el = document.getElementById(id);
  if (el) { el.classList.remove("active"); el.classList.add("done"); }
}
function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

// ─── Render ──────────────────────────────────────────────────────────────────
function renderResults(data) {
  document.getElementById("resultsSection").classList.remove("d-none");
  document.getElementById("placeholderState").classList.add("d-none");

  // Stats
  const detCount = Object.keys(data.detections || {}).length;
  const catCount = Object.keys(data.categories || {}).length;
  let entityCount = 0;
  if (data.ner_results && !data.ner_results.error) {
    Object.values(data.ner_results).forEach(arr => entityCount += arr.length);
  }
  animateNumber("statDetections", detCount);
  animateNumber("statScore", data.total_score);
  animateNumber("statCategories", catCount);
  animateNumber("statEntities", entityCount);

  // Summary
  document.getElementById("sumFilename").textContent = data.filename;
  document.getElementById("sumFileType").textContent = data.file_type;
  document.getElementById("sumTime").textContent = data.scan_time;

  // Risk badge
  const badge = document.getElementById("riskBadge");
  badge.className = "risk-badge risk-" + data.risk_level;
  badge.textContent = data.risk_level;

  // Risk bar
  const maxScore = 500;
  const pct = Math.min(100, Math.round((data.total_score / maxScore) * 100));
  const barColors = { Low: "#28a745", Medium: "#ffc107", High: "#fd7e14", Critical: "#dc3545" };
  const bar = document.getElementById("riskBar");
  bar.style.width = pct + "%";
  bar.style.background = barColors[data.risk_level] || "#4f8ef7";
  document.getElementById("riskScoreLabel").textContent = data.total_score + " — " + data.risk_level;

  // Detections tab
  renderDetections(data.categories);

  // Highlighted text
  document.getElementById("highlightedText").innerHTML = data.highlighted_html || "<em style='color:#888'>No text extracted.</em>";

  // Redacted text
  document.getElementById("redactedText").textContent = data.redacted_text || "No text extracted.";

  // NER
  renderNER(data.ner_results);

  // Switch to detections tab
  switchTabById("detections");
}

function renderDetections(categories) {
  const el = document.getElementById("detectionsContent");
  if (!categories || Object.keys(categories).length === 0) {
    el.innerHTML = `<div class="empty-det"><i class="bi bi-check-circle-fill" style="color:#28a745"></i><p>No sensitive information detected in this document.</p></div>`;
    return;
  }
  let html = "";
  for (const [cat, items] of Object.entries(categories)) {
    html += `<div class="category-group"><div class="category-title">${esc(cat)}</div>`;
    for (const item of items) {
      html += `
        <div class="detection-item">
          <div class="det-left">
            <span class="det-swatch" style="background:${item.color}"></span>
            <span class="det-label">${esc(item.label)}</span>
            <span class="det-score">+${item.risk_score} pts</span>
          </div>
          <span class="det-count">${item.count}×</span>
        </div>`;
    }
    html += "</div>";
  }
  el.innerHTML = html;
}

function renderNER(nerResults) {
  const el = document.getElementById("nerContent");
  if (!nerResults || Object.keys(nerResults).length === 0) {
    el.innerHTML = `<div class="empty-det"><i class="bi bi-diagram-3"></i><p>No named entities detected.</p></div>`;
    return;
  }
  if (nerResults.error) {
    el.innerHTML = `<div class="empty-det"><i class="bi bi-exclamation-circle"></i><p>${esc(nerResults.error[0])}</p></div>`;
    return;
  }
  let html = "";
  for (const [type, entities] of Object.entries(nerResults)) {
    if (!entities.length) continue;
    html += `<div class="ner-group"><div class="ner-type">${esc(type)}</div><div class="ner-tags">`;
    for (const ent of entities) {
      html += `<span class="ner-tag">${esc(ent)}</span>`;
    }
    html += "</div></div>";
  }
  el.innerHTML = html || `<div class="empty-det"><i class="bi bi-diagram-3"></i><p>No named entities detected.</p></div>`;
}

// ─── Tabs ────────────────────────────────────────────────────────────────────
function switchTab(btn, tabId) {
  document.querySelectorAll(".result-tabs .nav-link").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  document.querySelectorAll(".tab-pane-custom").forEach(p => p.classList.add("d-none"));
  document.getElementById("tab-" + tabId).classList.remove("d-none");
}
function switchTabById(tabId) {
  document.querySelectorAll(".result-tabs .nav-link").forEach(b => {
    if (b.dataset.tab === tabId) b.classList.add("active");
    else b.classList.remove("active");
  });
  document.querySelectorAll(".tab-pane-custom").forEach(p => p.classList.add("d-none"));
  document.getElementById("tab-" + tabId).classList.remove("d-none");
}

// ─── Download Report ─────────────────────────────────────────────────────────
async function downloadReport() {
  if (!lastResult) return;
  const btn = document.getElementById("downloadBtn");
  btn.disabled = true;
  btn.innerHTML = '<i class="bi bi-hourglass-split me-1"></i>Generating…';
  try {
    const res = await fetch("/download-report", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        filename: lastResult.filename,
        file_type: lastResult.file_type,
        detections: lastResult.detections,
        categories: lastResult.categories,
        total_score: lastResult.total_score,
        risk_level: lastResult.risk_level,
        ner_results: lastResult.ner_results,
      }),
    });
    if (!res.ok) {
      const err = await res.json();
      showToast(err.error || "Download failed.", "error");
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `DLP_Report_${lastResult.filename.replace(/\.[^.]+$/, "")}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    showToast("Download error: " + err.message, "error");
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="bi bi-download me-1"></i>Download PDF Report';
  }
}

// ─── Reset ───────────────────────────────────────────────────────────────────
function resetScan() {
  selectedFile = null;
  lastResult = null;
  document.getElementById("fileInput").value = "";
  document.getElementById("fileInfo").classList.add("d-none");
  document.getElementById("scanBtn").classList.add("d-none");
  document.getElementById("scanProgress").classList.add("d-none");
  document.getElementById("resultsSection").classList.add("d-none");
  document.getElementById("placeholderState").classList.remove("d-none");
  ["step1","step2","step3","step4"].forEach(id => {
    const el = document.getElementById(id);
    el.classList.remove("active","done");
  });
}

// ─── Helpers ─────────────────────────────────────────────────────────────────
function esc(str) {
  const d = document.createElement("div");
  d.appendChild(document.createTextNode(String(str)));
  return d.innerHTML;
}

function animateNumber(id, target) {
  const el = document.getElementById(id);
  if (!el) return;
  let current = 0;
  const step = Math.max(1, Math.round(target / 30));
  const timer = setInterval(() => {
    current = Math.min(current + step, target);
    el.textContent = current;
    if (current >= target) clearInterval(timer);
  }, 30);
}

function showToast(msg, type = "info") {
  const existing = document.getElementById("dlp-toast");
  if (existing) existing.remove();
  const toast = document.createElement("div");
  toast.id = "dlp-toast";
  const bg = type === "error" ? "#dc3545" : "#4f8ef7";
  toast.style.cssText = `position:fixed;bottom:24px;right:24px;background:${bg};color:#fff;padding:12px 20px;border-radius:10px;font-size:0.85rem;font-weight:500;z-index:9999;box-shadow:0 4px 24px rgba(0,0,0,0.4);max-width:340px;`;
  toast.textContent = msg;
  document.body.appendChild(toast);
  setTimeout(() => toast.remove(), 4500);
}
