const IDM_SERVER = 'http://localhost:6677/download';
const BYPASS_SET_CAPACITY = 20;

// LRU set for URLs we've handed back to Chrome — prevents re-intercepting them.
// Entries are normally deleted within milliseconds; the capacity cap is a safety
// net so forgotten entries (if onCreated never fires again) don't leak forever.
class LRUSet {
  constructor(capacity) {
    this.capacity = capacity;
    this.map = new Map(); // Map preserves insertion order — oldest entry is always first
  }

  has(url) {
    return this.map.has(url);
  }

  add(url) {
    if (this.map.has(url)) {
      // Refresh: move to most-recently-used position
      this.map.delete(url);
    } else if (this.map.size >= this.capacity) {
      // Evict the oldest (least recently used) entry
      this.map.delete(this.map.keys().next().value);
    }
    this.map.set(url, true);
  }

  delete(url) {
    this.map.delete(url);
  }
}

const bypassSet = new LRUSet(BYPASS_SET_CAPACITY);

chrome.downloads.onCreated.addListener(async (item) => {
  // If we put this URL in bypassSet, Chrome is handling it natively — don't intercept
  if (bypassSet.has(item.url)) {
    bypassSet.delete(item.url);
    return;
  }

  const { enabled } = await chrome.storage.local.get({ enabled: true });
  if (!enabled) return;

  chrome.downloads.cancel(item.id);

  const filename = item.filename
    ? item.filename.split(/[\\/]/).pop()
    : decodeURIComponent(item.url.split('/').pop().split('?')[0]) || 'download';

  const rawCookies = await chrome.cookies.getAll({ url: item.url });
  const cookieHeader = rawCookies.map(c => `${c.name}=${c.value}`).join('; ');

  const payload = {
    url: item.url,
    filename,
    referrer: item.referrer || '',
    cookies: cookieHeader
  };

  // Re-trigger Chrome's native download for this URL
  const fallbackToChrome = () => {
    bypassSet.add(item.url);
    chrome.downloads.download({ url: item.url, filename });
  };

  try {
    const res = await fetch(IDM_SERVER, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (!res.ok) {
      console.error('IDM server error:', res.status);
      fallbackToChrome();
      return;
    }

    const data = await res.json();

    if (data.status === 'fallback') {
      console.warn('IDM falling back to Chrome —', data.reason);
      fallbackToChrome();
    }

  } catch (err) {
    console.error('IDM server unreachable:', err.message);
    fallbackToChrome();
  }
});
