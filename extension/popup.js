const btn        = document.getElementById('toggleBtn');
const statusText = document.getElementById('statusText');
const dot        = document.getElementById('dot');

// Load saved state on open (default: enabled)
chrome.storage.local.get({ enabled: true }, ({ enabled }) => render(enabled));

btn.addEventListener('click', () => {
  chrome.storage.local.get({ enabled: true }, ({ enabled }) => {
    const next = !enabled;
    chrome.storage.local.set({ enabled: next });
    render(next);
  });
});

function render(enabled) {
  if (enabled) {
    statusText.textContent  = 'Active';
    dot.className           = 'dot active';
    btn.textContent         = 'Disable IDM';
    btn.className           = 'enabled';
  } else {
    statusText.textContent  = 'Inactive';
    dot.className           = 'dot inactive';
    btn.textContent         = 'Enable IDM';
    btn.className           = 'disabled';
  }
}
