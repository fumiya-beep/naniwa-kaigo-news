#!/usr/bin/env python3
"""朝の更新で見る公式ページのうち、前回から変わったものだけを短く知らせる。

使い方: python3 tools/check_sources.py        （変わったページと、新しく出たリンクの文字だけを出す）
        python3 tools/check_sources.py --save （確かめ終わったら、今の状態を stats/sources-state.json に記録）
ページ全体を毎回読まずに済ませ、読む量（トークン）を減らすための道具。
"""
import hashlib, html, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(HERE, "stats", "sources-state.json")
SOURCES = {
    "介護給付費分科会": "https://www.mhlw.go.jp/stf/shingi/shingi-hosho_126698.html",
    "介護保険部会": "https://www.mhlw.go.jp/stf/shingi/shingi-hosho_126734.html",
    "障害福祉報酬改定検討チーム": "https://www.mhlw.go.jp/stf/shingi/other-syougai_446935_00001.html",
    "介護保険最新情報": "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/kaigo_koureisha/index_00010.html",
    "介護情報基盤": "https://www.mhlw.go.jp/stf/newpage_59231.html",
    "大阪府 介護テクノロジー補助金": "https://www.pref.osaka.lg.jp/o090100/koreishisetsu/kaigo_technology/tech.html",
}


def fetch(url):
    for _ in range(2):
        r = subprocess.run(["curl", "-sL", "--max-time", "40", url], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout.decode("utf-8", "ignore")
    return None


def links(page):
    out = set()
    for m in re.finditer(r"<a[^>]+href=\"([^\"]+)\"[^>]*>(.*?)</a>", page, re.S):
        t = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", m.group(2)))).strip()
        if 6 <= len(t) <= 120:
            out.add(t)
    return out


def main():
    save = "--save" in sys.argv
    try:
        state = json.load(open(STATE, encoding="utf-8"))
    except Exception:
        state = {}
    new_state, changed, failed = {}, 0, []
    for name, url in SOURCES.items():
        page = fetch(url)
        if page is None:
            failed.append(name)
            new_state[name] = state.get(name, {})
            continue
        body = re.sub(r"<(script|style)[\s\S]*?</\1>", "", page)
        text = re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", body))
        digest = hashlib.sha1(text.encode()).hexdigest()
        ls = sorted(links(body))
        old = state.get(name, {})
        new_state[name] = {"url": url, "hash": digest, "links": ls}
        if old.get("hash") == digest:
            continue
        changed += 1
        added = [l for l in ls if l not in set(old.get("links", []))]
        print(f"■ 変わった：{name} {url}")
        for l in added[:15]:
            print(f"  ＋ {l}")
        if not old:
            print("  （初回のため全体を記録。中身は必要な時だけ読む）")
    if failed:
        print("読めなかった：" + "・".join(failed))
    if not changed:
        print("変わったページはありません。")
    if save:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        json.dump(new_state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("記録しました：stats/sources-state.json")


if __name__ == "__main__":
    main()
