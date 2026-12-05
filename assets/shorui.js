(() => {
  const input = document.querySelector('#shorui-search');
  const buttons = [...document.querySelectorAll('#shorui-scenes button')];
  const rows = [...document.querySelectorAll('#shorui-list tr')];
  const empty = document.querySelector('#shorui-empty');
  let scene = '';
  const normalize = text => text.normalize('NFKC').toLowerCase();
  function filter() {
    const words = normalize(input.value).trim().split(/\s+/).filter(Boolean);
    let count = 0;
    rows.forEach(row => {
      const show = (!scene || row.dataset.scene === scene) && words.every(word => normalize(row.dataset.search).includes(word));
      row.hidden = !show;
      if (show) count++;
    });
    empty.hidden = count !== 0;
  }
  input.addEventListener('input', filter);
  buttons.forEach(button => button.addEventListener('click', () => {
    scene = button.dataset.scene;
    buttons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    filter();
  }));
})();
