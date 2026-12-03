(() => {
  const items = JSON.parse(document.getElementById('stats-data').textContent);
  const body = document.getElementById('stats-body');
  const status = document.getElementById('stats-status');
  let sort = 'likes', direction = -1;
  function render() {
    const ordered = [...items].sort((a, b) => {
      const x = a[sort], y = b[sort];
      if (x == null) return y == null ? 0 : 1;
      if (y == null) return -1;
      return (typeof x === 'string' ? x.localeCompare(y, 'ja') : x - y) * direction;
    });
    body.replaceChildren();
    ordered.forEach(item => {
      const tr = document.createElement('tr');
      [item.title, item.type, item.views, item.likes, item.rate == null ? null : (item.rate * 100).toFixed(1) + '%'].forEach(value => {
        const td = document.createElement('td'); td.textContent = value == null ? '–' : value; tr.appendChild(td);
      });
      body.appendChild(tr);
    });
  }
  document.querySelectorAll('[data-sort]').forEach(button => button.addEventListener('click', () => {
    const next = button.dataset.sort;
    direction = next === sort ? -direction : (next === 'title' || next === 'type' ? 1 : -1);
    sort = next; render();
  }));
  async function get(key) {
    try {
      const response = await fetch('https://abacus.jasoncameron.dev/get/naniwa-kaigo-news/' + key);
      if (response.status === 404) return 0;
      if (!response.ok) return null;
      const data = await response.json();
      return Number.isFinite(data.value) && data.value >= 0 ? data.value : null;
    } catch (_) { return null; }
  }
  async function load() {
    let failures = 0;
    for (const item of items) {
      item.views = await get('view-' + encodeURIComponent(item.id));
      await new Promise(resolve => setTimeout(resolve, 300));
      item.likes = await get('like-' + encodeURIComponent(item.id));
      await new Promise(resolve => setTimeout(resolve, 300));
      if (item.views === null || item.likes === null) failures++;
      item.rate = item.views > 0 && item.likes !== null ? item.likes / item.views : null;
      render();
    }
    status.textContent = failures ? '取得できなかった項目があります。' : '取得しました。';
  }
  render(); load();
})();
