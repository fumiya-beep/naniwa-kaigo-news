(() => {
  const input = document.querySelector('#jiten-search');
  const entries = [...document.querySelectorAll('.jiten-entry')];
  const empty = document.querySelector('#jiten-empty');
  const normalize = s => s.normalize('NFKC').toLowerCase().replace(/[ァ-ヶ]/g, c => String.fromCharCode(c.charCodeAt(0) - 0x60));
  const rows = ['あいうえおぁぃぅぇぉ', 'かきくけこがぎぐげご', 'さしすせそざじずぜぞ', 'たちつてとだぢづでどっ', 'なにぬねの', 'はひふへほばびぶべぼぱぴぷぺぽ', 'まみむめも', 'やゆよゃゅょ', 'らりるれろ', 'わをん'];
  let category = '', kana = '';
  function filter() {
    const query = normalize(input.value.trim());
    let count = 0;
    entries.forEach(entry => {
      const first = normalize(entry.dataset.yomi)[0] || '';
      const index = 'あかさたなはまやらわ'.indexOf(kana);
      const show = normalize(entry.dataset.search + ' ' + (entry.dataset.aliasYomi || '')).includes(query) && (!category || entry.dataset.category === category) && (!kana || rows[index].includes(first));
      entry.hidden = !show;
      if (show) count++;
    });
    empty.hidden = count > 0;
  }
  input.addEventListener('input', filter);
  for (const [selector, key] of [['#jiten-categories', 'category'], ['#jiten-kana', 'kana']]) {
    document.querySelector(selector).addEventListener('click', event => {
      const button = event.target.closest('button');
      if (!button) return;
      if (key === 'category') category = button.dataset.category; else kana = button.dataset.kana;
      document.querySelectorAll(selector + ' button').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
      filter();
    });
  }
  function openHash() {
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    const entry = entries.find(x => x.id === id);
    if (!entry) return;
    input.value = ''; category = ''; kana = '';
    document.querySelectorAll('.jiten-buttons button').forEach(b => b.setAttribute('aria-pressed', String(!(b.dataset.category || b.dataset.kana))));
    filter(); entry.open = true; entry.scrollIntoView();
  }
  window.addEventListener('hashchange', openHash);
  if (location.hash) openHash();
})();
