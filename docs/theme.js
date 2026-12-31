(() => {
  const root = document.documentElement, system = matchMedia('(prefers-color-scheme: dark)');
  let choice;
  try { choice = localStorage.getItem('hog-scheme'); } catch {}
  function apply() {
    const dark = choice ? choice === 'dark' : system.matches;
    root.dataset.theme = dark ? 'dark' : 'light';
    const button = document.getElementById('theme');
    if (button) {
      button.textContent = dark ? '☀ 浅色' : '◐ 深色';
      button.onclick = () => {
        choice = dark ? 'light' : 'dark';
        try { localStorage.setItem('hog-scheme', choice); } catch {}
        apply();
      };
    }
  }
  apply();
  document.addEventListener('DOMContentLoaded', apply);
  system.addEventListener('change', () => { choice = null; apply(); });
})();
