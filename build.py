#!/usr/bin/env python3
"""なにわ介護ニュースの静的サイトを data.json から作る。

使い方: python3 build.py
毎朝の更新では data.json だけを書き換えて、このスクリプトを実行する。
"""

import html
import json
import os
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
JST = timezone(timedelta(hours=9))
TOPICS = {
    "money": ("報酬・お金", "介護報酬改定・処遇改善加算・補助金など、お金に関わるニュース"),
    "system": ("制度・デジタル", "介護情報基盤・ケアプランデータ連携・情報公表など、制度と仕組みのニュース"),
    "osaka": ("大阪府・大阪市", "大阪府・大阪市の事業者向けのお知らせ、指導、補助金のニュース"),
    "shogai": ("障がい福祉", "居宅介護・重度訪問介護・同行援護・行動援護・移動支援のニュース"),
}
ROLES = {"keiei": "経営者・管理者", "sase": "サ責・ケアマネ", "genba": "現場の職員"}
WEEK = "月火水木金土日"
NEW_DAYS = 3


def e(s):
    return html.escape(str(s or ""), quote=True)


def safe_url(u):
    return u if isinstance(u, str) and u.startswith("https://") else None


def load():
    with open(os.path.join(HERE, "data.json"), encoding="utf-8") as f:
        return json.load(f)


def write(path, text):
    full = os.path.join(HERE, path)
    os.makedirs(os.path.dirname(full) or HERE, exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)


def jp_date(d):
    return f"{d.year}年{d.month}月{d.day}日（{WEEK[d.weekday()]}）"


def head(site, title, desc, path, root, kind="website", extra=""):
    url = site["baseUrl"] + path
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:site_name" content="{e(site['name'])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="{kind}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(site['baseUrl'] + 'assets/ogp.png')}">
<meta property="og:locale" content="ja_JP">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#15253d">
<link rel="icon" href="{root}assets/icon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="{e(site['name'])}" href="{root}feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;700&family=Shippori+Mincho+B1:wght@800&display=swap">
<link rel="stylesheet" href="{root}assets/style.css">
{extra}
</head>
<body>
<a class="skip" href="#main">本文へ移動</a>
"""


def masthead(site, data, root, current=""):
    up = datetime.fromisoformat(data["updatedAt"]).astimezone(JST)
    cats = "".join(
        f'<li><a href="{root}category/{k}.html"{" aria-current=\"page\"" if current == k else ""}>{e(v[0])}</a></li>'
        for k, v in TOPICS.items()
    )
    home_cur = ' aria-current="page"' if current == "home" else ""
    return f"""<header class="masthead gutter">
  <div class="wrap">
    <div class="dateline"><span>{jp_date(up.date())}　{e(data.get('issue',''))}</span><span>毎朝更新｜{up.hour}時{up.minute:02d}分 更新</span></div>
    <div class="title-row">
      <p class="logo"><a href="{root}index.html"><span class="naniwa">なにわ</span>介護ニュース</a></p>
      <p class="motto">大阪の介護・障がい福祉の事業所のための、毎朝更新のまとめ。国・大阪府・大阪市の発表を、出典と「事業所がすること」つきで。</p>
    </div>
  </div>
</header>
<nav class="cats gutter" aria-label="分野"><ul><li><a href="{root}index.html"{home_cur}>トップ</a></li>{cats}<li><a href="{root}about.html"{' aria-current="page"' if current == 'about' else ''}>編集方針</a></li></ul></nav>
"""


def tags_html(it, today):
    out = []
    added = it.get("addedAt")
    if added and (today - date.fromisoformat(added)).days < NEW_DAYS:
        out.append('<span class="tag new">NEW</span>')
    region = it.get("region") or "全国"
    out.append(f'<span class="tag{" osaka" if region != "全国" else ""}">{e(region)}</span>')
    for t in it.get("topics", []):
        if t != "osaka" and t in TOPICS:
            out.append(f'<span class="tag">{e(TOPICS[t][0])}</span>')
    if it.get("status"):
        out.append(f'<span class="tag wait">{e(it["status"])}</span>')
    return '<div class="tags">' + "".join(out) + "</div>"


def entry_html(it, today, root):
    href = f'{root}articles/{e(it["id"])}.html'
    todo = f'<div class="todo"><b>事業所がすること</b>{e(it["todo"])}</div>' if it.get("todo") else ""
    upd = f'<div class="when">{e(it["updatedNote"])}</div>' if it.get("updatedNote") else ""
    return f"""<article class="entry" id="{e(it['id'])}" data-topic="{e(' '.join(it.get('topics', [])))}" data-role="{e(' '.join(it.get('roles', [])))}">
  <div class="when"><strong>{e(it.get('when'))}</strong>{e(it.get('whenNote'))}</div>
  <div class="body">
    {tags_html(it, today)}
    <h3><a href="{href}">{e(it['title'])}</a></h3>
    <p>{e(it['summary'])}</p>
    {todo}
    {upd}
    <a class="more" href="{href}">出典と詳しい内容を見る</a>
  </div>
</article>"""


def side_html(data, root):
    cal = ""
    for c in data.get("calendar", []):
        cal += f'<li><span class="d">{e(c["label"])}<span class="left" data-left="{e(c["date"])}"></span></span><span>{e(c["text"])}</span></li>'
    links = "".join(
        f'<li><a href="{e(l["url"])}" target="_blank" rel="noopener">{e(l["label"])}</a><small>{e(l["note"])}</small></li>'
        for l in data.get("officialLinks", [])
        if safe_url(l.get("url"))
    )
    return f"""<aside class="side" aria-label="予定と共有">
  <section class="box"><h2>これからの予定</h2><ul class="cal">{cal}</ul></section>
  <section class="box"><h2>職場の仲間に送る</h2>
    <div class="share">
      <a class="line" id="share-line" href="https://social-plugins.line.me/lineit/share" target="_blank" rel="noopener">LINEで送る</a>
      <a class="x" id="share-x" href="https://twitter.com/intent/tweet" target="_blank" rel="noopener">Xで共有する</a>
      <a id="share-fb" href="https://www.facebook.com/sharer/sharer.php" target="_blank" rel="noopener">Facebookで共有する</a>
      <button type="button" id="copy">リンクをコピーする</button>
      <div class="status" id="copy-status" aria-live="polite"></div>
    </div>
  </section>
  <section class="box"><h2>毎朝見ている公式ページ</h2><ul class="links">{links}</ul></section>
</aside>"""


def footer(data, root):
    log = "".join(f"<li>{e(l['date'])}　{e(l['text'])}</li>" for l in data.get("log", [])[:7])
    return f"""<footer class="site gutter">
  <div class="wrap">
    <div><h2>なにわ介護ニュース</h2><p>大阪の介護・障がい福祉の事業所のための、毎朝更新のまとめです。</p><p><a href="{root}about.html">編集方針</a>｜<a href="{root}feed.xml">RSS</a></p></div>
    <div><h2>ご利用にあたって</h2><p>「議論中」は決定ではありません。手続き・金額・期限は、必ずリンク先の公式資料で確かめてください。法令上の判断や個別の相談の代わりにはなりません。</p></div>
    <div><h2>更新の記録</h2><ul>{log}</ul></div>
  </div>
</footer>
<script src="{root}assets/app.js" defer></script>
</body>
</html>
"""


def controls():
    topic = "".join(f'<button type="button" data-v="{k}" aria-pressed="false">{e(v[0])}</button>' for k, v in TOPICS.items())
    role = "".join(f'<button type="button" data-v="{k}" aria-pressed="false">{e(v)}</button>' for k, v in ROLES.items())
    return f"""<div class="controls">
  <div class="search"><label for="q" class="skip">記事を探す</label><input id="q" type="search" placeholder="キーワードで探す（例：処遇改善、移動支援）" autocomplete="off"></div>
  <span class="label" id="lb-topic">分野で絞り込む</span>
  <div class="chips" role="group" aria-labelledby="lb-topic" data-group="topic"><button type="button" data-v="all" aria-pressed="true">すべて</button>{topic}</div>
  <span class="label" id="lb-role">あなたの立場で絞り込む</span>
  <div class="chips" role="group" aria-labelledby="lb-role" data-group="role"><button type="button" data-v="all" aria-pressed="true">すべての人</button>{role}</div>
  <span class="count" id="count" aria-live="polite"></span>
</div>"""


def sorted_items(data):
    return sorted(data["items"], key=lambda it: (it.get("addedAt", ""), it.get("date", "")), reverse=True)


def build_index(site, data, today):
    items = sorted_items(data)
    byid = {it["id"]: it for it in items}
    feat = byid.get(data.get("featured")) or items[0]
    m = data.get("morning", {})
    checked = "".join(f"<li>{e(c)}</li>" for c in m.get("checked", []))
    points = "".join(
        f'<div class="point"><div class="big">{e(p["big"])}</div><div><h3><a href="articles/{e(p["link"])}.html">{e(p["title"])}</a></h3><p>{e(p["text"])}</p></div></div>'
        for p in data.get("points", [])
    )
    ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": site["name"],
        "url": site["baseUrl"],
        "description": site["description"],
        "inLanguage": "ja",
    }
    listld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": site["baseUrl"] + f"articles/{it['id']}.html"}
            for i, it in enumerate(items)
        ],
    }
    extra = "\n".join(
        f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")}</script>'
        for x in (ld, listld)
    )
    title = f"{site['name']}｜大阪の介護・障がい福祉の最新情報を毎朝まとめ"
    out = head(site, title, site["description"], "", "", extra=extra)
    out += masthead(site, data, "", "home")
    out += f"""<main id="main" class="gutter"><div class="wrap">
<section class="morning" aria-label="けさの確認">
  <span class="badge">けさの確認</span>
  <p>{e(m.get('summary'))}</p>
  <div class="meta">新着・更新 {e(m.get('newCount', 0))}件</div>
  <details><summary>確認した情報源を見る</summary><ul>{checked}</ul></details>
</section>
<div class="front">
  <article class="lead">
    <span class="kicker">きょうのトップ</span>
    {tags_html(feat, today)}
    <h2><a href="articles/{e(feat['id'])}.html">{e(feat['title'])}</a></h2>
    <p>{e(feat['summary'])}</p>
    <div class="todo"><b>事業所がすること</b>{e(feat.get('todo'))}</div>
  </article>
  <section class="points" aria-labelledby="h-points"><h2 id="h-points">3分でわかる要点</h2>{points}</section>
</div>
<div class="layout">
  <section aria-labelledby="h-list">
    <h2 class="sec-title" id="h-list">ニュースと役立つ情報 <small>新しい順</small></h2>
    {controls()}
    <div class="list">{''.join(entry_html(it, today, '') for it in items)}</div>
  </section>
  {side_html(data, '')}
</div>
</div></main>
"""
    out += footer(data, "")
    write("index.html", out)


def build_category(site, data, today, key):
    name, desc = TOPICS[key]
    items = [it for it in sorted_items(data) if key in it.get("topics", [])]
    title = f"{name}のニュース｜{site['name']}"
    out = head(site, title, f"{desc}。大阪の介護・障がい福祉の事業所向けに毎朝更新。", f"category/{key}.html", "../")
    out += masthead(site, data, "../", key)
    out += f"""<main id="main" class="gutter"><div class="wrap"><div class="layout">
  <section aria-labelledby="h-cat">
    <h1 class="sec-title" id="h-cat">{e(name)} <small>{len(items)}本</small></h1>
    <p>{e(desc)}を、出典つきでまとめています。</p>
    <div class="list">{''.join(entry_html(it, today, '../') for it in items) or '<p>まだ記事はありません。</p>'}</div>
  </section>
  {side_html(data, '../')}
</div></div></main>
"""
    out += footer(data, "../")
    write(f"category/{key}.html", out)


def build_article(site, data, today, it):
    path = f"articles/{it['id']}.html"
    srcs = "".join(
        f'<li><a href="{e(s["url"])}" target="_blank" rel="noopener"><span class="k">{e(s.get("kind", "出典"))}</span>{e(s.get("label"))}</a></li>'
        for s in it.get("sources", [])
        if safe_url(s.get("url"))
    )
    rel = [x for x in sorted_items(data) if x["id"] != it["id"] and set(x.get("topics", [])) & set(it.get("topics", []))][:4]
    rel_html = "".join(f'<li><a href="{e(x["id"])}.html">{e(x["title"])}</a></li>' for x in rel)
    roles = "・".join(ROLES[r] for r in it.get("roles", []) if r in ROLES)
    ld = {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": it["title"],
        "description": it["summary"],
        "datePublished": it.get("addedAt") or it.get("date"),
        "dateModified": (it.get("modifiedAt") or it.get("addedAt") or it.get("date")),
        "inLanguage": "ja",
        "image": [site["baseUrl"] + "assets/ogp.png"],
        "author": {"@type": "Organization", "name": "なにわ介護ニュース編集部", "url": site["baseUrl"] + "about.html"},
        "publisher": {"@type": "Organization", "name": site["name"]},
        "mainEntityOfPage": site["baseUrl"] + path,
        "citation": [s["url"] for s in it.get("sources", []) if safe_url(s.get("url"))],
    }
    crumbs = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "トップ", "item": site["baseUrl"]},
            {"@type": "ListItem", "position": 2, "name": it["title"], "item": site["baseUrl"] + path},
        ],
    }
    extra = "\n".join(
        f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")}</script>' for x in (ld, crumbs)
    )
    desc = it["summary"][:110]
    out = head(site, f"{it['title']}｜{site['name']}", desc, path, "../", "article", extra)
    out += masthead(site, data, "../")
    upd = f"｜{e(it['updatedNote'])}" if it.get("updatedNote") else ""
    out += f"""<main id="main" class="gutter"><div class="wrap"><div class="layout">
<article class="article">
  <div class="crumbs"><a href="../index.html">トップ</a> ＞ 記事</div>
  {tags_html(it, today)}
  <h1>{e(it['title'])}</h1>
  <div class="dates">{e(it.get('when'))}（{e(it.get('whenNote'))}）｜掲載 {e(it.get('addedAt'))}{upd}</div>
  <p class="summary">{e(it['summary'])}</p>
  <div class="todo"><b>事業所がすること</b>{e(it.get('todo'))}</div>
  <p class="dates">特に関係がある人：{e(roles or 'すべての人')}</p>
  <section class="sources"><h2>出典</h2><ul>{srcs}</ul><p class="dates">「公式」は国・府・市などの資料、「報道」は新聞などの記事、「解説」は事業者や専門家による解説です。金額や期限は必ず公式資料で確かめてください。</p></section>
  <section class="related"><h2>関連する記事</h2><ul>{rel_html or '<li>まだありません</li>'}</ul></section>
</article>
{side_html(data, '../')}
</div></div></main>
"""
    out += footer(data, "../")
    write(path, out)


def build_about(site, data):
    out = head(site, f"編集方針｜{site['name']}", "なにわ介護ニュースの編集方針と、情報の集め方・確かめ方。", "about.html", "")
    out += masthead(site, data, "", "about")
    out += """<main id="main" class="gutter"><div class="wrap page">
<h1>編集方針</h1>
<p>なにわ介護ニュースは、大阪の介護・障がい福祉の事業所で働く人のための、毎朝更新のまとめサイトです。忙しい朝でも、ここを見れば今日知っておきたいことが3分でわかる、を目指しています。</p>
<h2>毎朝確かめていること</h2>
<p>厚生労働省（介護給付費分科会・介護保険部会・障害福祉サービス等報酬改定検討チーム・介護保険最新情報）、大阪府と大阪市の事業者向けのお知らせ、介護サービス情報公表センター（大阪）、新聞と専門メディアの記事を確認しています。新しい発表が無い日も、確認したことを「けさの確認」に残します。</p>
<h2>書き方の決まり</h2>
<ul>
<li>すべての記事に出典を付け、「公式」「報道」「解説」を区別します。公式資料をできるだけ先に載せます。</li>
<li>「議論中」のことを、決まったことのようには書きません。</li>
<li>金額や期限は、出典にある数字だけを書きます。</li>
<li>処分を受けた事業者の名前や個人の名前は載せません。</li>
<li>「事業所がすること」は、確かめること・準備することの目安です。法令上の判断や個別の相談の代わりにはなりません。</li>
</ul>
<h2>続報と訂正</h2>
<p>続報があったときは、元の記事を直して「続報を反映」と書きます。誤りに気づいたときは、すぐに直して記事の中に訂正したことを書きます。</p>
</div></main>
"""
    out += footer(data, "")
    write("about.html", out)


def build_404(site, data):
    out = head(site, f"ページが見つかりません｜{site['name']}", "お探しのページは見つかりませんでした。", "404.html", "/naniwa-kaigo-news/")
    out += masthead(site, data, "/naniwa-kaigo-news/")
    out += '<main id="main" class="gutter"><div class="wrap page"><h1>ページが見つかりません</h1><p>記事の場所が変わったか、削除された可能性があります。<a href="/naniwa-kaigo-news/index.html">トップページ</a>から探してください。</p></div></main>'
    out += footer(data, "/naniwa-kaigo-news/")
    write("404.html", out)


def build_feeds(site, data):
    items = sorted_items(data)
    up = data["updatedAt"]
    urls = ["", "about.html"] + [f"category/{k}.html" for k in TOPICS] + [f"articles/{it['id']}.html" for it in items]
    sm = "".join(f"<url><loc>{e(site['baseUrl'] + u)}</loc><lastmod>{e(up[:10])}</lastmod></url>" for u in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {site['baseUrl']}sitemap.xml\n")
    def rfc822(d):
        dt = datetime.fromisoformat(d + "T07:00:00+09:00")
        return dt.strftime("%a, %d %b %Y %H:%M:%S +0900")
    rss = "".join(
        f"<item><title>{e(it['title'])}</title><link>{e(site['baseUrl'] + 'articles/' + it['id'] + '.html')}</link><guid>{e(site['baseUrl'] + 'articles/' + it['id'] + '.html')}</guid><pubDate>{rfc822(it.get('addedAt') or it['date'])}</pubDate><description>{e(it['summary'])}</description></item>"
        for it in items[:30]
    )
    write("feed.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{e(site["name"])}</title><link>{e(site["baseUrl"])}</link><description>{e(site["description"])}</description><language>ja</language>{rss}</channel></rss>\n')
    write(".nojekyll", "")


def check(data):
    ids = [it["id"] for it in data["items"]]
    assert len(ids) == len(set(ids)), "記事のidが重複しています"
    for p in data.get("points", []):
        assert p["link"] in ids, f"要点のリンク先 {p['link']} がありません"
    for it in data["items"]:
        for s in it.get("sources", []):
            assert safe_url(s.get("url")), f"{it['id']} の出典のURLが https ではありません"
        for t in it.get("topics", []):
            assert t in TOPICS, f"{it['id']} の分野 {t} が不明です"


def main():
    data = load()
    check(data)
    site = data["site"]
    today = datetime.fromisoformat(data["updatedAt"]).astimezone(JST).date()
    build_index(site, data, today)
    for k in TOPICS:
        build_category(site, data, today, k)
    for it in data["items"]:
        build_article(site, data, today, it)
    build_about(site, data)
    build_404(site, data)
    build_feeds(site, data)
    print(f"作成しました：記事{len(data['items'])}本、分野{len(TOPICS)}ページ")


if __name__ == "__main__":
    main()
