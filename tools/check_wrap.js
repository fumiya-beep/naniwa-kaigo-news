// 折り返しの点検：全ページをスマホ・タブレット・パソコンの幅で開き、
// おかしな折り返し（短い見出しの途中での折り返し、最後の行が1〜2文字だけ、横のはみ出し）を探す。
// 使い方：node tools/check_wrap.js（見つかったら一覧を出して終了コード1）
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..');
const widths = [360, 390, 430, 768, 1280];
const pages = [];
function walk(dir) {
  for (const name of fs.readdirSync(dir)) {
    const full = path.join(dir, name);
    if (['node_modules', '.git', 'tools', 'assets', 'stats'].includes(name)) continue;
    if (fs.statSync(full).isDirectory()) walk(full);
    else if (name.endsWith('.html') && name !== 'stats.html') pages.push(full);
  }
}
walk(root);

// 1行に収まってほしい短い文字（見出し・ボタン・札・メニュー）
const SHORT_SELECTOR = 'h1, h2, h3, h4, button, .badge, .tag, .pill, nav a, .tabs a, summary';
// 最後の行が短すぎないか見る文章
const TEXT_SELECTOR = 'p, li, td, dd, .card-title, .title, h1, h2, h3';

(async () => {
  const browser = await chromium.launch();
  const issues = [];
  for (const width of widths) {
    const context = await browser.newContext({ viewport: { width, height: 900 } });
    await context.route(/abacus|googletagmanager|google-analytics/, (r) => r.abort());
    const page = await context.newPage();
    for (const file of pages) {
      const rel = path.relative(root, file);
      await page.goto('file://' + file);
      await page.evaluate(() => document.fonts && document.fonts.ready);
      const found = await page.evaluate(({ SHORT_SELECTOR, TEXT_SELECTOR }) => {
        const out = [];
        const visible = (el) => {
          const r = el.getBoundingClientRect();
          const s = getComputedStyle(el);
          return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
        };
        // 要素の中の文字を、行ごとに分ける
        const linesOf = (el) => {
          const range = document.createRange();
          const lines = [];
          const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
          let node;
          while ((node = walker.nextNode())) {
            for (let i = 0; i < node.length; i++) {
              const ch = node.data[i];
              if (/\s/.test(ch)) continue;
              range.setStart(node, i);
              range.setEnd(node, i + 1);
              const rects = range.getClientRects();
              if (!rects.length) continue;
              const top = Math.round(rects[0].top);
              let line = lines.find((l) => Math.abs(l.top - top) < 6);
              if (!line) lines.push((line = { top, text: '' }));
              line.text += ch;
            }
          }
          return lines.sort((a, b) => a.top - b.top).map((l) => l.text);
        };
        const name = (el) => el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/)[0] : '');
        const seen = new Set();
        // 短い見出し・ボタンが途中で折れていないか
        for (const el of document.querySelectorAll(SHORT_SELECTOR)) {
          if (!visible(el)) continue;
          const text = el.textContent.replace(/\s+/g, '');
          if (text.length === 0 || text.length > 14) continue;
          const lines = linesOf(el);
          if (lines.length > 1) {
            out.push(`短い文字が折れている（${name(el)}）：${lines.join('／')}`);
            seen.add(el);
          }
        }
        // 最後の行が1〜2文字だけになっていないか（句読点・かっこだけの行も）
        for (const el of document.querySelectorAll(TEXT_SELECTOR)) {
          if (!visible(el) || seen.has(el)) continue;
          if (el.querySelector('p, li, td, h1, h2, h3')) continue;
          const lines = linesOf(el);
          if (lines.length < 2) continue;
          const last = lines[lines.length - 1];
          // 1文字だけ、または ひらがな・記号だけの短い行（言葉の途中で切れた形）を拾う。
          // 「届出」「勤続」のような2文字の言葉が送られるのは自然な折り返しなので拾わない。
          if (last.length === 1 || (last.length <= 3 && /^[\u3041-\u309f、。，．）」』】！？・ー…›]+$/.test(last))) {
            out.push(`最後の行が短い（${name(el)}）：…${lines[lines.length - 2].slice(-8)}／${last}`);
          }
        }
        // 行の頭に閉じかっこ・句読点が来ていないか
        for (const el of document.querySelectorAll(TEXT_SELECTOR)) {
          if (!visible(el) || el.querySelector('p, li, td, h1, h2, h3')) continue;
          const lines = linesOf(el);
          for (let k = 1; k < lines.length; k++) {
            if (/^[、。，．）」』】！？]/.test(lines[k])) { out.push(`行の頭に記号（${name(el)}）：…${lines[k-1].slice(-8)}／${lines[k].slice(0, 6)}`); break; }
          }
        }
        if (document.documentElement.scrollWidth > window.innerWidth + 1) {
          out.push(`横にはみ出している：${document.documentElement.scrollWidth}px`);
        }
        return out;
      }, { SHORT_SELECTOR, TEXT_SELECTOR });
      for (const f of found) issues.push(`${width}px ${rel}：${f}`);
    }
    await context.close();
  }
  await browser.close();
  const unique = [...new Set(issues)];
  if (unique.length) {
    console.log(unique.join('\n'));
    console.log(`\n折り返しの点検：${unique.length}件見つかりました`);
    process.exitCode = 1;
  } else {
    console.log('折り返しの点検：問題なし');
  }
})();
