import os
import re
import threading
import webbrowser
import subprocess
import sys
import json
import time
import socketserver
from http.server import HTTPServer, BaseHTTPRequestHandler

DOWNLOAD_DIR = os.path.expanduser("~/Downloads")

# Shared progress state updated by yt-dlp hooks, read by SSE endpoint
_progress = {"pct": 0, "label": "Starter...", "done": False, "error": None}
_progress_lock = threading.Lock()


def set_progress(pct, label="", done=False, error=None):
    with _progress_lock:
        _progress["pct"] = pct
        _progress["label"] = label
        _progress["done"] = done
        _progress["error"] = error


def get_progress():
    with _progress_lock:
        return dict(_progress)


def install_yt_dlp():
    subprocess.check_call([sys.executable, "-m", "pip", "install", "yt-dlp", "-q"])


def update_yt_dlp():
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-U", "yt-dlp", "-q"])


def check_ffmpeg():
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def strip_ansi(text):
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def make_ydl_opts():
    def progress_hook(d):
        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
            downloaded = d.get("downloaded_bytes", 0)
            speed = strip_ansi(d.get("_speed_str", "")).strip() or ""
            eta = strip_ansi(d.get("_eta_str", "")).strip() or ""
            pct = int(downloaded / total * 90) if total else 0  # reserve 90% for download
            label = f"Laster ned… {pct}%"
            if speed:
                label += f"  {speed}"
            if eta and eta != "Unknown":
                label += f"  ETA {eta}"
            set_progress(pct, label)
        elif status == "finished":
            set_progress(92, "Konverterer til MP3…")

    return {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s"),
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
        "extractor_args": {"youtube": {"player_client": ["android", "web"]}},
        "http_headers": {
            "User-Agent": "Mozilla/5.0 (Linux; Android 11; Pixel 5) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
        },
        "progress_hooks": [progress_hook],
        "quiet": True,
        "no_warnings": True,
        "no_color": True,
    }


def convert(url):
    set_progress(0, "Starter…")

    try:
        import yt_dlp
    except ImportError:
        set_progress(0, "Installerer yt-dlp…")
        install_yt_dlp()
        import yt_dlp

    if not check_ffmpeg():
        set_progress(0, "", done=True, error="ffmpeg mangler. Installer med: brew install ffmpeg")
        return

    ydl_opts = make_ydl_opts()

    def run(opts):
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            return info.get("title", "filen")

    try:
        title = run(ydl_opts)
    except Exception as e:
        error = strip_ansi(str(e))
        if "403" in error or "Forbidden" in error:
            set_progress(0, "Oppdaterer yt-dlp og prøver igjen…")
            update_yt_dlp()
            import importlib
            import yt_dlp as _yt
            importlib.reload(_yt)
            yt_dlp = _yt
            try:
                title = run(make_ydl_opts())
            except Exception as e2:
                set_progress(0, "", done=True, error=strip_ansi(str(e2)))
                return
        else:
            set_progress(0, "", done=True, error=error)
            return

    set_progress(100, f'Ferdig! "{title}.mp3" lagret i ~/Downloads', done=True)


HTML = """<!DOCTYPE html>
<html lang="no">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>YouTube til MP3</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: #1e1e2e; color: #cdd6f4;
    min-height: 100vh; display: flex; align-items: center; justify-content: center;
  }
  .card {
    background: #181825; border: 1px solid #313244; border-radius: 16px;
    padding: 40px; width: 100%; max-width: 520px;
    box-shadow: 0 24px 48px rgba(0,0,0,0.4);
  }
  h1 { font-size: 26px; font-weight: 700; margin-bottom: 6px; }
  p.sub { color: #a6adc8; font-size: 14px; margin-bottom: 28px; }
  label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 6px; color: #a6adc8; }
  input[type=text] {
    width: 100%; padding: 12px 14px; background: #313244;
    border: 1px solid #45475a; border-radius: 8px; color: #cdd6f4;
    font-size: 14px; outline: none; transition: border-color 0.2s;
  }
  input[type=text]:focus { border-color: #89b4fa; }
  button {
    width: 100%; margin-top: 20px; padding: 14px; background: #89b4fa;
    color: #1e1e2e; font-size: 15px; font-weight: 700; border: none;
    border-radius: 8px; cursor: pointer; transition: opacity 0.2s;
  }
  button:hover { opacity: 0.9; }
  button:disabled { opacity: 0.5; cursor: default; }

  .progress-wrap { margin-top: 20px; display: none; }
  .progress-label {
    font-size: 13px; color: #a6adc8; margin-bottom: 8px;
    display: flex; justify-content: space-between;
  }
  .progress-track {
    width: 100%; height: 8px; background: #313244; border-radius: 4px; overflow: hidden;
  }
  .progress-bar {
    height: 100%; width: 0%; background: #89b4fa;
    border-radius: 4px; transition: width 0.4s ease;
  }
  .progress-bar.done { background: #a6e3a1; }
  .progress-bar.error { background: #f38ba8; }

  .status {
    margin-top: 14px; padding: 12px 16px; border-radius: 8px;
    font-size: 14px; display: none;
  }
  .status.ok    { background: #1e3a28; border: 1px solid #a6e3a1; color: #a6e3a1; }
  .status.error { background: #3a1e1e; border: 1px solid #f38ba8; color: #f38ba8; }
</style>
</head>
<body>
<div class="card">
  <h1>YouTube til MP3</h1>
  <p class="sub">Lim inn en URL og trykk konverter — filen lagres i ~/Downloads</p>

  <label for="url">YouTube-URL</label>
  <input type="text" id="url" placeholder="https://www.youtube.com/watch?v=..." autofocus>

  <button id="btn" onclick="startConvert()">Konverter til MP3</button>

  <div class="progress-wrap" id="progressWrap">
    <div class="progress-label">
      <span id="progressLabel">Starter…</span>
      <span id="progressPct">0%</span>
    </div>
    <div class="progress-track">
      <div class="progress-bar" id="progressBar"></div>
    </div>
  </div>

  <div class="status" id="status"></div>
</div>

<script>
let es = null;

function setStatus(type, text) {
  const el = document.getElementById("status");
  el.className = "status " + type;
  el.textContent = text;
  el.style.display = "block";
}

function setProgress(pct, label) {
  document.getElementById("progressWrap").style.display = "block";
  document.getElementById("progressLabel").textContent = label;
  document.getElementById("progressPct").textContent = pct + "%";
  document.getElementById("progressBar").style.width = pct + "%";
}

async function startConvert() {
  const url = document.getElementById("url").value.trim();
  if (!url) { setStatus("error", "Lim inn en URL først."); return; }
  if (!url.startsWith("http")) { setStatus("error", "URL-en ser ikke riktig ut."); return; }

  document.getElementById("btn").disabled = true;
  document.getElementById("status").style.display = "none";
  setProgress(0, "Starter…");

  // Start SSE listener before posting, so we don't miss early events
  if (es) es.close();
  es = new EventSource("/progress");
  es.onmessage = function(e) {
    const d = JSON.parse(e.data);
    setProgress(d.pct, d.label);
    if (d.done) {
      document.getElementById("progressBar").classList.add("done");
      setStatus("ok", d.label);
      document.getElementById("url").value = "";
      es.close();
      document.getElementById("btn").disabled = false;
    }
    if (d.error) {
      document.getElementById("progressBar").classList.add("error");
      setStatus("error", "⚠ " + d.error);
      es.close();
      document.getElementById("btn").disabled = false;
    }
  };

  // Fire the conversion
  fetch("/convert", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url })
  }).catch(() => {
    setStatus("error", "Klarte ikke å kontakte serveren.");
    if (es) es.close();
    document.getElementById("btn").disabled = false;
  });
}

document.getElementById("url").addEventListener("keydown", e => {
  if (e.key === "Enter") startConvert();
});
</script>
</body>
</html>"""


class ThreadedHTTPServer(socketserver.ThreadingMixIn, HTTPServer):
    daemon_threads = True


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path == "/progress":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            try:
                while True:
                    p = get_progress()
                    self.wfile.write(f"data: {json.dumps(p)}\n\n".encode())
                    self.wfile.flush()
                    if p["done"] or p["error"]:
                        break
                    time.sleep(0.4)
            except (BrokenPipeError, ConnectionResetError):
                pass
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML.encode())

    def do_POST(self):
        if self.path != "/convert":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length))

        # Run conversion in a background thread so this response returns immediately
        threading.Thread(target=convert, args=(body.get("url", ""),), daemon=True).start()

        self.send_response(202)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"queued": true}')


def open_browser():
    webbrowser.open("http://localhost:7474")


if __name__ == "__main__":
    server = ThreadedHTTPServer(("localhost", 7474), Handler)
    print("Starter YouTube til MP3...")
    print("Åpner http://localhost:7474 i nettleseren")
    threading.Timer(0.5, open_browser).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAvsluttet.")
