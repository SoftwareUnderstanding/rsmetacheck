// rsmetacheck docs — light/dark theme toggle (shared).
// Injects a small toggle button (top-right) and switches the theme by setting
// data-theme on <html>. The choice persists in localStorage across pages, so a
// chosen mode follows the reader from one page to the next. With no saved
// choice, the OS preference still applies.
(function () {
  if (document.querySelector('.theme-toggle')) return;

  var btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'theme-toggle';
  btn.setAttribute('aria-label', 'Toggle light and dark mode');
  document.body.appendChild(btn);

  var mq = window.matchMedia('(prefers-color-scheme: dark)');
  var KEY = 'rsmetacheck-theme';

  function currentTheme() {
    var t = document.documentElement.dataset.theme;
    if (t === 'dark' || t === 'light') return t;
    return mq.matches ? 'dark' : 'light';
  }

  function sync() {
    btn.textContent = currentTheme() === 'dark' ? 'Light' : 'Dark';
  }

  function apply(theme) {
    document.documentElement.dataset.theme = theme;
    sync();
    try { window.dispatchEvent(new CustomEvent('themechange', { detail: { theme: theme } })); } catch (e) {}
  }

  // Restore the saved choice before first paint so pages never flash the OS theme.
  try {
    var saved = window.localStorage.getItem(KEY);
    if (saved === 'dark' || saved === 'light') {
      document.documentElement.dataset.theme = saved;
    }
  } catch (e) { /* storage unavailable — fall back to OS preference */ }

  btn.addEventListener('click', function () {
    var root = document.documentElement;
    var next = currentTheme() === 'dark' ? 'light' : 'dark';
    root.classList.add('theming');
    apply(next);
    try { window.localStorage.setItem(KEY, next); } catch (e) {}
    window.setTimeout(function () { root.classList.remove('theming'); }, 260);
  });

  sync();
})();
