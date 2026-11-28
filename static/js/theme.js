// Apply the saved theme before the body renders; failure to access storage is harmless.
(() => {
  try {
    const theme = localStorage.getItem('typemaster-theme');
    if (theme === 'dark' || theme === 'light') document.documentElement.dataset.theme = theme;
  } catch (_) { /* retain the default theme */ }
})();
