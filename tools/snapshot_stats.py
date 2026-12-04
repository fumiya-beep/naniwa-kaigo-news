#!/usr/bin/env python3
"""カウンターの値を日本時間の日付で保存する。"""
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
BASE = 'https://abacus.jasoncameron.dev/info/naniwa-kaigo-news/'


def get_count(key):
    for _ in range(4):
        try:
            with urlopen(BASE + quote(key, safe='-_. '), timeout=15) as response:
                data = json.load(response)
                if data.get('exists') is False:
                    return 0
                value = data['value']
                return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None
        except HTTPError as exc:
            if exc.code == 404:
                return 0
            time.sleep(11 if exc.code == 429 else 2)
        except (URLError, OSError, ValueError, KeyError, TypeError):
            time.sleep(2)
    return None


def main():
    data = json.loads((ROOT / 'data.json').read_text(encoding='utf-8'))
    today = datetime.now(timezone(timedelta(hours=9))).date().isoformat()
    items = []
    first = True
    for kind, group in (('記事', data['items']), ('まとめ', data.get('guides', []))):
        for item in group:
            counts = []
            for prefix in ('view-', 'like-'):
                if not first:
                    time.sleep(0.45)
                first = False
                counts.append(get_count(prefix + item['id']))
            items.append({'id': item['id'], 'type': kind, 'title': item['title'], 'views': counts[0], 'likes': counts[1]})
    target = ROOT / 'stats' / (today + '.json')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({'date': today, 'items': items}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(target)


if __name__ == '__main__':
    main()
