(() => {
  const widget = document.querySelector('.likes-widget');
  if (!widget) return;
  const id = widget.dataset.counterId;
  const button = widget.querySelector('button');
  const label = widget.querySelector('.likes-label');
  const count = widget.querySelector('.likes-count');
  const base = 'https://abacus.jasoncameron.dev/';
  const key = 'naniwa-kaigo-news/';
  const storageKey = 'like-' + id;
  let liked = false;
  try { liked = localStorage.getItem(storageKey) === '1'; } catch (_) {}
  if (liked) { button.disabled = true; label.textContent = 'ありがとう！'; }
  async function request(action, counter) {
    try {
      const response = await fetch(base + action + '/' + key + counter + '-' + encodeURIComponent(id));
      if (!response.ok) return null;
      const data = await response.json();
      if (data.exists === false) return 0;
      return Number.isFinite(data.value) && data.value >= 0 ? data.value : null;
    } catch (_) { return null; }
  }
  async function init() {
    let viewed = false;
    try { viewed = sessionStorage.getItem('view-' + id) === '1'; } catch (_) {}
    if (!viewed) {
      const value = await request('hit', 'view');
      if (value !== null) { try { sessionStorage.setItem('view-' + id, '1'); } catch (_) {} }
    }
  }
  init();
  request('info', 'like').then(value => { if (value !== null && !liked) count.textContent = value; else if (value !== null && !count.textContent) count.textContent = value; });
  button.addEventListener('click', async () => {
    if (liked || button.disabled) return;
    button.disabled = true;
    const value = await request('hit', 'like');
    if (value === null) { button.disabled = false; count.textContent = ''; return; }
    liked = true;
    try { localStorage.setItem(storageKey, '1'); } catch (_) {}
    label.textContent = 'ありがとう！';
    count.textContent = value;
    const effects = widget.querySelector('.likes-effects');
    effects.textContent = '';
    ['♥', '●', '✦', '♥', '●', '✦'].forEach((symbol, i) => {
      const particle = document.createElement('span');
      particle.textContent = symbol;
      particle.style.setProperty('--i', i);
      effects.appendChild(particle);
    });
    setTimeout(() => { effects.textContent = ''; }, 1100);
  });
})();
