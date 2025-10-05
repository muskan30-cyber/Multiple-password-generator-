const API = location.origin;

function getOrCreateDeviceId() {
  let id = localStorage.getItem('device_id');
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem('device_id', id);
  }
  return id;
}

function qs(sel) { return document.querySelector(sel); }
function setStatus(el, data) { el.textContent = typeof data === 'string' ? data : JSON.stringify(data, null, 2); }

async function api(path, opts = {}) {
  const res = await fetch(`${API}${path}`, {
    method: 'GET',
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  });
  const json = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(json.error || res.statusText);
  return json;
}

async function init() {
  const deviceId = getOrCreateDeviceId();
  qs('#deviceId').textContent = deviceId;

  qs('#registerBtn').addEventListener('click', async () => {
    const userId = qs('#userId').value.trim();
    if (!userId) return setStatus(qs('#registerStatus'), 'Enter user id');
    try {
      const data = await api('/api/register_device', {
        method: 'POST',
        body: JSON.stringify({ user_id: userId, device_id: deviceId }),
      });
      setStatus(qs('#registerStatus'), data);
    } catch (e) {
      setStatus(qs('#registerStatus'), String(e));
    }
  });

  qs('#payBtn').addEventListener('click', async () => {
    const userId = qs('#userId').value.trim();
    const qr_data = qs('#qrText').value.trim();
    if (!userId || !qr_data) return setStatus(qs('#payResult'), 'Provide user id and QR');
    try {
      const data = await api('/api/verify_transaction', {
        method: 'POST',
        body: JSON.stringify({ user_id: userId, device_id: deviceId, qr_data }),
      });
      setStatus(qs('#payResult'), data);
    } catch (e) {
      setStatus(qs('#payResult'), String(e));
    }
  });

  qs('#panicBtn').addEventListener('click', async () => {
    const userId = qs('#userId').value.trim();
    if (!userId) return setStatus(qs('#panicResult'), 'Enter user id');
    try {
      const data = await api('/api/panic', {
        method: 'POST',
        body: JSON.stringify({ user_id: userId, device_id: deviceId }),
      });
      setStatus(qs('#panicResult'), data);
    } catch (e) {
      setStatus(qs('#panicResult'), String(e));
    }
  });

  qs('#refreshStatusBtn').addEventListener('click', async () => {
    const userId = qs('#userId').value.trim();
    if (!userId) return setStatus(qs('#accountStatus'), 'Enter user id');
    try {
      const data = await api(`/api/status/${encodeURIComponent(userId)}`);
      setStatus(qs('#accountStatus'), data);
    } catch (e) {
      setStatus(qs('#accountStatus'), String(e));
    }
  });

  setupScanner();
}

function setupScanner() {
  const startBtn = qs('#startScanBtn');
  const stopBtn = qs('#stopScanBtn');
  const video = qs('#video');
  let stream = null;
  let timer = null;

  async function start() {
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      video.srcObject = stream;
      await video.play();
      startBtn.disabled = true;
      stopBtn.disabled = false;
      if ('BarcodeDetector' in window) {
        const detector = new window.BarcodeDetector({ formats: ['qr_code'] });
        timer = setInterval(async () => {
          try {
            const bitmaps = await createImageBitmap(video);
            const codes = await detector.detect(bitmaps);
            if (codes && codes.length) {
              const raw = codes[0].rawValue || '';
              qs('#qrText').value = raw;
              stop();
            }
          } catch {}
        }, 700);
      }
    } catch (e) {
      alert('Camera access failed: ' + e);
    }
  }

  function stop() {
    if (timer) clearInterval(timer);
    timer = null;
    if (stream) { stream.getTracks().forEach(t => t.stop()); }
    startBtn.disabled = false;
    stopBtn.disabled = true;
  }

  startBtn.addEventListener('click', start);
  stopBtn.addEventListener('click', stop);

  qs('#fileInput').addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    if ('BarcodeDetector' in window) {
      const img = await createImageBitmap(file);
      const detector = new window.BarcodeDetector({ formats: ['qr_code'] });
      try {
        const codes = await detector.detect(img);
        if (codes && codes.length) {
          qs('#qrText').value = codes[0].rawValue || '';
        } else {
          alert('No QR found in image. Paste QR text manually.');
        }
      } catch {
        alert('Failed to detect QR. Paste QR text manually.');
      }
    } else {
      alert('QR scanning not supported. Paste QR text manually.');
    }
  });
}

window.addEventListener('DOMContentLoaded', init);
