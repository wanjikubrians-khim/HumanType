// HumanType Frontend Application Logic

let statusPollInterval = null;
let currentSessionState = 'idle';

// Elements
const tabPaste = document.getElementById('tab-paste');
const tabFile = document.getElementById('tab-file');
const contentPaste = document.getElementById('content-paste');
const contentFile = document.getElementById('content-file');
const documentText = document.getElementById('document-text');
const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const browseBtn = document.getElementById('browse-btn');
const fileStatus = document.getElementById('file-status');

// Metrics
const metricWords = document.getElementById('metric-words');
const metricChars = document.getElementById('metric-chars');
const metricEstTime = document.getElementById('metric-est-time');

// Settings
const wpmSlider = document.getElementById('wpm-slider');
const wpmValue = document.getElementById('wpm-value');
const varianceSlider = document.getElementById('variance-slider');
const varianceValue = document.getElementById('variance-value');
const typoSlider = document.getElementById('typo-slider');
const typoValue = document.getElementById('typo-value');
const pausesToggle = document.getElementById('pauses-toggle');
const countdownSelect = document.getElementById('countdown-select');
const presetButtons = document.querySelectorAll('.preset-btn');

// Action & Monitor
const startBtn = document.getElementById('start-btn');
const monitorCard = document.getElementById('monitor-card');
const monitorStatusText = document.getElementById('monitor-status-text');
const statusIndicator = document.getElementById('status-indicator');
const countdownBox = document.getElementById('countdown-box');
const countdownNum = document.getElementById('countdown-num');
const progressBarFill = document.getElementById('progress-bar-fill');
const pauseBtn = document.getElementById('pause-btn');
const cancelBtn = document.getElementById('cancel-btn');

// Monitor stats
const statProgress = document.getElementById('stat-progress');
const statWords = document.getElementById('stat-words');
const statTimeLeft = document.getElementById('stat-time-left');
const statCurrentWpm = document.getElementById('stat-current-wpm');
const statTypos = document.getElementById('stat-typos');
const toastEl = document.getElementById('toast');

// --- Tab Switching ---
tabPaste.addEventListener('click', () => {
  tabPaste.classList.add('active');
  tabFile.classList.remove('active');
  contentPaste.classList.remove('hidden');
  contentFile.classList.add('hidden');
});

tabFile.addEventListener('click', () => {
  tabFile.classList.add('active');
  tabPaste.classList.remove('active');
  contentFile.classList.remove('hidden');
  contentPaste.classList.add('hidden');
});

// --- Text Metrics Calculation ---
function updateMetrics() {
  const text = documentText.value;
  const chars = text.length;
  const words = text.trim() ? text.trim().split(/\s+/).length : 0;
  const wpm = parseInt(wpmSlider.value, 10);

  metricWords.textContent = words.toLocaleString();
  metricChars.textContent = chars.toLocaleString();

  if (words === 0) {
    metricEstTime.textContent = '0 min';
  } else {
    // Estimating with ~25% extra for thinking pauses and punctuation
    const totalMinutes = (words / wpm) * 1.25;
    if (totalMinutes < 1) {
      metricEstTime.textContent = `${Math.round(totalMinutes * 60)} sec`;
    } else {
      metricEstTime.textContent = `${Math.round(totalMinutes)} min`;
    }
  }
}

documentText.addEventListener('input', updateMetrics);

// --- Settings Sliders ---
wpmSlider.addEventListener('input', (e) => {
  const val = e.target.value;
  wpmValue.textContent = `${val} WPM`;
  presetButtons.forEach(btn => {
    btn.classList.toggle('active', btn.dataset.wpm === val);
  });
  updateMetrics();
});

presetButtons.forEach(btn => {
  btn.addEventListener('click', () => {
    presetButtons.forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    wpmSlider.value = btn.dataset.wpm;
    wpmValue.textContent = `${btn.dataset.wpm} WPM`;
    updateMetrics();
  });
});

varianceSlider.addEventListener('input', (e) => {
  const val = parseInt(e.target.value, 10);
  let label = 'Natural';
  if (val <= 20) label = 'Mechanical';
  else if (val >= 50) label = 'High Fluctuation';
  varianceValue.textContent = `${label} (${val}%)`;
});

typoSlider.addEventListener('input', (e) => {
  typoValue.textContent = `${parseFloat(e.target.value).toFixed(1)}%`;
});

// --- File Drag & Drop & Upload ---
browseBtn.addEventListener('click', () => fileInput.click());

['dragenter', 'dragover'].forEach(name => {
  dropZone.addEventListener(name, (e) => {
    e.preventDefault();
    dropZone.classList.add('dragover');
  });
});

['dragleave', 'drop'].forEach(name => {
  dropZone.addEventListener(name, (e) => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
  });
});

dropZone.addEventListener('drop', (e) => {
  if (e.dataTransfer.files.length) {
    handleFileUpload(e.dataTransfer.files[0]);
  }
});

fileInput.addEventListener('change', () => {
  if (fileInput.files.length) {
    handleFileUpload(fileInput.files[0]);
  }
});

function handleFileUpload(file) {
  const formData = new FormData();
  formData.append('file', file);

  fileStatus.textContent = `Uploading & parsing ${file.name}...`;
  fileStatus.classList.remove('hidden');

  fetch('/api/upload', {
    method: 'POST',
    body: formData
  })
  .then(res => res.json())
  .then(data => {
    if (data.success) {
      documentText.value = data.text;
      fileStatus.textContent = `Loaded "${file.name}" (${data.word_count} words)`;
      tabPaste.click();
      updateMetrics();
      showToast(`Loaded ${file.name} successfully!`);
    } else {
      fileStatus.textContent = `Error: ${data.error}`;
      fileStatus.style.color = '#f85149';
    }
  })
  .catch(err => {
    fileStatus.textContent = `Upload failed: ${err.message}`;
    fileStatus.style.color = '#f85149';
  });
}

// --- Session Execution & Controls ---
startBtn.addEventListener('click', () => {
  const text = documentText.value.trim();
  if (!text) {
    alert('Please paste some text or upload a document first!');
    return;
  }

  const payload = {
    text: text,
    target_wpm: parseFloat(wpmSlider.value),
    variance: parseFloat(varianceSlider.value) / 100.0,
    typo_rate: parseFloat(typoSlider.value) / 100.0,
    thinking_pauses: pausesToggle.checked,
    countdown_seconds: parseInt(countdownSelect.value, 10)
  };

  fetch('/api/start', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: jsonStringify(payload)
  })
  .then(res => res.json())
  .then(data => {
    if (data.success) {
      startMonitoring();
    } else {
      alert(`Could not start: ${data.error}`);
    }
  })
  .catch(err => alert(`Network error: ${err.message}`));
});

pauseBtn.addEventListener('click', () => {
  if (currentSessionState === 'typing') {
    fetch('/api/pause', { method: 'POST' });
  } else if (currentSessionState === 'paused') {
    fetch('/api/resume', { method: 'POST' });
  }
});

cancelBtn.addEventListener('click', () => {
  if (confirm('Are you sure you want to abort typing?')) {
    fetch('/api/cancel', { method: 'POST' });
  }
});

function jsonStringify(obj) {
  return JSON.stringify(obj);
}

// --- Status Polling ---
function startMonitoring() {
  monitorCard.classList.remove('hidden');
  startBtn.disabled = true;

  if (statusPollInterval) clearInterval(statusPollInterval);
  statusPollInterval = setInterval(pollStatus, 300);
}

function pollStatus() {
  fetch('/api/status')
    .then(res => res.json())
    .then(status => {
      currentSessionState = status.state;

      if (status.state === 'countdown') {
        countdownBox.classList.remove('hidden');
        countdownNum.textContent = status.countdown;
        monitorStatusText.textContent = status.message;
        statusIndicator.className = 'pulse-indicator';
        pauseBtn.disabled = true;
      } else if (status.state === 'typing') {
        countdownBox.classList.add('hidden');
        pauseBtn.disabled = false;
        pauseBtn.textContent = 'Pause';
        pauseBtn.className = 'btn btn-warning';
        statusIndicator.className = 'pulse-indicator';
        monitorStatusText.textContent = status.message;

        updateProgressTelemetry(status);
      } else if (status.state === 'paused') {
        countdownBox.classList.add('hidden');
        pauseBtn.disabled = false;
        pauseBtn.textContent = 'Resume';
        pauseBtn.className = 'btn btn-primary';
        statusIndicator.className = 'pulse-indicator paused';
        monitorStatusText.textContent = 'Paused — Keystrokes halted';

        updateProgressTelemetry(status);
      } else if (status.state === 'completed' || status.state === 'cancelled' || status.state === 'error') {
        clearInterval(statusPollInterval);
        statusPollInterval = null;
        startBtn.disabled = false;

        countdownBox.classList.add('hidden');
        updateProgressTelemetry(status);

        if (status.state === 'completed') {
          monitorStatusText.textContent = 'Document finished typing successfully!';
          statusIndicator.className = 'pulse-indicator';
          showToast('Document typing completed successfully.');
        } else if (status.state === 'cancelled') {
          monitorStatusText.textContent = 'Typing cancelled / stopped.';
          statusIndicator.className = 'pulse-indicator cancelled';
          showToast('Typing session aborted.');
        } else if (status.state === 'error') {
          monitorStatusText.textContent = status.message;
          statusIndicator.className = 'pulse-indicator cancelled';
        }
      }
    })
    .catch(() => {});
}

function updateProgressTelemetry(status) {
  progressBarFill.style.width = `${status.percent}%`;
  statProgress.textContent = `${status.percent}%`;
  statWords.textContent = `${status.words_typed} / ${status.total_words}`;
  
  if (status.remaining_seconds >= 60) {
    const mins = Math.floor(status.remaining_seconds / 60);
    const secs = Math.round(status.remaining_seconds % 60);
    statTimeLeft.textContent = `${mins}m ${secs}s`;
  } else {
    statTimeLeft.textContent = `${Math.round(status.remaining_seconds)}s`;
  }

  statCurrentWpm.textContent = status.current_wpm;
  statTypos.textContent = status.typos_made;
}

function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.remove('hidden');
  setTimeout(() => {
    toastEl.classList.add('hidden');
  }, 4000);
}

// Initial calculation
updateMetrics();
