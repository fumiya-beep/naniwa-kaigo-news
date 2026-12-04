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
  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
  async function get(key) {
    for (let attempt = 0; attempt < 4; attempt++) {
      try {
        const response = await fetch('https://abacus.jasoncameron.dev/info/naniwa-kaigo-news/' + key, {cache: 'no-store'});
        if (response.status === 429) { await wait(11000); continue; }
        if (!response.ok) { await wait(2000); continue; }
        const data = await response.json();
        if (data.exists === false) return 0;
        return Number.isFinite(data.value) && data.value >= 0 ? data.value : null;
      } catch (_) { await wait(2000); }
    }
    return null;
  }
  async function load() {
    const failed = [];
    for (const item of items) {
      item.views = await get('view-' + encodeURIComponent(item.id));
      await wait(450);
      item.likes = await get('like-' + encodeURIComponent(item.id));
      await wait(450);
      if (item.views === null || item.likes === null) failed.push(item.title);
      status.textContent = '読み込み中…（' + (items.indexOf(item) + 1) + '／' + items.length + '）';
      item.rate = item.views > 0 && item.likes !== null ? item.likes / item.views : null;
      render();
    }
    status.textContent = failed.length ? '読めなかった記事が' + failed.length + '件あります（少し待ってページを開き直してください）：' + failed.join('、') : 'すべて読み込みました。0は、まだ一度も数えられていない記事です。';
  }
  render(); load();
})();
