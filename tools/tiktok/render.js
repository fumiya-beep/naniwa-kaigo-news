// TikTokの写真投稿の画像（1080×1920・JPEG）を、決まった見た目の型に文字を流し込んで作る。
// 使い方: node tools/tiktok/render.js <投稿の中身.json> <出力フォルダ>
// 中身の形: {"week":"2026.12.07–13","slides":[{"type":"cover"|"point"|"list"|"end", ...}]}
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const br = (s) => esc(s).replace(/\n/g, "<br>");

const CSS = `*{box-sizing:border-box;margin:0}
body{width:1080px;height:1920px;background:#121821;color:#f6f1e7;font-family:"Noto Sans JP",sans-serif;position:relative;overflow:hidden}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:64px 64px}
.bar{position:absolute;left:0;top:20px;bottom:0;width:16px;background:#f08070}
.wrap{position:absolute;left:94px;right:147px;top:190px;bottom:300px;display:flex;flex-direction:column}
.head{display:flex;justify-content:space-between;align-items:center;font-weight:700;font-size:34px;padding-bottom:34px;border-bottom:2px solid #3a4655}
.head .n{color:#c9ccd0;font-size:26px}
.cover .head .n,.end .head .n{color:#f6b38f}
.label{margin-top:60px;color:#f08070;font-weight:700;font-size:32px}
.cover .label,.end .label{color:#f6b38f}
h1{font-family:"Noto Serif JP",serif;font-weight:700;font-size:84px;line-height:1.32;margin-top:34px;letter-spacing:.01em}
.cover h1{font-size:104px}
.big{font-family:"Noto Serif JP",serif;font-weight:700;font-size:200px;line-height:1;margin-top:40px}
.sub{font-weight:700;font-size:48px;line-height:1.55;margin-top:56px;color:#e9e5dc}
.accent{color:#f08070;font-weight:700;font-size:44px;margin-top:24px}
.box{background:#222c38;padding:38px 30px;margin-top:56px;font-weight:700;font-size:46px;line-height:1.5}
.box small{display:block;font-weight:400;font-size:36px;color:#c9ccd0;margin-top:20px}
.note{margin-top:40px;font-size:38px;color:#c9ccd0;line-height:1.6}
.items{margin-top:60px}
.item{border-top:2px solid #3a4655;padding:26px 12px}
.item:last-child{border-bottom:2px solid #3a4655}
.item b{display:block;color:#f08070;font-size:32px}
.item span{display:block;font-weight:700;font-size:42px;margin-top:8px;line-height:1.45}
.cta{background:#f6c3a4;color:#121821;font-weight:700;font-size:48px;padding:42px 50px;margin-top:70px;white-space:nowrap}
.foot{position:absolute;left:94px;right:147px;bottom:300px;border-top:2px solid #3a4655;padding-top:28px;font-size:30px;color:#c9ccd0}
.dots{position:absolute;left:94px;bottom:240px;display:flex;gap:14px}
.dots i{width:32px;height:5px;background:#c9ccd0;opacity:.6}
.dots i.on{background:#f08070;opacity:1}
.cover .dots i.on,.end .dots i.on{background:#f6b38f}
.rings i{position:absolute;border-radius:50%;border:2px solid rgba(255,255,255,.1)}`;

function slideHtml(s, i, n, week) {
  const dots = Array.from({ length: n }, (_, k) => `<i class="${k <= i ? "on" : ""}"></i>`).join("");
  const num = `${String(i + 1).padStart(2, "0")} / ${String(n).padStart(2, "0")}`;
  let body = "";
  if (s.type === "cover") {
    body = `<p class="label">${esc(s.label || "週刊まとめ")} / ${esc(week)}</p><h1>${br(s.title)}</h1><p class="sub">${br(s.sub)}</p><p class="accent" style="margin-top:110px">スワイプして読む →</p>`;
  } else if (s.type === "point") {
    body = `<p class="label">${esc(s.label)}</p><h1>${br(s.title)}</h1>${s.big ? `<p class="big">${esc(s.big)}</p>` : ""}${s.sub ? `<p class="sub">${br(s.sub)}</p>` : ""}${s.accent ? `<p class="accent">${br(s.accent)}</p>` : ""}${s.box ? `<div class="box">${br(s.box)}${s.boxNote ? `<small>${br(s.boxNote)}</small>` : ""}</div>` : ""}${s.note ? `<p class="note">${br(s.note)}</p>` : ""}`;
  } else if (s.type === "list") {
    body = `<p class="label">${esc(s.label)}</p><h1>${br(s.title)}</h1><div class="items">${(s.items || []).map((it) => `<div class="item"><b>${esc(it.head)}</b><span>${br(it.text)}</span></div>`).join("")}</div>`;
  } else if (s.type === "end") {
    body = `<p class="label">${esc(s.label || "続きはニュースサイトで")}</p><h1>${br(s.title || "手順と公式資料は\n記事でチェック。")}</h1><p class="sub">${br(s.sub || "詳しい解説\nもとの通知\n今後の予定・締切")}</p><div class="cta">「なにわ介護ニュース」で検索</div><p class="sub" style="font-size:42px">あとで見返すなら、この投稿を保存。</p>`;
  }
  const dark = s.type === "cover" || s.type === "end";
  return `<!doctype html><html lang="ja"><head><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;700&family=Noto+Serif+JP:wght@700&display=swap"><style>${CSS}</style></head>
<body class="${s.type}"><div class="grid"></div>${dark ? `<div class="rings">${[700,560,420,280].map((d)=>`<i style="width:${d}px;height:${d}px;right:${-170+(700-d)/2}px;top:${930+(700-d)/2}px"></i>`).join("")}</div>` : `<div class="bar"></div>`}
<div class="wrap"><div class="head"><span>なにわ介護ニュース</span><span class="n">${num}</span></div>${body}</div>
<div class="foot">${esc(s.type === "end" ? "fumiya-beep.github.io/naniwa-kaigo-news/" : s.source || "")}</div><div class="dots">${dots}</div></body></html>`;
}

(async () => {
  const [spec, out] = process.argv.slice(2);
  const data = JSON.parse(fs.readFileSync(spec, "utf8"));
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  const n = data.slides.length;
  for (let i = 0; i < n; i++) {
    await p.setContent(slideHtml(data.slides[i], i, n, data.week || ""), { waitUntil: "networkidle" });
    await p.evaluate(() => document.fonts.ready);
    const over = await p.evaluate(() => {
      const w = document.querySelector(".wrap");
      const last = w.lastElementChild.getBoundingClientRect().bottom;
      const foot = document.querySelector(".foot").getBoundingClientRect().top;
      const wide = [...w.querySelectorAll("*")].some((e) => e.getBoundingClientRect().right > 1080 - 60);
      return last > foot - 10 || wide;
    });
    const file = path.join(out, `${String(i + 1).padStart(2, "0")}.jpg`);
    await p.screenshot({ path: file, type: "jpeg", quality: 90 });
    console.log(file + (over ? "  ※文字があふれています。短くしてください" : ""));
  }
  await b.close();
})();
