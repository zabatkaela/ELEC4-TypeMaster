"use strict";
for (const button of document.querySelectorAll('.password-toggle')) {
  const field = document.getElementById(button.getAttribute('aria-controls'));
  if (!field) continue;
  button.hidden = false;
  button.addEventListener('click', () => {
    const visible = field.type === 'password';
    field.type = visible ? 'text' : 'password';
    button.setAttribute('aria-pressed', String(visible));
    button.setAttribute('aria-label', `${visible ? 'Hide' : 'Show'} ${button.dataset.label}`);
  });
}
const themeButton = document.getElementById('theme-toggle');
if (themeButton) {
  function updateThemeButton() {
    const dark = document.documentElement.dataset.theme === 'dark';
    themeButton.title = dark ? 'Switch to light mode' : 'Switch to dark mode';
    themeButton.setAttribute('aria-pressed', String(dark));
  }
  themeButton.hidden = false;
  updateThemeButton();
  themeButton.addEventListener('click', () => {
    const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem('typemaster-theme', theme); } catch (_) { /* theme still works */ }
    updateThemeButton();
  });
}
const bio = document.querySelector('[data-bio]');
const count = document.getElementById('bio-count');
if (bio && count) {
  const update = () => { count.textContent = `${bio.value.length} / 300 characters`; };
  bio.addEventListener('input', update);
  update();
}
