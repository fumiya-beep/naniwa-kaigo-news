#!/usr/bin/env python3
"""なにわ介護ニュースの静的サイトを data.json から作る。

使い方: python3 build.py
毎朝の更新では data.json だけを書き換えて、このスクリプトを実行する。
"""

import re
import html
import json
import os
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser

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
# 見た目の設定が変わったら、iPhoneなどに古いものが残らないよう、ファイル名に印（中身の要約）を付ける
import hashlib as _h
HOME_V = _h.sha1(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "home.css"), "rb").read()).hexdigest()[:8] if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "home.css")) else "0"
PAPER_V = _h.sha1(open(os.path.join(HERE, "assets", "paper.css"), "rb").read()).hexdigest()[:8]
ASSET_V = _h.sha1(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "style.css"), "rb").read()).hexdigest()[:8]


STATUS_LABEL = {"議論中": "話し合い中"}


def status_label(v):
    return STATUS_LABEL.get(v, v)


CURRENT = ' aria-current="page"'
LT_ESC = "\\u003c"  # JSON-LD の中の「<」を安全な形にする（古いPythonでも動く書き方）


def e(s):
    return html.escape(str(s or ""), quote=True)


# 数字と単位は一まとまりにする。折り返し候補は、文字の種類が変わる所（ひらがな→漢字・カタカナ・数字など、
# カタカナ⇔漢字）と、句読点・「・」の後、かっこの外側だけ。言葉の途中（障が／い、こと／ば）では折らない。
_NUMBER = re.compile(r"(?:月)?[0-9０-９]+(?:[.,．][0-9０-９]+)?(?:年度|年|月|日|時間|分|秒|万円|千円|億円|円|％|%|人|件|回|本|か月|ヶ月|割|歳)(?:[0-9０-９]+(?:年|月|日|時間|分|秒))*")
_OPEN = "「『（【［"
_CLOSE = "」』）】］"
_NO_BEFORE = "、。，．！？!?ー〜…・" + _CLOSE


def _kind(ch):
    o = ord(ch)
    if 0x3041 <= o <= 0x309F:
        return "hira"
    if 0x30A0 <= o <= 0x30FF or 0xFF66 <= o <= 0xFF9F:
        return "kata"
    if 0x4E00 <= o <= 0x9FFF or ch in "々〆":
        return "kanji"
    if ch.isdigit() or ch.isascii() and ch.isalnum() or 0xFF10 <= o <= 0xFF5A:
        return "alnum"
    return "other"


def wrap_text(text):
    """HTML本文のテキストに折り返し候補を入れる。入力はエスケープ済み。"""
    protected = [(m.start(), m.end()) for m in _NUMBER.finditer(text)]
    inside = lambda i: any(a < i < b for a, b in protected)
    points = set()
    for a, b in protected:
        # 「第278回」「約3割」「全国1,000」のように前の字とつながる数字は分けない
        if a and text[a - 1] not in _OPEN and text[a - 1] not in "第約各計全毎同前後":
            points.add(a)
        if b < len(text) and _kind(text[b]) != "hira":
            points.add(b)
    for i in range(1, len(text)):
        prev, ch = text[i - 1], text[i]
        if inside(i) or ch in _NO_BEFORE or ch in "&;" or prev in "&":
            continue
        kp, kc = _kind(prev), _kind(ch)
        if prev in _CLOSE and kc == "hira":
            continue  # 「〜」へ・を・は の前では折らない
        if ch in _OPEN:
            # 「利用票（控）」のような短いかっこ書きは、前のことばとつなげる
            close = min((text.find(c, i) for c in _CLOSE if text.find(c, i) > 0), default=-1)
            if kp in ("kanji", "kata", "alnum") and 0 < close - i <= 4:
                continue
            points.add(i)
        elif prev in "、。・，" or prev in _CLOSE:
            points.add(i)
        elif kp == "hira" and kc in ("kanji", "kata", "alnum"):
            # 「お金」「ご利用」の「お」「ご」の後では折らない
            if prev in "おご" and (i < 2 or _kind(text[i - 2]) != "hira"):
                continue
            points.add(i)
        elif {kp, kc} == {"kata", "kanji"}:
            points.add(i)
    # 長い漢字の続きのあとの「の」では折り返せるようにする（例：日常生活支援総合事業の／ことです）
    for m in re.finditer(r"[\u4e00-\u9fff々]{6,}の", text):
        points.add(m.end())
    # 閉じかっこ・句読点の前には入れない（数字のかたまりの後ろでも）
    points = {i for i in points if i >= len(text) or text[i] not in _NO_BEFORE}
    # 文字参照（&amp; など）の途中には入れない
    for m in re.finditer(r"&[#a-zA-Z0-9]+;", text):
        points.difference_update(range(m.start() + 1, m.end()))
    out = []
    # リンクの直後などで文が短いかっこ書きから始まるときは、前の部品とつなげる
    if text[:1] in _OPEN and 0 < min((text.find(c) for c in _CLOSE if text.find(c) > 0), default=-1) <= 4:
        out.append("\u2060")
    for i, ch in enumerate(text):
        if i in points and i:
            out.append("<wbr>")
        elif i and text[i - 1] in _CLOSE and _kind(ch) == "hira":
            out.append("\u2060")  # 「〜」へ の間で折れないよう、見えない「つなぎ」を入れる
        elif i and ch in "。、" and _kind(text[i - 1]) in ("hira", "kata", "kanji"):
            out.append("\u2060")  # 「。」「、」だけが次の行に落ちないよう、前の文字とつなぐ
        out.append(ch)
    return "".join(out)


class BodyWrap(HTMLParser):
    """属性・head・スクリプトを変えずに表示文字だけを処理する。"""
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.parts = []
        self.body = False
        self.raw = 0

    def handle_starttag(self, tag, attrs):
        self.parts.append(self.get_starttag_text())
        if tag == 'body':
            self.body = True
        if tag in ('script', 'style'):
            self.raw += 1

    def handle_startendtag(self, tag, attrs):
        self.parts.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        self.parts.append(f'</{tag}>')
        if tag in ('script', 'style'):
            self.raw -= 1
        if tag == 'body':
            self.body = False

    def handle_data(self, data):
        self.parts.append(wrap_text(data) if self.body and not self.raw else data)

    def handle_entityref(self, name):
        self.parts.append(f'&{name};')

    def handle_charref(self, name):
        self.parts.append(f'&#{name};')

    def handle_decl(self, decl):
        self.parts.append(f'<!{decl}>')

    def handle_comment(self, data):
        self.parts.append(f'<!--{data}-->')


def wrap_html(text):
    parser = BodyWrap()
    parser.feed(text)
    parser.close()
    return ''.join(parser.parts)


def safe_url(u):
    return u if isinstance(u, str) and u.startswith("https://") else None


def load():
    with open(os.path.join(HERE, "data.json"), encoding="utf-8") as f:
        return json.load(f)


def load_glossary():
    with open(os.path.join(HERE, "glossary.json"), encoding="utf-8") as f:
        return json.load(f)


GLOSSARY = load_glossary()


def write(path, text):
    full = os.path.join(HERE, path)
    os.makedirs(os.path.dirname(full) or HERE, exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(wrap_html(text) if path.endswith(".html") and path != "stats.html" else text)


def jp_date(d, today):
    year = f"{d.year}年" if d.year != today.year else ""
    return f"{year}{d.month}月{d.day}日"


def display_date(value, today):
    return jp_date(date.fromisoformat(value), today) if value else ""


def ga_tag(site):
    ga = site.get("gaId", "")
    if not ga:
        return ""
    return ('<script async src="https://www.googletagmanager.com/gtag/js?id=' + ga + '"></script>\n'
            '<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}'
            "gtag('js',new Date());gtag('config','" + ga + "');</script>\n")


def head(site, title, desc, path, root, kind="website", extra="", image=None):
    url = site["baseUrl"] + path
    # 記事ごとの共有画像（data.json の ogImage）。指定が無いページは共通の画像のまま
    og_image = site["baseUrl"] + (image or "assets/ogp.png")
    tw_image = f'\n<meta name="twitter:image" content="{e(og_image)}">' if image else ""
    ga = ga_tag(site)
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="google-site-verification" content="KiatluC9iNdIlqXndGLC_lGEt7YrBWl9hEz9TYMyJ2A" />
<link rel="canonical" href="{e(url)}">
<meta property="og:site_name" content="{e(site['name'])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="{kind}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(og_image)}">
<meta property="og:locale" content="ja_JP">
<meta name="twitter:card" content="summary_large_image">{tw_image}
<meta name="theme-color" content="#ff6b4a">
<meta name="color-scheme" content="light">
<link rel="icon" href="{root}assets/chara/normal.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="{e(site['name'])}" href="{root}feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Zen+Maru+Gothic:wght@500;700;900&display=swap">
<link rel="stylesheet" href="{root}assets/style.css?v={ASSET_V}">
{extra}
{ga}</head>
<body>
<a class="skip" href="#main">本文へ移動</a>
"""


def masthead(site, data, root, current=""):
    up = datetime.fromisoformat(data["updatedAt"]).astimezone(JST)
    tabs = [("home", "index.html", "TOP")] + [(k, f"category/{k}.html", v[0]) for k, v in TOPICS.items()] + [("jiten", "jiten/index.html", "ことば辞典"), ("shorui", "shorui/index.html", "書類ナビ"), ("about", "about.html", "このサイトについて")]
    tab_html = "".join(
        f'<li><a href="{root}{href}"{CURRENT if current == key else ""}>{e(label)}</a></li>'
        for key, href, label in tabs
    )
    return f"""<header class="bar">
  <div class="col">
    <img class="chara" src="{root}assets/chara/normal.svg" alt="">
    <p class="logo"><a href="{root}index.html">なにわ介護ニュース<small>大阪の介護・障がい福祉ニュースまとめ</small></a></p>
    <span class="upd">{up.month}月{up.day}日 {up.hour}:{up.minute:02d}</span>
    <details class="menu"><summary aria-label="メニュー"><span></span></summary>
      <ul><li><a href="{root}index.html">トップ</a></li><li><a href="{root}about.html">このサイトについて</a></li><li><a href="{root}jiten/index.html">ことば辞典</a></li><li><a href="{root}shorui/index.html">書類ナビ</a></li><li><a href="{root}feed.xml">新着をRSSで受け取る</a></li><li><a href="{root}index.html#matome">保存版まとめ</a></li><li><a href="{root}index.html#yotei">これからの予定</a></li></ul>
    </details>
  </div>
</header>
<nav class="col" aria-label="分野"><div class="tabs"><ul>{tab_html}</ul></div></nav>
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
        out.append(f'<span class="tag wait">{e(status_label(it["status"]))}</span>')
    return '<div class="tags">' + "".join(out) + "</div>"


def entry_html(it, today, root):
    added = it.get("addedAt")
    new = added and (today - date.fromisoformat(added)).days < NEW_DAYS
    meta = [f'<span class="card-tag">{e(TOPICS[topic_key(it)][0])}</span>', f"<span>{e(it.get('when'))}</span>"]
    if new:
        meta.insert(0, '<span class="badge new">NEW</span>')
    if it.get("status"):
        meta.append(f'<span class="badge wait">{e(status_label(it["status"]))}</span>')
    if it.get("updatedNote"):
        meta.append(f"<span>{e(it['updatedNote'])}</span>")
    region = it.get("region") or "全国"
    tone = {"全国": "kuni", "大阪府": "fu", "大阪市": "shi"}.get(region, "kuni")
    thumb = f'<span class="thumb {tone}"><span>{e(it.get("thumb") or region)}</span></span>'
    return f'<li data-topic="{e(" ".join(it.get("topics", [])))}"><a href="{root}articles/{e(it["id"])}.html">{thumb}<span class="tx"><span class="m">{"".join(meta)}</span><span class="t">{e(it["title"])}</span></span></a></li>'

def side_html(data, root):
    cal = ""
    for c in data.get("calendar", []):
        text = f'<a class="go" href="{root}articles/{e(c["link"])}.html">{e(c["text"])}</a>' if c.get("link") else f"<span>{e(c['text'])}</span>"
        cal += f'<li><span class="d">{e(c["label"])}<span class="left" data-left="{e(c["date"])}"></span></span>{text}</li>'
    links = "".join(
        f'<li><a href="{e(l["url"])}" target="_blank" rel="noopener">{e(l["label"])}</a><small>{e(l["note"])}</small></li>'
        for l in data.get("officialLinks", [])
        if safe_url(l.get("url"))
    )
    guide_links = "".join(f'<li><a href="{root}{e(g.get("link") or "guides/" + g["id"] + ".html")}">{e(g["title"])}</a></li>' for g in data.get("guides", []))
    return f"""<aside class="sidebar"><section class="sub" id="yotei"><h2>これからの予定</h2><ul class="cal">{cal}</ul></section>
<section class="sub"><h2>職場のみんなに送る</h2>
  <div class="share">
    <a class="line" id="share-line" href="https://social-plugins.line.me/lineit/share" target="_blank" rel="noopener">LINEで送る</a>
    <a class="x" id="share-x" href="https://twitter.com/intent/tweet" target="_blank" rel="noopener">Xで共有する</a>
    <a id="share-fb" href="https://www.facebook.com/sharer/sharer.php" target="_blank" rel="noopener">Facebookで共有する</a>
    <button type="button" id="copy">リンクをコピーする</button>
    <div class="status" id="copy-status" aria-live="polite"></div>
  </div>
</section>
<section class="sub"><h2>公式ページへのリンク</h2><ul class="links">{links}</ul></section>
<section class="sub"><h2>ことば辞典</h2><p><a href="{root}jiten/index.html">ことばの意味を調べる ›</a></p></section>
<section class="sub"><h2>保存版まとめ</h2><ul class="links">{guide_links}</ul></section></aside>"""

def footer(data, root):
    return f"""<footer class="site"><div class="col">
  <div class="hello"><img src="{root}assets/takoyan.svg" alt=""><p><b>なにわ介護ニュース</b><br>大阪の介護・障がい福祉で働くみんなへ。</p></div>
  <h2>読むときのお願い</h2><p>「話し合い中」のものは、まだ決まったことではありません。お金や締め切りは、リンク先の公式の資料でたしかめてね。法律の判断や個別の相談のかわりにはなりません。</p>
  <p><a href="{root}about.html">このサイトについて</a>｜<a href="{root}feed.xml">RSS</a></p>
</div></footer>
<script src="{root}assets/app.js" defer></script>
</body>
</html>
"""

def controls():
    return ""

def sorted_items(data):
    return sorted(data["items"], key=lambda it: (it.get("addedAt", ""), it.get("date", "")), reverse=True)


GROUPS = [("全国", "厚生労働省のうごき", "kuni", "厚生労働省とその会議"), ("大阪府", "大阪府のうごき", "fu", "府のお知らせや補助金"), ("大阪市", "大阪市のうごき", "shi", "市のお知らせや指導")]


def cal_status(c):
    """予定表の「予定」「確定」。data.json の status を優先し、無いときは文から判断する。"""
    if c.get("status") in ("予定", "確定"):
        return c["status"]
    return "予定" if re.search(r"予定|まだ|目標|検討|見込み", c.get("text", "") + c.get("label", "")) else "確定"


def short_label(label, today):
    return label.replace(f"{today.year}年", "", 1) if label.startswith(f"{today.year}年") else label


def featured_visual(it, data, today):
    """注目ニュースの絵。記事に結びついた、いちばん近い予定の日付を大きく出す。"""
    cal = sorted((c for c in data.get("calendar", []) if c.get("link") == it["id"] and c.get("date", "") >= today.isoformat()), key=lambda c: c["date"])
    badge = it.get("thumb") or ""
    if cal and re.fullmatch(r"\d{4}-\d{2}-\d{2}", cal[0]["date"]) and re.search(r"\d+月\d+日", cal[0]["label"]):
        d = date.fromisoformat(cal[0]["date"])
        big = f"{d.month}.{d.day}"
        if cal_status(cal[0]) == "予定" and "予定" not in badge:
            badge += "予定"
        label = cal[0]["label"]
    else:
        big, badge, label = badge, "", TOPICS[topic_key(it)][0]
    tag = f'<span class="hp-vbadge">{e(badge)}</span>' if badge else ""
    return f'<div class="hp-visual" aria-hidden="true"><span class="hp-vlabel">{e(label)}</span><span class="hp-vbig">{e(big)}</span>{tag}</div>'


def paper_nav(root, home=False):
    nav = [("#latest" if home else f"{root}index.html#latest", "最新ニュース")] + [(f"{root}category/{k}.html", v[0]) for k, v in TOPICS.items()] + [("#yotei" if home else f"{root}index.html#yotei", "予定・締切"), (f"{root}jiten/index.html", "ことば辞典")]
    return "".join(f'<li><a href="{h}">{e(t)}</a></li>' for h, t in nav)


def paper_head(root, home=False):
    """トップと記事で共通の新しいヘッダー。"""
    return f"""<header class="hp-head hp-col">
  <div class="hp-brand"><p class="hp-logo"><a href="{root}index.html">なにわ介護ニュース</a></p><p class="hp-tagline">大阪の介護・障がい福祉。制度の変更と、現場でやること。</p></div>
  <nav class="hp-nav" aria-label="{"トップのメニュー" if home else "メニュー"}"><ul>{paper_nav(root, home)}</ul></nav>
</header>
"""


def paper_foot(root):
    return f"""<footer class="hp-foot"><div class="hp-col">
  <p>「話し合い中」「予定」のものは、まだ決まったことではありません。お金や締切は、リンク先の公式の資料でたしかめてください。法律の判断や個別の相談のかわりにはなりません。</p>
  <p><a href="{root}about.html">このサイトについて</a>｜<a href="{root}feed.xml">RSS</a></p>
</div></footer>
<script src="{root}assets/app.js" defer></script>
</body>
</html>
"""


def paper_extra(root):
    return (f'\n<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700&family=Noto+Serif+JP:wght@600;700&display=swap">'
            f'\n<link rel="stylesheet" href="{root}assets/home.css?v={HOME_V}">\n<link rel="stylesheet" href="{root}assets/paper.css?v={PAPER_V}">')


def cal_rows_html(data, root, today, limit=None):
    rows = []
    for c in data.get("calendar", []):
        if c.get("date", "") < today.isoformat():
            continue
        st = cal_status(c)
        text = f'<a href="{root}articles/{e(c["link"])}.html">{e(c["text"])}</a>' if c.get("link") else f"<span>{e(c['text'])}</span>"
        rows.append(f'<li><span class="hp-when"><b>{e(short_label(c["label"], today))}</b><span class="hp-st {"plan" if st == "予定" else "fix"}">{st}</span></span>{text}</li>')
    return "".join(rows[:limit])


def paper_side(data, root, today):
    guides = "".join(f'<li><a href="{root}{e(g.get("link") or "guides/" + g["id"] + ".html")}">{e(g["title"])}</a></li>' for g in data.get("guides", []))
    return f"""<aside class="sidebar pp-side">
<section class="pp-box"><h2 class="pp-h">職場のみんなに送る</h2>
  <div class="share">
    <a class="line" id="share-line" href="https://social-plugins.line.me/lineit/share" target="_blank" rel="noopener">LINEで送る</a>
    <a class="x" id="share-x" href="https://twitter.com/intent/tweet" target="_blank" rel="noopener">Xで共有する</a>
    <a id="share-fb" href="https://www.facebook.com/sharer/sharer.php" target="_blank" rel="noopener">Facebookで共有する</a>
    <button type="button" id="copy">リンクをコピーする</button>
    <div class="status" id="copy-status" aria-live="polite"></div>
  </div>
</section>
<section class="hp-yotei"><h2 class="hp-h2">今後の予定・締切</h2><ul class="hp-cal">{cal_rows_html(data, root, today, 5)}</ul><p class="pp-more"><a href="{root}index.html#yotei">予定をすべて見る ›</a></p></section>
<section class="pp-box"><h2 class="pp-h">保存版まとめ</h2><ul class="pp-links">{guides}</ul></section>
<section class="pp-box"><h2 class="pp-h">ことば辞典</h2><div class="hp-tako"><img src="{root}assets/takoyan.svg" alt="たこやん" width="56" height="56"><p>わからん言葉は、辞典で調べてな。</p></div><p class="hp-jlinks"><a href="{root}jiten/index.html">ことば辞典を開く ›</a></p></section>
</aside>"""


def build_index(site, data, today):
    items = sorted_items(data)
    byid = {it["id"]: it for it in items}
    featured = byid.get(data.get("featured")) or (items[0] if items else None)
    featured_html = ""
    if featured:
        lead = (featured.get("three") or [featured.get("answer") or featured.get("summary", "")])[0]
        featured_html = f'''<section class="hp-featured" aria-labelledby="hp-f-h">
  <h2 class="hp-label"><span>注目ニュース</span></h2>
  <div class="hp-fcard">
    <div class="hp-ftext"><p class="hp-cat">{e(TOPICS[topic_key(featured)][0])}</p><h3 id="hp-f-h"><a href="articles/{e(featured["id"])}.html">{e(featured["title"])}</a></h3><p class="hp-lead">{e(lead)}</p><a class="hp-read" href="articles/{e(featured["id"])}.html">記事を読む <span aria-hidden="true">›</span></a></div>
    {featured_visual(featured, data, today)}
  </div>
</section>'''
    rest = [it for it in items if it is not featured]
    rows = ""
    for it in rest[:12]:
        d = it.get("addedAt") or it.get("date")
        new = it.get("addedAt") and (today - date.fromisoformat(it["addedAt"])).days < NEW_DAYS
        badges = ('<span class="hp-new">NEW</span>' if new else "") + (f'<span class="hp-wait">{e(status_label(it["status"]))}</span>' if it.get("status") else "")
        rows += f'<li><a href="articles/{e(it["id"])}.html"><span class="hp-meta"><time datetime="{e(d)}">{e(display_date(d, today))}</time><span class="hp-cat">{e(TOPICS[topic_key(it)][0])}</span>{badges}</span><span class="hp-title">{e(it["title"])}</span></a></li>'
    cats = "".join(f'<li><a href="category/{k}.html">{e(v[0])} <span aria-hidden="true">›</span></a></li>' for k, v in TOPICS.items())
    cal_rows = ""
    for c in data.get("calendar", []):
        if c.get("date", "") < today.isoformat():
            continue
        st = cal_status(c)
        text = f'<a href="articles/{e(c["link"])}.html">{e(c["text"])}</a>' if c.get("link") else f"<span>{e(c['text'])}</span>"
        cal_rows += f'<li><span class="hp-when"><b>{e(short_label(c["label"], today))}</b><span class="hp-st {"plan" if st == "予定" else "fix"}">{st}</span></span>{text}</li>'
    guides = "".join(f'<li><a href="{e(g.get("link") or "guides/" + g["id"] + ".html")}"><b>{e(g["title"])}</b><span>{e(g.get("card", ""))}</span></a></li>' for g in data.get("guides", []))
    ld = {"@context": "https://schema.org", "@type": "WebSite", "name": site["name"], "url": site["baseUrl"], "description": site["description"], "inLanguage": "ja"}
    listld = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": site["baseUrl"] + f"articles/{it['id']}.html"} for i, it in enumerate(items)]}
    extra = "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False).replace("<", LT_ESC)}</script>' for x in (ld, listld))
    extra += '\n<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700&family=Noto+Serif+JP:wght@600;700&display=swap">'
    extra += f'\n<link rel="stylesheet" href="assets/home.css?v={HOME_V}">'
    title = f"{site['name']}｜大阪の介護・障がい福祉のニュースを毎朝まとめ"
    out = head(site, title, site["description"], "", "", extra=extra).replace("<body>", '<body class="home">', 1)
    out += paper_head("", home=True)
    out += f"""<main id="main" class="hp-col">
{featured_html}
<div class="hp-grid">
  <section class="hp-latest" id="latest" aria-labelledby="hp-l-h"><h2 id="hp-l-h" class="hp-h2">最新ニュース</h2><ul class="hp-list">{rows}</ul>
    <p class="hp-more">分野ごとの記事一覧</p><ul class="hp-cats">{cats}</ul></section>
  <aside class="hp-yotei" id="yotei" aria-labelledby="hp-y-h"><h2 id="hp-y-h" class="hp-h2">今後の予定・締切</h2>
    <p class="hp-note"><span class="hp-st fix">確定</span>日付が決まっているもの　<span class="hp-st plan">予定</span>変わるかもしれないもの</p>
    <ul class="hp-cal">{cal_rows}</ul></aside>
</div>
<div class="hp-bottom">
  <section class="hp-guides" id="matome" aria-labelledby="hp-g-h"><h2 id="hp-g-h" class="hp-h2">保存版まとめ</h2><ul>{guides}</ul></section>
  <section class="hp-jiten" aria-labelledby="hp-j-h"><h2 id="hp-j-h" class="hp-h2">ことば辞典</h2>
    <div class="hp-tako"><img src="assets/takoyan.svg" alt="たこやん" width="72" height="72"><p>むずかしい言葉が出てきたら、ことば辞典で調べてな。記事の中の下線の言葉を押しても、意味が出るで。</p></div>
    <p class="hp-jlinks"><a href="jiten/index.html">ことば辞典を開く <span aria-hidden="true">›</span></a><a href="shorui/index.html">書類ナビ <span aria-hidden="true">›</span></a></p></section>
</div>
</main>
<footer class="hp-foot"><div class="hp-col">
  <p>「話し合い中」「予定」のものは、まだ決まったことではありません。お金や締切は、リンク先の公式の資料でたしかめてください。法律の判断や個別の相談のかわりにはなりません。</p>
  <p><a href="about.html">このサイトについて</a>｜<a href="feed.xml">RSS</a></p>
</div></footer>
<script src="assets/app.js" defer></script>
</body>
</html>
"""
    write("index.html", out)

def build_category(site, data, today, key):
    name, desc = TOPICS[key]
    items = [it for it in sorted_items(data) if key in it.get("topics", [])]
    title = f"{name}のニュース｜{site['name']}"
    out = head(site, title, f"{desc}。大阪の介護・障がい福祉の事業所向けに毎朝更新。", f"category/{key}.html", "../")
    out += masthead(site, data, "../", key)
    rows = "".join(entry_html(it, today, "../") for it in items) or '<li class="empty"><img src="../assets/chara/think.svg" alt="">まだ記事はありません。</li>'
    out += f"""<main id="main" class="col">
<div class="board"><section class="group"><h1 class="ghead"><span class="dot"></span>{e(name)} <small>{len(items)}本</small></h1><ul class="rows">{rows}</ul></section></div>
{side_html(data, '../')}
</main>
"""
    out += footer(data, "../")
    write(f"category/{key}.html", out)

def glossary_renderer():
    terms = GLOSSARY["terms"]
    names = {name: term for term in terms for name in [term["term"]] + term["aliases"] if name}
    pattern = re.compile("|".join(re.escape(x) for x in sorted(names, key=len, reverse=True))) if names else None
    seen = set()
    def render(value):
        text = str(value or "")
        if not pattern:
            return e(text)
        parts, pos = [], 0
        for match in pattern.finditer(text):
            term = names[match.group()]
            if term["id"] in seen:
                continue
            seen.add(term["id"])
            parts.extend([e(text[pos:match.start()]),
                f'<a class="glossary-link" href="../jiten/index.html#{e(term["id"])}" data-short="{e(term["short"])}" data-term="{e(term["term"])}" data-page="../jiten/{e(term["id"])}.html">{e(match.group())}</a>'])
            pos = match.end()
        parts.append(e(text[pos:]))
        return "".join(parts)
    return render


def body_html(it, render=e):
    """記事の本文（要点と、見出しごとの説明）を作る。読みやすさのため、段落は短く、箇条書きと表を使う。"""
    out = ""
    if it.get("three"):
        out += '<section class="three" aria-label="この記事の要点"><b>この記事の要点</b><ol>' + "".join(f"<li>{render(x)}</li>" for x in it["three"]) + "</ol></section>"
    return out


def points_html(it, render=e):
    # 本文の最初に「この記事の3つのポイント」の節があれば、本文のあとに同じ要点を重ねて出さない
    if any("この記事の3つのポイント" in sec.get("h", "") for sec in it.get("body", [])):
        return ""
    points = it.get("three", [])
    return '<ul class="pt">' + "".join(f"<li>{render(x)}</li>" for x in points) + '</ul>' if points else ""


def answer_html(it, render=e):
    if not it.get("answer"):
        return ""
    return f'''<section class="answer"><img src="../assets/chara/idea.svg" alt=""><div><h2>結論</h2><p>{render(it["answer"])}</p></div></section>'''


def toc_html(it):
    sections = it.get("body", [])
    if not sections:
        return ""
    entries = []
    for i, sec in enumerate(sections, 1):
        subs = "".join(f'<li><a href="#section-{i}-{j}"><span class="toc-n">・</span><span class="toc-t">{e(sub["h3"])}</span></a></li>'
                       for j, sub in enumerate(sec.get("subs", []), 1))
        nested = f"<ul>{subs}</ul>" if subs else ""
        entries.append(f'<li><a href="#section-{i}"><span class="toc-n">{i}.</span><span class="toc-t">{e(sec["h"])}</span></a>{nested}</li>')
    if it.get("tocFold") and any(sec.get("subs") for sec in sections):
        # 長い記事：スマホでは大見出しだけを見せ、小見出しは「詳しい目次を表示」で開く（PCはいつも全部見せる）
        return ('<div class="article-toc toc-foldable" role="navigation" aria-label="目次"><p>目次</p>'
                '<input type="checkbox" id="toc-fold" class="toc-fold-input">'
                '<label for="toc-fold" class="toc-fold-btn"><span class="toc-fold-open">詳しい目次を表示</span><span class="toc-fold-close">詳しい目次を閉じる</span></label>'
                '<ol>' + "".join(entries) + '</ol></div>')
    return '<div class="article-toc" role="navigation" aria-label="目次"><p>目次</p><ol>' + "".join(entries) + '</ol></div>'


SIM_HTML = '''<div class="sim" role="group" aria-label="介護職員の賃上げシミュレーター"><h3>介護職員の賃上げシミュレーター</h3>
<label for="sim-base">現在の月給（額面）<output data-o="base"></output></label><input id="sim-base" name="base" type="range" min="150000" max="450000" step="5000" value="250000">
<label for="sim-up">毎月の賃上げ額<output data-o="up"></output></label><input id="sim-up" name="up" type="range" min="0" max="50000" step="1000" value="10000">
<div class="res"><div>賃上げ後の月給</div><div class="big" data-o="after"></div>
<div class="grid"><div>年間収入の増加<b data-o="year"></b></div><div>5年間の収入差<b data-o="five"></b></div></div>
<div style="margin-top:.7rem">賃上げ前の年間給与 <span data-o="yb"></span></div><div class="bar before"><span></span></div>
<div>賃上げ後の年間給与 <span data-o="ya"></span></div><div class="bar after"><span></span></div>
<small>賞与・税金・社会保険料を含まない簡易計算です。2027年度の賃上げ額を予測するものではありません。</small></div></div>'''


SHOGU_SIM_HTML = '''<div class="sim sim-shogu" role="group" aria-label="処遇改善加算シミュレーター"><h3>処遇改善加算シミュレーター</h3>
<p class="sim-lead">2026年6月以降の加算率で、事業所の加算額と職員1人あたりの配分を試算します。</p>
<label for="ss-svc">サービスの種類</label><select id="ss-svc" name="svc"></select>
<label for="ss-kubun">取得している加算区分</label><select id="ss-kubun" name="kubun"></select>
<label for="ss-rev">月の介護報酬（処遇改善加算を除く）<output data-o="rev"></output></label><input id="ss-rev" name="rev" type="range" min="500000" max="10000000" step="100000" value="2000000">
<label for="ss-full">常勤職員数<output data-o="full"></output></label><input id="ss-full" name="full" type="range" min="0" max="50" step="1" value="5">
<label for="ss-part">非常勤職員数<output data-o="part"></output></label><input id="ss-part" name="part" type="range" min="0" max="50" step="1" value="5">
<label for="ss-ratio">非常勤の勤務時間（常勤を100%として）<output data-o="ratio"></output></label><input id="ss-ratio" name="ratio" type="range" min="10" max="100" step="5" value="40">
<label for="ss-hou">法定福利費などの増加分（加算額に占める仮の割合）<output data-o="hou"></output></label><input id="ss-hou" name="hou" type="range" min="0" max="20" step="1" value="12">
<div class="res"><div>事業所の月の処遇改善加算額（概算）</div><div class="big" data-o="kasan"></div>
<div class="grid"><div>年間（12か月）<b data-o="kyear"></b></div><div>職員への配分の原資（月）<b data-o="gen"></b></div></div>
<div style="margin-top:.8rem;font-weight:700">職員1人あたり（勤務時間に比例して配分した場合）</div>
<div class="grid"><div>常勤・月額<b data-o="pf"></b><small data-o="pfy"></small></div><div>非常勤・月額<b data-o="pp"></b><small data-o="ppy"></small></div></div>
<small>勤務時間に比例して配分する架空のモデルです。今までの賃金改善分を含み、新たな昇給額を示すものではありません。法定福利費などの割合は仮の値です。算定要件に合うことや、実績報告を保証する計算ではありません。</small></div></div>'''

EASY_SIM_HTML = '''<div class="sim sim-easy" role="group" aria-label="処遇改善かんたん計算機"><h3>処遇改善かんたん計算機</h3>
<p class="sim-lead">訪問介護・2026年6月以降の加算率で計算します。</p>
<label for="se-rev">毎月の対象介護報酬<output data-o="rev"></output></label><input id="se-rev" name="rev" type="range" min="300000" max="5000000" step="100000" value="1000000">
<label for="se-kubun">処遇改善加算の種類</label><select id="se-kubun" name="kubun"><option value="28.7">Ⅰロ（28.7%）</option><option value="27.0">Ⅰイ（27.0%）</option><option value="26.6">Ⅱロ（26.6%）</option><option value="24.9">Ⅱイ（24.9%）</option><option value="20.7">Ⅲ（20.7%）</option><option value="17.0">Ⅳ（17.0%）</option></select>
<label for="se-n">職員の人数<output data-o="n"></output></label><input id="se-n" name="n" type="range" min="1" max="30" step="1" value="5">
<label for="se-hou">法定福利費などの増加分（仮の割合）<output data-o="hou"></output></label><input id="se-hou" name="hou" type="range" min="0" max="20" step="1" value="10">
<div class="res"><div>事業所が受け取る毎月の処遇改善加算</div><div class="big" data-o="kasan"></div>
<div class="grid"><div>職員への給与配分の原資<b data-o="gen"></b></div><div>法定福利費などの増加分<b data-o="hk"></b></div></div>
<div style="margin-top:.8rem;font-weight:700">全員に同じ額を配分した場合の1人あたり月額</div><div class="big" data-o="per"></div><div data-o="pery"></div>
<small>制度を理解するための簡単な計算です。実際の支給額や、追加で上がる昇給額ではありません。法定福利費などの割合も仮の値です。</small></div></div>'''

QUIZ = [
    ("処遇改善加算は何のためのお金？", ["会社の利益を増やすため", "職員の賃金を改善するため", "介護用品を購入するため"], 1),
    ("処遇改善加算は誰が受け取る？", ["職員が国から直接受け取る", "利用者が受け取る", "事業所が受け取り、職員の賃金に反映する"], 2),
    ("職員全員に同じ金額を支給する必要がある？", ["同じ金額でなくてもよい", "必ず均等に配分する", "正社員にだけ配分する"], 0),
    ("給与明細に処遇改善手当がない場合は？", ["必ず不正受給になる", "基本給などに含まれている可能性がある", "必ず退職時に支払われる"], 1),
    ("パートや登録ヘルパーも対象になる？", ["対象外", "介護福祉士だけ対象", "対象となり得る"], 2),
    ("処遇改善加算で事業所の家賃を支払ってもよい？", ["認められている", "認められていない"], 1),
]


def quiz_html():
    qs = "".join(
        f'<fieldset class="qz" data-a="{a}"><legend>Q{i}. {e(q)}</legend>'
        + "".join(f'<button type="button" data-i="{j}">{e(c)}</button>' for j, c in enumerate(cs))
        + '<p class="qz-r" aria-live="polite"></p></fieldset>'
        for i, (q, cs, a) in enumerate(QUIZ, 1)
    )
    return f'<div class="quiz" role="group" aria-label="処遇改善加算 基礎知識テスト"><h3>処遇改善加算 基礎知識テスト <span data-o="score">0/{len(QUIZ)}問</span></h3>{qs}<button type="button" class="qz-reset">最初からやり直す</button></div>'

def section_content(sec, render):
    out = "".join(f"<p>{render(x)}</p>" for x in sec.get("p", []))
    if sec.get("widget") == "salary-sim":
        out += SIM_HTML
    if sec.get("widget") == "shogu-sim":
        out += SHOGU_SIM_HTML
    if sec.get("widget") == "shogu-easy":
        out += EASY_SIM_HTML
    if sec.get("widget") == "shogu-quiz":
        out += quiz_html()
    if sec.get("img"):
        img = sec["img"]
        out += f'<img class="sec-illust" src="../{e(img["src"])}" alt="{e(img["alt"])}">'
    if sec.get("list"):
        out += '<ul class="pt">' + "".join(f"<li>{render(x)}</li>" for x in sec["list"]) + "</ul>"
    t = sec.get("table")
    if t:
        head = "".join(f'<th scope="col">{e(x)}</th>' for x in t["head"])
        rows = "".join("<tr>" + "".join(f'<td data-label="{e(h)}">{render(c)}</td>' for h, c in zip(t["head"], r)) + "</tr>" for r in t["rows"])
        cap = f"<caption>{e(t['caption'])}</caption>" if t.get("caption") else ""
        wide = " wide" if len(t["head"]) >= 3 else ""
        out += f'<div class="tbl{wide}"><table>{cap}<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
    out += "".join(f"<p>{render(x)}</p>" for x in sec.get("after", []))
    if sec.get("note"):
        out += f'<p class="note"><img src="../assets/chara/warn.svg" alt=""><span>{render(sec["note"])}</span></p>'
    return out


def sections_html(it, render=e):
    out = ""
    for i, sec in enumerate(it.get("body", []), 1):
        out += f'<section class="sec"><h2 id="section-{i}">{i}. {e(sec["h"])}</h2>'
        out += section_content(sec, render)
        for j, sub in enumerate(sec.get("subs", []), 1):
            out += f'<h3 id="section-{i}-{j}">{e(sub["h3"])}</h3>' + section_content(sub, render)
        out += "</section>"
    return out


def likes_html(item_id):
    return f'''<div class="likes-widget" data-counter-id="{e(item_id)}"><button class="likes-button" type="button"><img src="../assets/chara/smile.svg" alt="" width="48" height="48"><span class="likes-label">この記事、役に立った！</span> <span class="likes-count" aria-live="polite"></span></button><span class="likes-effects" aria-hidden="true"></span></div>'''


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
        f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False).replace("<", LT_ESC)}</script>' for x in (ld, crumbs)
    )
    extra += '\n<script src="../assets/likes.js" defer></script>\n<script src="../assets/glossary-pop.js" defer></script>'
    if any(sec.get("widget") for sec in it.get("body", [])):
        extra += '\n<script src="../assets/sim.js" defer></script>'
    desc = it["summary"][:110]
    out = head(site, f"{it['title']}｜{site['name']}", desc, path, "../", "article", extra + paper_extra("../"), image=it.get("ogImage")).replace("<body>", '<body class="home paper">', 1)
    out += paper_head("../")
    upd = f"｜更新 {e(display_date(it['modifiedAt'], today))}" if it.get("modifiedAt") and it.get("modifiedAt") != it.get("addedAt") else ""
    upd += f"｜{e(it['updatedNote'])}" if it.get("updatedNote") else ""
    render = glossary_renderer()
    out += f"""<main id="main" class="col pp-main">
<article class="article topic-{e(topic_key(it))}">
  <div class="crumbs"><a href="../index.html">トップ</a> ＞ ニュース</div>
  {tags_html(it, today)}
  <div class="dates">{e(it.get('when'))}（{e(it.get('whenNote'))}）｜掲載 {e(display_date(it.get('addedAt'), today))}{upd}</div>
  <h1>{e(it['title'])}</h1>
  {''.join(f'<p class="summary">{render(p)}</p>' for p in it['summary'].split(chr(10) + chr(10)))}
  {f'<p class="summary">{render(it["answer"])}</p>' if it.get('answer') and it['answer'] not in it['summary'] else ''}
  {toc_html(it)}
  {sections_html(it, render)}
  {points_html(it, render)}
  <div class="todo"><img src="../assets/chara/point.svg" alt=""><div><b>たこやんの「やっとこ」メモ</b>{render(it.get('todo'))}</div></div>
  <p class="dates">とくに関係ある人：{e(roles or 'みんな')}</p>
  {likes_html(it["id"])}
  <section class="sources"><h2>もとの情報</h2><ul>{srcs}</ul><p class="dates">「公式」は厚生労働省・大阪府・大阪市などの資料、「報道」は新聞などの記事、「解説」は会社や専門家の解説です。お金や締め切りは、公式の資料でたしかめてね。</p></section>
  <p class="yougo-link"><a href="../jiten/">わからないことばは「ことば辞典」へ ›</a></p>
  <section class="related"><h2>あわせて読みたい</h2><ul>{rel_html or '<li>まだありません</li>'}</ul></section>
</article>
{paper_side(data, '../', today)}
</main>
"""
    out += paper_foot("../")
    write(path, out)


TOPIC_ILLUST = {"money": "topic-money.svg", "system": "topic-system.svg", "osaka": "topic-osaka.svg", "shogai": "topic-shogai.svg"}


def topic_key(it):
    return next((k for k in ("shogai", "osaka", "money", "system") if k in it.get("topics", [])), "system")


def topic_illust(it, root):
    """記事のいちばん関係する分野の絵。障がい→大阪→お金→制度の順に選ぶ。"""
    topics = it.get("topics", [])
    for k in ("shogai", "osaka", "money", "system"):
        if k in topics:
            return f'<img class="eyecatch" src="{root}assets/illust/{TOPIC_ILLUST[k]}" alt="" width="480" height="270">'
    return ""


def guides_html(data, root):
    cards = "".join(
        f'<li><a href="{root}{e(g.get("link") or "guides/" + g["id"] + ".html")}"><img src="{root}assets/illust/{e(g["illust"])}" alt="" width="480" height="270" loading="lazy"><span class="gt">{e(g["title"])}</span><span class="gc">{e(g["card"])}</span></a></li>'
        for g in data.get("guides", [])
    )
    return f'<section class="guides" id="matome"><h2 class="ghead"><img class="heading-chara" src="{root}assets/chara/idea.svg" alt="">保存版まとめ</h2><ul>{cards}</ul></section>' if cards else ""


def jiten_banner(g):
    return '<p class="jiten-banner"><a href="../jiten/index.html">ことば辞典で探す ›</a></p>' if g["id"] == "g-yougo" else ""


def build_guide(site, data, g):
    if g.get("link"):
        to = f"../{g['link']}"
        write(f"guides/{g['id']}.html", f'<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={to}"><link rel="canonical" href="{site["baseUrl"]}{g["link"]}"><title>{e(g["title"])}</title></head><body><p><a href="{to}">{e(g["title"])}へ移りました</a></p></body></html>\n')
        return
    today = max(datetime.fromisoformat(data["updatedAt"]).astimezone(JST).date(), datetime.now(JST).date())
    path = f"guides/{g['id']}.html"
    srcs = "".join(
        f'<li><a href="{e(s["url"])}" target="_blank" rel="noopener"><span class="k">{e(s.get("kind", "出典"))}</span>{e(s.get("label"))}</a></li>'
        for s in g.get("sources", [])
        if safe_url(s.get("url"))
    )
    others = "".join(f'<li><a href="{e(x["id"])}.html">{e(x["title"])}</a></li>' for x in data.get("guides", []) if x["id"] != g["id"])
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": g["title"], "description": g["summary"], "inLanguage": "ja",
          "dateModified": g.get("asOf"), "image": site["baseUrl"] + "assets/illust/" + g["illust"], "mainEntityOfPage": site["baseUrl"] + path}
    extra = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", LT_ESC)}</script>'
    extra += '\n<script src="../assets/likes.js" defer></script>\n<script src="../assets/glossary-pop.js" defer></script>'
    out = head(site, f"{g['title']}｜{site['name']}", g["summary"][:110], path, "../", "article", extra + paper_extra("../")).replace("<body>", '<body class="home paper">', 1)
    out += paper_head("../")
    render = glossary_renderer()
    out += f"""<main id="main" class="col pp-main">
<article class="article">
  <div class="crumbs"><a href="../index.html">トップ</a> ＞ <a href="../index.html#matome">保存版まとめ</a></div>
  <img class="eyecatch" src="../assets/illust/{e(g['illust'])}" alt="" width="480" height="270">
  <h1>{e(g['title'])}</h1>
  {jiten_banner(g)}
  <div class="dates">{jp_date(date.fromisoformat(g['asOf']), today)}時点の情報</div>
  {''.join(f'<p class="summary">{render(p)}</p>' for p in g['summary'].split(chr(10) + chr(10)))}
  {toc_html(g)}
  {sections_html(g, render)}
  <div class="todo"><img src="../assets/chara/point.svg" alt=""><div><b>たこやんの「やっとこ」メモ</b>{render(g.get('todo'))}</div></div>
  {likes_html(g["id"])}
  <section class="sources"><h2>もとの情報</h2><ul>{srcs}</ul></section>
  <p class="yougo-link"><a href="../jiten/">わからないことばは「ことば辞典」へ ›</a></p>
  <section class="related"><h2>ほかの保存版まとめ</h2><ul>{others}</ul></section>
</article>
{paper_side(data, '../', today)}
</main>
"""
    out += paper_foot("../")
    write(path, out)


def searchable_body(item):
    parts = [item.get("answer", ""), item.get("summary", ""), item.get("todo", "")]
    parts.extend(item.get("three", []))
    for sec in item.get("body", []):
        parts.extend(sec.get("p", []) + sec.get("list", []) + sec.get("after", []))
        for sub in sec.get("subs", []):
            parts.extend([sub.get("h3", "")] + sub.get("p", []) + sub.get("list", []) + sub.get("after", []))
            parts.extend(cell for row in (sub.get("table") or {}).get("rows", []) for cell in row)
        parts.append(sec.get("note", ""))
        parts.extend(cell for row in (sec.get("table") or {}).get("rows", []) for cell in row)
    return "\n".join(parts)


def build_jiten(site, data):
    terms = GLOSSARY["terms"]
    byid = {t["id"]: t for t in terms}
    categories = ["お金・報酬", "人・職種", "認定・区分", "書類・計画", "サービス", "手続き・しくみ", "障がい福祉", "介護ソフト・請求", "現場ことば"]
    buttons = ''.join(f'<button type="button" data-category="{e(c)}">{e(c)}</button>' for c in categories)
    kana = ''.join(f'<button type="button" data-kana="{c}">{c}</button>' for c in 'あかさたなはまやらわ')
    entries = []
    for t in sorted(terms, key=lambda x: x['yomi']):
        related = ''.join(f'<li><a href="#{e(i)}">{e(byid[i]["term"])}</a></li>' for i in t['related'])
        sources = ''.join(f'<li><a href="{e(x["url"])}" target="_blank" rel="noopener">{e(x["label"])}</a></li>' for x in t['sources'] if safe_url(x.get('url')))
        matches = []
        for folder, items in [('articles', data['items']), ('guides', data.get('guides', []))]:
            for item in items:
                if any(name in searchable_body(item) for name in [t['term']] + t['aliases']):
                    matches.append(f'<li><a href="../{folder}/{e(item["id"])}.html">{e(item["title"])}</a></li>')
        detail = ''.join(f'<p>{e(x)}</p>' for x in t.get('detail', []))
        example = f'<h3>具体例</h3><p>{e(t["example"])}</p>' if t.get('example') else ''
        detail = f'<h3>もう少し詳しく</h3>{detail}' if detail else ''
        points = ''.join(f'<li>{e(point)}</li>' for point in t.get('points', []))
        points = f'<h3>知っておきたいポイント</h3><ul>{points}</ul>' if points else ''
        aliases = f'<p><b>別の言い方：</b>{e("、".join(t["aliases"]))}</p>' if t['aliases'] else ''
        rel_html = f'<h3>関連する言葉</h3><ul>{related}</ul>' if related else ''
        articles = '<h3>この言葉が出てくる記事・まとめ</h3><ul>' + ''.join(matches) + '</ul>' if matches else ''
        search = ' '.join([t['term'], t['yomi']] + t['aliases'])
        entries.append(f'''<details class="jiten-entry" id="{e(t['id'])}" data-search="{e(search)}" data-yomi="{e(t['yomi'])}" data-alias-yomi="{e(' '.join(t.get('aliasYomi', [])))}" data-category="{e(t['category'])}"><summary class="{'short' if len(t['term'] + t['yomi'] + t['category']) <= 14 else ''}"><span>{e(t['term'])}</span><small>{e(t['yomi'])}　{e(t['category'])}</small></summary><div class="jiten-definition"><h3>ひとことで言うと</h3><p>{e(t['short'])}</p>{detail}{example}{points}{aliases}{rel_html}{articles}{f"<h3>出典</h3><ul>{sources}</ul>" if sources else ""}<p><a href="{e(t['id'])}.html">くわしく見る ›</a></p></div></details>''')
    comparisons = '<section><h2>似ている言葉の比較</h2>'
    for comp in GLOSSARY.get('compare', []):
        if not comp.get('rows'):
            continue
        heads = ''.join(f'<th scope="col">{e(x)}</th>' for x in comp['head'])
        rows = ''.join('<tr>' + ''.join(f'<td>{e(x)}</td>' for x in row) + '</tr>' for row in comp['rows'])
        comparisons += f'<h3>{e(comp["title"])}</h3><div class="jiten-table"><table><thead><tr>{heads}</tr></thead><tbody>{rows}</tbody></table></div>'
    comparisons += '</section>'
    out = head(site, 'ことば辞典｜' + site['name'], '介護・障がい福祉のことばを調べる辞典です。', 'jiten/index.html', '../', extra='<script src="../assets/jiten.js" defer></script>')
    out += masthead(site, data, '../', 'jiten')
    out += f'''<main id="main" class="col"><div class="layout"><div class="main-column"><article class="page jiten jiten-index"><h1>ことば辞典</h1><div class="jiten-controls"><label for="jiten-search">ことばを検索</label><input id="jiten-search" type="search" placeholder="ことば・読み・別の言い方" autocomplete="off"><h2>分野から探す</h2><div class="jiten-buttons" id="jiten-categories"><button type="button" data-category="" aria-pressed="true">すべて</button>{buttons}</div><h2>50音から探す</h2><div class="jiten-buttons" id="jiten-kana"><button type="button" data-kana="" aria-pressed="true">すべて</button>{kana}</div></div><h2>ことば一覧</h2><p id="jiten-empty" hidden>見つかりませんでした。別の言い方でも探してみてください</p><div id="jiten-list">{''.join(entries)}</div>{comparisons}</article></div>{side_html(data, '../')}</div></main>'''
    out += footer(data, '../')
    write('jiten/index.html', out)
    for t in terms:
        build_jiten_term(site, data, t, byid)


def build_jiten_term(site, data, t, byid):
    path = f"jiten/{t['id']}.html"
    url = site['baseUrl'] + path
    title = f"{t['term']}とは？意味と仕組みをやさしく解説｜なにわ介護ニュース"
    ld = {"@context": "https://schema.org", "@type": "DefinedTerm", "name": t['term'], "description": t['short'], "url": url, "inDefinedTermSet": site['baseUrl'] + 'jiten/index.html'}
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": n, "name": name, "item": link} for n, name, link in [(1, 'トップ', site['baseUrl']), (2, 'ことば辞典', site['baseUrl'] + 'jiten/index.html'), (3, t['term'], url)]]}
    extra = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False).replace("<", LT_ESC)}</script>' for x in (ld, crumbs))
    if len(''.join(t.get('detail', [])).strip()) < 40:
        extra += '<meta name="robots" content="noindex">'
    out = head(site, title, t['short'], path, '../', extra=extra) + masthead(site, data, '../', 'jiten')
    detail = ''.join(f'<p>{e(x)}</p>' for x in t.get('detail', []))
    points = ''.join(f'<li>{e(x)}</li>' for x in t.get('points', []))
    related = ''.join(f'<li><a href="{e(i)}.html">{e(byid[i]["term"])}</a></li>' for i in t.get('related', []) if i in byid)
    matches = []
    for item in data['items']:
        if any(name and name in searchable_body(item) for name in [t['term']] + t.get('aliases', [])):
            matches.append(f'<li><a href="../articles/{e(item["id"])}.html">{e(item["title"])}</a></li>')
    sources = ''.join(f'<li><a href="{e(x["url"])}" target="_blank" rel="noopener">{e(x["label"])}</a></li>' for x in t.get('sources', []) if safe_url(x.get('url')))
    img = t.get('img')
    figure = ''
    if isinstance(img, dict) and img.get('src'):
        figure = f'<h2>図</h2><img class="jiten-figure" src="../{e(img["src"])}" alt="{e(img.get("alt", t["term"]))}">'
    elif isinstance(img, str) and img:
        figure = f'<h2>図</h2><img class="jiten-figure" src="../{e(img)}" alt="{e(t["term"])}">'
    out += f'''<main id="main" class="col"><div class="layout"><div class="main-column"><article class="page jiten jiten-term"><div class="crumbs"><a href="../index.html">トップ</a> ＞ <a href="index.html">ことば辞典</a> ＞ {e(t['term'])}</div><h1>{e(t['term'])}とは？</h1><p>{e(t['yomi'])}　{e(t['category'])}</p><h2>ひとことで言うと</h2><p>{e(t['short'])}</p>{f'<h2>もう少し詳しく</h2>{detail}' if detail else ''}{f"<h2>具体例</h2><p>{e(t['example'])}</p>" if t.get('example') else ''}{f'<h2>知っておきたいポイント</h2><ul>{points}</ul>' if points else ''}{figure}<h2>関連する言葉</h2>{f'<ul>{related}</ul>' if related else '<p>ありません。</p>'}<h2>この言葉が出てくる記事</h2>{f"<ul>{''.join(matches)}</ul>" if matches else '<p>ありません。</p>'}<h2>出典</h2>{f'<ul>{sources}</ul>' if sources else '<p>記載されていません。</p>'}<p><a href="index.html">ことば辞典の一覧へ</a></p></article></div>{side_html(data, '../')}</div></main>'''
    out += footer(data, '../')
    write(path, out)


def load_shorui():
    with open(os.path.join(HERE, "shorui.json"), encoding="utf-8") as f:
        return json.load(f)


def build_shorui(site, data):
    items = load_shorui()
    scenes = list(dict.fromkeys(item["scene"] for item in items))
    buttons = ''.join(f'<button type="button" data-scene="{e(scene)}" aria-pressed="false">{e(scene)}</button>' for scene in scenes)
    rows = []
    for item in items:
        search = ' '.join(item[k] for k in ('name', 'scene', 'service'))
        note = f'<br><small>{e(item["note"])}</small>' if item.get('note') else ''
        page = item['page']
        rows.append(f'<tr data-scene="{e(item["scene"])}" data-search="{e(search)}"><th scope="row">{e(item["name"])}<br><small>{e(item["service"])}</small></th><td>{e(item["scene"])}</td><td>{e(item["who"])}{note}</td><td>{e(item["deadline"]) or "—"}</td><td><a href="{e(page["url"])}" target="_blank" rel="noopener">{e(page["title"])}（新しいタブ）</a></td></tr>')
    out = head(site, '書類ナビ｜' + site['name'], '介護事業所の届出と様式を探せます。', 'shorui/index.html', '../', extra='<script src="../assets/shorui.js" defer></script>')
    out += masthead(site, data, '../', 'shorui')
    out += f'''<main id="main" class="col"><div class="layout"><div class="main-column"><article class="page jiten"><h1>書類ナビ</h1><p>様式は変わることがあります。出す前に必ず公式ページで最新の様式と期限を確かめてください。</p><p>資料の取得日：2026年12月5日</p><div class="jiten-controls"><label for="shorui-search">書類を検索</label><input id="shorui-search" type="search" placeholder="書類名・場面・サービス" autocomplete="off"><h2>場面から探す</h2><div class="jiten-buttons" id="shorui-scenes"><button type="button" data-scene="" aria-pressed="true">すべて</button>{buttons}</div></div><h2>書類一覧</h2><p id="shorui-empty" hidden>見つかりませんでした。別の言葉でも探してみてください。</p><div class="jiten-table shorui-table"><table><thead><tr><th scope="col">書類名・サービス</th><th scope="col">こんな時</th><th scope="col">出す先</th><th scope="col">期限</th><th scope="col">様式のページ</th></tr></thead><tbody id="shorui-list">{''.join(rows)}</tbody></table></div></article></div>{side_html(data, '../')}</div></main>'''
    out += footer(data, '../')
    write('shorui/index.html', out)


def analytics_note(site):
    out = '<h2>アクセス解析について</h2>'
    if site.get("gaId"):
        out += ('<p>よく読まれている記事を知り、記事をよりよくするために、Googleアナリティクスを使っています。'
                'Cookieを使って、見られたページ・おおまかな地域・使っている機器などを集めます。お名前など、あなたが誰かが分かる情報は集めていません。'
                'Googleによるデータの扱いは<a href="https://policies.google.com/technologies/partner-sites?hl=ja">Googleのページ</a>をご覧ください。</p>')
    out += '<p>記事ごとの閲覧数と「いいね」の数は、無料のカウンターサービスで数えています。個人が分かる情報は送っていません。</p>'
    return out


def build_about(site, data):
    out = head(site, f"このサイトについて｜{site['name']}", "なにわ介護ニュースってどんなサイト？情報の集め方と、書き方のルール。", "about.html", "")
    out += masthead(site, data, "", "about")
    out += """<main id="main" class="col"><div class="page">
<img class="page-chara" src="assets/chara/bow.svg" alt=""><h1>なにわ介護ニュースって？</h1>
<p>大阪で介護や障がい福祉の仕事をしているみんなのための、毎朝のニュースまとめです。むずかしいお知らせを、短く、わかりやすく。朝の3分で読めることを目指しています。案内役は、たこ焼きの「たこやん」です。</p>
<h2>なかまたち</h2>
<div style="display:flex;flex-wrap:wrap;gap:1.5rem">
<div><img src="assets/chara/normal.svg" alt="たこやん" width="100" height="100"><p><b>たこやん</b><br>やさしく親しみやすい。</p></div>
<div><img src="assets/chara/okonomin-normal.svg" alt="おこのみん" width="100" height="100"><p><b>おこのみん</b><br>しっかり者。</p></div>
</div>
<h2>情報を集めているところ</h2>
<p>厚生労働省（報酬のことを話し合う会議や、介護保険のお知らせ）、大阪府と大阪市の事業所向けのお知らせ、介護情報基盤や介護サービス情報の公表のページ、それから新聞や専門サイトの記事です。数字や日付は、厚生労働省・大阪府・大阪市などの資料で確かめてからのせています。新しいお知らせがない日も「たこやんのひとこと」でお知らせしています。</p>
<h2>続報とまちがい</h2>
<p>続きのニュースが出たら、元の記事を書き直して「続報を反映」とのせます。まちがいに気づいたら、すぐ直して、直したことを記事に書きます。</p>
""" + analytics_note(site) + """</div></main>
"""
    out += footer(data, "")
    write("about.html", out)

def build_404(site, data):
    out = head(site, f"ページが見つかりません｜{site['name']}", "お探しのページは見つかりませんでした。", "404.html", "/naniwa-kaigo-news/")
    out += masthead(site, data, "/naniwa-kaigo-news/")
    out += '<main id="main" class="col"><div class="page"><img class="page-chara" src="/naniwa-kaigo-news/assets/chara/sad.svg" alt=""><h1>ページが見つかりません</h1><p>記事の場所が変わったか、削除された可能性があります。<a href="/naniwa-kaigo-news/index.html">トップページ</a>から探してください。</p></div></main>'
    out += footer(data, "/naniwa-kaigo-news/")
    write("404.html", out)


def build_stats(data):
    items = [{"id": item["id"], "title": item["title"], "type": kind}
             for kind, group in (("記事", data["items"]), ("まとめ", data.get("guides", []))) for item in group]
    payload = json.dumps(items, ensure_ascii=False).replace("<", LT_ESC)
    out = """<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>集計</title>
<link rel="stylesheet" href="assets/stats.css"><script src="assets/stats.js" defer></script></head>
<body><main><h1>記事の集計</h1><p>数はカウンターサービスの値。同じ人が別の端末で見ると別に数えます。</p>
<p id="stats-status" role="status">取得中です</p><div class="stats-scroll"><table><thead><tr>
<th><button data-sort="title">タイトル</button></th><th><button data-sort="type">種類</button></th>
<th><button data-sort="views">閲覧数</button></th><th><button data-sort="likes">いいね数</button></th>
<th><button data-sort="rate">いいね率</button></th></tr></thead><tbody id="stats-body"></tbody></table></div>
<script type="application/json" id="stats-data">""" + payload + """</script></main></body></html>"""
    write("stats.html", out)


def build_feeds(site, data):
    items = sorted_items(data)
    up = data["updatedAt"]
    urls = ["", "about.html", "jiten/index.html", "shorui/index.html"] + [f"category/{k}.html" for k in TOPICS] + [f"guides/{g['id']}.html" for g in data.get("guides", []) if not g.get("link")] + [f"articles/{it['id']}.html" for it in items] + [f"jiten/{t['id']}.html" for t in GLOSSARY["terms"]]
    sm = "".join(f"<url><loc>{e(site['baseUrl'] + u)}</loc><lastmod>{e(up[:10])}</lastmod></url>" for u in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /stats.html\nSitemap: {site['baseUrl']}sitemap.xml\n")
    def rfc822(d):
        dt = datetime.fromisoformat(d + "T07:00:00+09:00")
        return dt.strftime("%a, %d %b %Y %H:%M:%S +0900")
    rss = "".join(
        f"<item><title>{e(it['title'])}</title><link>{e(site['baseUrl'] + 'articles/' + it['id'] + '.html')}</link><guid>{e(site['baseUrl'] + 'articles/' + it['id'] + '.html')}</guid><pubDate>{rfc822(it.get('addedAt') or it['date'])}</pubDate><description>{e(it['summary'])}</description></item>"
        for it in items[:30]
    )
    write("feed.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{e(site["name"])}</title><link>{e(site["baseUrl"])}</link><description>{e(site["description"])}</description><language>ja</language>{rss}</channel></rss>\n')
    write(".nojekyll", "")


def check(data, pages=False):
    for item in load_shorui():
        assert item["page"]["url"].startswith(("https://www.pref.osaka.lg.jp/", "https://www.city.osaka.lg.jp/")), "書類のページURLが不正です"
    terms = GLOSSARY["terms"]
    ids_glossary = [t["id"] for t in terms]
    assert len(ids_glossary) == len(set(ids_glossary)), "辞典のidが重複しています"
    names = {}
    for t in terms:
        assert re.fullmatch(r"[A-Za-z0-9]+", t["id"]), "辞典のidは英数字にしてください"
        assert isinstance(t.get("points", []), list) and all(isinstance(p, str) and p.strip() for p in t.get("points", [])), f"{t['id']} のポイントが不正です"
        assert t.get("short", "").strip(), f"{t['id']} に短い意味がありません"
        assert all(r in ids_glossary for r in t.get("related", [])), f"{t['id']} の関連語がありません"
        for name in [t["term"]] + t.get("aliases", []):
            assert name not in names or names[name] == t["id"], f"辞典の表記が重複しています: {name}"
            names[name] = t["id"]
    for x in data["items"]:
        if x.get("ogImage"):
            assert re.fullmatch(r"assets/ogp/[a-z0-9-]+\.png", x["ogImage"]), f"{x['id']} の ogImage は assets/ogp/〜.png にする"
            assert os.path.exists(os.path.join(HERE, x["ogImage"])), f"{x['id']} の共有画像 {x['ogImage']} がありません"
    ga = data["site"].get("gaId", "")
    assert not ga or re.fullmatch(r"G-[A-Z0-9]{4,15}", ga), "gaId は G- で始まる測定IDにする"
    if pages:
        class AttributeCheck(HTMLParser):
            def handle_starttag(self, tag, attrs):
                for name, value in attrs:
                    if name == "title":
                        assert not re.search(r"<wbr\s*/?>", value or "", re.I), "title 属性に wbr があります"
        for folder, _, files in os.walk(HERE):
            if any(part.startswith('.') or part in ('node_modules', 'tools') for part in os.path.relpath(folder, HERE).split(os.sep) if part != '.'):
                continue
            for name in files:
                if name.endswith('.html'):
                    with open(os.path.join(folder, name), encoding='utf-8') as f:
                        AttributeCheck().feed(f.read())
        with open(os.path.join(HERE, 'feed.xml'), encoding='utf-8') as f:
            assert not re.search(r"<wbr\b|&lt;wbr\b", f.read(), re.I), "feed.xml に wbr があります"
        for folder, items in (("articles", data["items"]), ("guides", data.get("guides", []))):
            for item in [x for x in items if not x.get("link")]:
                with open(os.path.join(HERE, folder, item["id"] + ".html"), encoding="utf-8") as f:
                    assert 'src="../assets/likes.js" defer' in f.read(), f"{item['id']} に likes.js がありません"

    ids = [it["id"] for it in data["items"]]
    assert len(ids) == len(set(ids)), "記事のidが重複しています"
    for c in data.get("calendar", []):
        assert not c.get("link") or c["link"] in ids, f"予定のリンク先 {c.get('link')} がありません"
    for it in data["items"]:
        for s in it.get("sources", []):
            assert safe_url(s.get("url")), f"{it['id']} の出典のURLが https ではありません"
        for t in it.get("topics", []):
            assert t in TOPICS, f"{it['id']} の分野 {t} が不明です"
        pass
    gids = [g["id"] for g in data.get("guides", [])]
    assert len(gids) == len(set(gids)), "まとめのidが重複しています"
    for it in data.get("items", []) + data.get("guides", []):
        assert isinstance(it.get("answer"), str) and it["answer"].strip(), f"{it['id']} に answer がありません"
        assert len(it["answer"]) <= 80, f"{it['id']} の answer が長すぎます（80字まで）"
        assert len(it.get("three", [])) in (0, 3), f"{it['id']} の要点が3つではありません"
        for sec in it.get("body", []):
            assert sec.get("h"), f"{it['id']} の本文に見出しのない節があります"
            for x in sec.get("p", []) + sec.get("after", []):
                assert len(x) <= 140, f"{it['id']} の段落が長すぎます（140字まで）：{x[:20]}…"
            img = sec.get("img")
            if img:
                src = img.get("src", "")
                assert src.startswith("assets/") and ".." not in src.split("/") and os.path.isfile(os.path.join(HERE, src)), f"{it['id']} の画像がありません: {src}"
                assert img.get("alt"), f"{it['id']} の画像に alt がありません"
            t = sec.get("table")
            if t:
                assert all(len(r) == len(t["head"]) for r in t["rows"]), f"{it['id']} の表の列の数がそろっていません"


def main():
    data = load()
    check(data)
    site = data["site"]
    today = max(datetime.fromisoformat(data["updatedAt"]).astimezone(JST).date(), datetime.now(JST).date())
    build_index(site, data, today)
    for k in TOPICS:
        build_category(site, data, today, k)
    for it in data["items"]:
        build_article(site, data, today, it)
    for g in data.get("guides", []):
        build_guide(site, data, g)
    build_jiten(site, data)
    build_shorui(site, data)
    build_about(site, data)
    build_404(site, data)
    build_feeds(site, data)
    build_stats(data)
    check(data, pages=True)
    print(f"作成しました：記事{len(data['items'])}本、分野{len(TOPICS)}ページ")


if __name__ == "__main__":
    main()
