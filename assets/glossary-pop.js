(() => {
  let pop = null, trigger = null;
  function close() {
    if (!pop) return;
    pop.remove();
    trigger.setAttribute('aria-expanded', 'false');
    pop = null;
  }
  document.addEventListener('click', event => {
    const link = event.target.closest('.glossary-link');
    if (!link) { if (pop && !pop.contains(event.target)) close(); return; }
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
    event.preventDefault();
    if (trigger === link && pop) { close(); return; }
    close();
    trigger = link;
    pop = document.createElement('div');
    pop.className = 'glossary-popover';
    pop.setAttribute('role', 'dialog');
    pop.setAttribute('aria-label', 'ことばの説明');
    const title = document.createElement('strong');
    title.textContent = link.dataset.term;
    const description = document.createElement('p');
    description.textContent = link.dataset.short;
    const more = document.createElement('a');
    more.href = link.dataset.page;
    more.textContent = 'ことば辞典でくわしく ›';
    const button = document.createElement('button');
    button.type = 'button'; button.textContent = '閉じる';
    button.addEventListener('click', () => { close(); link.focus(); });
    pop.append(title, description, more, button);
    document.body.append(pop);
    link.setAttribute('aria-expanded', 'true');
    const rect = link.getBoundingClientRect();
    const width = pop.offsetWidth, height = pop.offsetHeight;
    pop.style.left = Math.max(8, Math.min(rect.left, window.innerWidth - width - 8)) + 'px';
    pop.style.top = Math.max(8, Math.min(rect.bottom + 8, window.innerHeight - height - 8)) + 'px';
    button.focus();
  });
  document.addEventListener('keydown', event => { if (event.key === 'Escape' && pop) { const link = trigger; close(); link.focus(); } });
  window.addEventListener('resize', close);
  window.addEventListener('scroll', close, true);
})();
