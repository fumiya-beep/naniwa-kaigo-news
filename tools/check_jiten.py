#!/usr/bin/env python3
"""辞典データと生成済みページの点検（標準ライブラリのみ）。"""
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
terms = json.loads((ROOT / 'glossary.json').read_text(encoding='utf-8'))['terms']
data = json.loads((ROOT / 'data.json').read_text(encoding='utf-8'))
issues = []
ids = {t.get('id', '') for t in terms}
for field, label in [('id', 'ID'), ('term', '用語名')]:
    for value, count in Counter(t.get(field, '') for t in terms).items():
        if count > 1:
            issues.append(f'{label}の重複「{value}」: {count}件')
for t in terms:
    ident = t.get('id', 'IDなし')
    for target in t.get('related', []):
        if target not in ids:
            issues.append(f'{ident}: 関連語の行き先がありません: {target}')
    if not t.get('sources'):
        issues.append(f'{ident}: 出典がありません')
    length = len(t.get('short', '').strip())
    if length < 30 or length > 70:
        issues.append(f'{ident}: ひとことで言うとが{length}文字です（目安30〜70文字）')
    for field in ('term', 'short', 'detail', 'example', 'points'):
        value = t.get(field, '')
        content = ' '.join(value) if isinstance(value, list) else str(value)
        for word in ('案', 'つまり', 'ざっくり', '──', 'Owner'):
            if word in content:
                issues.append(f'{ident}: {field}に禁止語「{word}」があります')
    if not (ROOT / 'jiten' / f'{ident}.html').is_file():
        issues.append(f'{ident}: 専用ページが生成されていません')

def walk(value, location='data.json'):
    if isinstance(value, dict):
        for key, child in value.items(): walk(child, f'{location}.{key}')
    elif isinstance(value, list):
        for i, child in enumerate(value): walk(child, f'{location}[{i}]')
    elif isinstance(value, str):
        for match in re.finditer(r'(?:\.\./|/)?jiten/(?:index\.html)?(?:#[A-Za-z0-9_-]+|[A-Za-z0-9_-]+\.html)', value):
            link = match.group()
            parsed = urlsplit(link)
            target = unquote(parsed.fragment) if parsed.fragment else Path(parsed.path).stem
            if target != 'index' and target not in ids:
                issues.append(f'{location}: 辞典リンクの行き先がありません: {link}')
walk(data)
for issue in issues:
    print('・' + issue)
print(f'点検結果: {len(issues)}件の問題（{len(terms)}語）')
raise SystemExit(1 if issues else 0)
