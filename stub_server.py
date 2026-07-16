"""
IDM Stub Server — listens on localhost:6677
Receives download jobs from the Chrome extension and downloads them simply.
"""

import json
import os
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

from curl_cffi import requests

DOWNLOAD_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "IDM")
PORT = 6677

SEP = "─" * 60


def log(label: str, value: str = ""):
    if value:
        print(f"  {label:<18} {value}")
    else:
        print(f"  {label}")


def probe_url(url: str, headers: dict) -> tuple[bool, str]:
    """Check if URL is directly downloadable without starting the actual download.
    Tries HEAD first. If server blocks HEAD (405), falls back to GET stream=True
    and closes immediately after reading headers — body never downloaded.
    Returns (True, 'ok') or (False, reason).
    """
    try:
        resp = requests.head(url, headers=headers, timeout=15, impersonate="chrome120")

        if resp.status_code == 405:
            resp = requests.get(url, headers=headers, stream=True, timeout=15, impersonate="chrome120")
            resp.close()

        ct     = resp.headers.get("Content-Type", "").lower()
        status = resp.status_code

        if status in (401, 403, 407):
            return False, f"auth required (HTTP {status})"
        if status >= 400:
            return False, f"HTTP {status}"
        if "text/html" in ct:
            return False, "captcha or login page"
        return True, "ok"

    except Exception as e:
        return False, f"connection error: {e}"


def download_file(url: str, filename: str, referrer: str, cookies: str = ""):
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    filename = filename or urllib.parse.unquote(url.split("/")[-1].split("?")[0]) or "download"
    filepath = os.path.join(DOWNLOAD_DIR, filename)

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "Referer": referrer,
        "Cookie": cookies,
    }

    print(f"\n{SEP}")
    print(f"  NEW DOWNLOAD JOB")
    print(SEP)
    log("URL:",      url)
    log("Filename:", filename)
    log("Save to:",  filepath)
    log("Referrer:", referrer or "(none)")
    if cookies:
        # Show first 100 chars so you can see which cookies are present
        preview = cookies[:100] + ("..." if len(cookies) > 100 else "")
        log("Cookies:", preview)
        log("Cookie count:", str(cookies.count(";") + 1))
    else:
        log("Cookies:", "NONE  <-- extension may not have sent them")

    print(f"\n  [→] Connecting to server...")

    try:
        resp = requests.get(url, headers=headers, stream=True, timeout=60, impersonate="chrome120")

        print(f"  [←] Status:     {resp.status_code} {resp.reason}")
        print(f"  [←] Content-Type:  {resp.headers.get('Content-Type', '?')}")
        print(f"  [←] Content-Length:{resp.headers.get('Content-Length', 'unknown')} bytes")
        print(f"  [←] Server:        {resp.headers.get('Server', '?')}")

        resp.raise_for_status()

        total    = int(resp.headers.get("Content-Length", 0))
        received = 0

        print(f"\n  [↓] Downloading...")
        with open(filepath, "wb") as f:
            for chunk in resp.iter_content(chunk_size=65536):
                f.write(chunk)
                received += len(chunk)
                if total:
                    pct  = received * 100 // total
                    bars = "█" * (pct // 5) + "░" * (20 - pct // 5)
                    print(f"\r  [{bars}] {pct:3d}%  {received:,} / {total:,} bytes", end="", flush=True)

        print(f"\n\n  [✓] Done: {filename}")
        print(SEP)

    except Exception as e:
        print(f"\n  [✗] FAILED: {e}")
        print(SEP)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # silence default per-request noise

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()

    def do_POST(self):
        if self.path != "/download":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", 0))
        body   = json.loads(self.rfile.read(length))

        url      = body.get("url", "")
        filename = body.get("filename", "")
        referrer = body.get("referrer", "")
        cookies  = body.get("cookies", "")

        print(f"\n  [Extension → Server] Job received for: {url[:80]}")

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            "Referer": referrer,
            "Cookie": cookies,
        }

        downloadable, reason = probe_url(url, headers)

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self._cors()
        self.end_headers()

        if not downloadable:
            print(f"  [✗] Probe failed — falling back to Chrome: {reason}")
            self.wfile.write(json.dumps({"status": "fallback", "reason": reason}).encode())
            return

        print(f"  [✓] Probe passed — queuing download")
        self.wfile.write(json.dumps({"status": "queued"}).encode())

        threading.Thread(
            target=download_file,
            args=(url, filename, referrer, cookies),
            daemon=True
        ).start()


if __name__ == "__main__":
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    print(SEP)
    print(f"  IDM STUB SERVER")
    print(SEP)
    print(f"  Listening on  http://localhost:{PORT}")
    print(f"  Saving to     {DOWNLOAD_DIR}")
    print(f"  Ctrl+C to stop")
    print(SEP + "\n")
    server = HTTPServer(("localhost", PORT), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[IDM] Stopped.")
