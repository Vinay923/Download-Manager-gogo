# IDM Project — Session State

## Last updated: 2026-06-17

## Project
Building a production-quality IDM (Internet Download Manager) clone.
- **Chrome Extension (MV3)** — intercepts download links, sends to local app
- **Desktop app** — receives links, manages downloads (resume, speed control, scheduling)

## Project Path
- Windows: `C:\Users\abhin\OneDrive\Desktop\IDM\`
- WSL: `/mnt/c/Users/abhin/OneDrive/Desktop/IDM/`

## Files Written

### Extension (`extension/`)
- `manifest.json` — MV3, permissions: downloads + storage, host_permissions: <all_urls>
- `background.js` — service worker; listens to chrome.downloads.onCreated, cancels Chrome's download, POSTs to localhost:6677/download
- `popup.html` — toggle button UI (blue gradient header, green/gray button, status dot)
- `popup.js` — reads/writes chrome.storage.local { enabled: true }

### Python stub (`stub_server.py` at root)
- HTTP server on localhost:6677
- POST /download receives { url, filename, referrer }
- Downloads file to ~/Downloads/IDM/ using requests, with progress %
- Response sent immediately; download runs in daemon thread

## Current Status
- All 5 files written and loaded in Chrome (extension working, needs adjustments)
- stub_server.py tested
- background.js fully explained and understood (arrow functions, async/await, destructuring, ternary, template literals, fetch API)

## Approach / Agreements
- Learning-first: understand every concept before using it
- Production quality: proper error handling, clean architecture
- Explain every API and concept before writing code
- No rushing — depth over speed
- Session continuity: read this file at start of each session

## Next Step (2026-06-17)
- Revisit extension — make the adjustments needed (user knows what needs fixing)
- Continue building out the desktop app / download manager side
