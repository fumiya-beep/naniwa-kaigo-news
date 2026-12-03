#!/usr/bin/env python3
"""キャラクター素材を埋め込み、サイトの場面絵を作る。"""
from copy import deepcopy
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', NS)
TAG = '{%s}' % NS

SCENES = {
    'guide-shimekiri': 'calendar', 'guide-hojokin': 'money',
    'guide-shido': 'magnifier', 'guide-kiso': 'read',
    'guide-yougo': 'okonomin-point', 'topic-money': 'money',
    'topic-system': 'phone', 'topic-shogai': 'care',
}
BANNERS = {'kuni': 'point', 'fu': 'normal', 'shi': 'smile'}


def character(name, x, y, width, height, prefix):
    source = ET.parse(ROOT / 'assets' / 'chara' / (name + '.svg')).getroot()
    # 素材内の参照も一緒に変更し、同じ素材を複数置いても衝突させない。
    ids = {element.get('id'): prefix + element.get('id')
           for element in source.iter() if element.get('id')}
    for element in source.iter():
        for key, value in list(element.attrib.items()):
            if key == 'id':
                element.set(key, ids[value])
            else:
                for old, new in ids.items():
                    value = re.sub(r'url\(\s*([\'"]?)#' + re.escape(old) + r'\1\s*\)',
                                   lambda m: 'url(' + m.group(1) + '#' + new + m.group(1) + ')', value)
                    if value == '#' + old:
                        value = '#' + new
                element.set(key, value)
        if element.tag == TAG + 'style' and element.text:
            for old, new in ids.items():
                element.text = re.sub(r'#' + re.escape(old) + r'(?![\w-])', '#' + new, element.text)
    nested = ET.Element(TAG + 'svg', {'x': str(x), 'y': str(y), 'width': str(width),
                                     'height': str(height), 'viewBox': source.attrib['viewBox']})
    for child in source:
        nested.append(deepcopy(child))
    return nested


# 景色はキャラクターと別の領域に描き、元の素材には手を加えない。
SCENE_ART = {
    'guide-shimekiri': ('#ffe7e0', '#ff6b4a', """
      <rect x="305" y="42" width="132" height="133" rx="10" fill="#fff7e8"/><path d="M305 76h132"/><path d="M330 32v20m80-20v20"/><path d="M325 99h12m18 0h12m18 0h12m-72 24h12m18 0h12m18 0h12m-72 24h12m18 0h12"/>
      <circle cx="393" cy="207" r="32" fill="#fff7e8"/><path d="M393 187v21l14 8"/>
    """),
    'guide-hojokin': ('#fff2c9', '#ffc83d', """
      <circle cx="326" cy="89" r="22" fill="#ffc83d"/><circle cx="380" cy="68" r="22" fill="#ffc83d"/><text x="326" y="97" text-anchor="middle" font-size="24" stroke="none" fill="#4a2c1a">¥</text><text x="380" y="76" text-anchor="middle" font-size="24" stroke="none" fill="#4a2c1a">¥</text>
      <ellipse cx="377" cy="171" rx="67" ry="45" fill="#ffb7a5"/><path d="M329 148l-5-24 27 13m57 65 5 16h-18l-5-9m-44-2-4 11h-18l5-20" fill="#ffb7a5"/><circle cx="406" cy="158" r="4" fill="#4a2c1a"/><ellipse cx="439" cy="177" rx="14" ry="10" fill="#ffb7a5"/><path d="M360 137h28"/>
    """),
    'guide-shido': ('#ddf6f1', '#1fb39a', """
      <rect x="309" y="38" width="130" height="185" rx="10" fill="#fff7e8"/><rect x="350" y="28" width="48" height="20" rx="7" fill="#ffc83d"/>
      <path d="M329 77h18v18h-18z M329 119h18v18h-18z M329 161h18v18h-18z M332 84l6 6 12-14 M332 126l6 6 12-14 M362 86h55 M362 128h55 M362 170h55"/>
    """),
    'guide-kiso': ('#e5ecff', '#4d7cfe', """
      <rect x="302" y="41" width="140" height="177" rx="7" fill="#e9a65a"/><path d="M311 126h122 M311 203h122"/><path d="M320 61h22v64h-22z" fill="#ffb7a5"/><path d="M344 70h23v55h-23z" fill="#fff2c9"/><path d="M370 56h24v69h-24z" fill="#ddf6f1"/><path d="M398 72h24v53h-24z" fill="#f1e8fd"/><path d="M321 143h24v59h-24z" fill="#e5ecff"/><path d="M349 153h24v49h-24z" fill="#fff7e8"/><path d="M380 143l24-5 13 60-24 5z" fill="#ffb7a5"/>
    """),
    'guide-yougo': ('#f1e8fd', '#9b5de5', """
      <path d="M313 54h117a16 16 0 0 1 16 16v92a16 16 0 0 1-16 16h-65l-32 28 7-28h-27a16 16 0 0 1-16-16V70a16 16 0 0 1 16-16z" fill="#fff7e8"/><text x="372" y="142" text-anchor="middle" font-family="sans-serif" font-size="57" font-weight="bold" stroke="none" fill="#4a2c1a">あ？</text>
    """),
    'topic-money': ('#fff2c9', '#ffc83d', """
      <path d="M310 48v165h137"/><path d="M326 192h24v-41h-24z" fill="#ffb7a5"/><path d="M362 192h24v-75h-24z" fill="#1fb39a"/><path d="M398 192h24V80h-24z" fill="#4d7cfe"/><path d="M326 130l44-38 48-32m-20 0h20v20"/>
    """),
    'topic-system': ('#e5ecff', '#4d7cfe', """
      <rect x="302" y="56" width="143" height="109" rx="9" fill="#fff7e8"/><rect x="314" y="68" width="119" height="84" rx="3" fill="#ddf6f1"/><path d="M325 91h96 M325 108h72 M325 125h84 M373 166v26m-35 0h70"/><path d="M290 194h166l-13 18H303z" fill="#fff7e8"/>
    """),
    'topic-shogai': ('#f1e8fd', '#9b5de5', """
      <circle cx="339" cy="68" r="12" fill="#e9a65a"/><circle cx="340" cy="140" r="31" fill="none"/><path d="M339 84v39h32l13 27h14 M339 103h29"/><circle cx="405" cy="92" r="11" fill="#e9a65a"/><circle cx="437" cy="92" r="11" fill="#e9a65a"/><path d="M405 105v38m32-38v38m-32-25 16 10 16-10m-32 25-10 25m10-25 10 25m22-25-10 25m10-25 10 25"/>
    """),
    'topic-osaka': ('#ffe7e0', '#ff6b4a', """
      <path d="M302 139h144l-12 17H314z" fill="#e9a65a"/><path d="M319 135V91h110v44z" fill="#fff7e8"/><path d="M310 91l19-15h90l19 15z M336 76V55h76v21z M328 55l16-13h60l16 13z" fill="#1fb39a"/><path d="M350 107h15v28h-15z M385 107h15v28h-15z" fill="#e9a65a"/>
      <path d="M307 200h132l-18 26h-96z" fill="#e9a65a"/><circle cx="337" cy="194" r="14" fill="#e9a65a"/><circle cx="372" cy="194" r="14" fill="#e9a65a"/><circle cx="407" cy="194" r="14" fill="#e9a65a"/><path d="M329 191h16m19 0h16m19 0h16" stroke="#8a4b1f"/>
    """),
}


def scene(filename):
    background, accent, artwork = SCENE_ART[filename]
    root = ET.Element(TAG + 'svg', {'viewBox': '0 0 480 270'})
    ET.SubElement(root, TAG + 'rect', {'width': '480', 'height': '270',
                                      'rx': '28', 'fill': background})
    for x, y, radius in [(45, 43, 27), (254, 28, 17), (459, 241, 25)]:
        ET.SubElement(root, TAG + 'circle', {'cx': str(x), 'cy': str(y),
                      'r': str(radius), 'fill': accent, 'opacity': '.12'})
    group = ET.fromstring('<g xmlns="%s" stroke="#4a2c1a" stroke-width="3.5" '
                          'stroke-linecap="round" stroke-linejoin="round" '
                          'fill="none">%s</g>' % (NS, artwork))
    root.append(group)
    return root


def write(root, path):
    ET.ElementTree(root).write(path, encoding='unicode', xml_declaration=False)
    with path.open('a', encoding='utf-8') as output:
        output.write('\n')


def main():
    for filename, name in SCENES.items():
        root = scene(filename)
        root.append(character(name, -25, -20, 324, 312, filename + '-1-'))
        write(root, ROOT / 'assets' / 'illust' / (filename + '.svg'))
    root = scene('topic-osaka')
    root.append(character('cheer', -12, 25, 175, 220, 'topic-osaka-1-'))
    root.append(character('kushikatsukun-normal', 130, 25, 175, 220, 'topic-osaka-2-'))
    write(root, ROOT / 'assets' / 'illust' / 'topic-osaka.svg')
    colors = {'kuni': '#4d7cfe', 'fu': '#ff6b4a', 'shi': '#9b5de5'}
    for area, name in BANNERS.items():
        filename = 'banner-' + area + '.svg'
        root = ET.parse(ROOT / 'tools' / 'illust_templates' / filename).getroot()
        for defs in root.findall(TAG + 'defs'):
            root.remove(defs)
        root.find(TAG + 'rect').set('fill', colors[area])
        for label in root.findall(TAG + 'text'):
            label.set('fill', '#fff')
            label.set('font-weight', '900')
            label.set('stroke', '#4a2c1a')
            label.set('stroke-width', '3')
            label.set('paint-order', 'stroke')
        root.append(character(name, 560, 8, 134.4, 134.4, 'banner-' + area + '-1-'))
        write(root, ROOT / 'assets' / filename)



if __name__ == '__main__':
    main()
