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


def scene():
    root = ET.Element(TAG + 'svg', {'viewBox': '0 0 480 270'})
    ET.SubElement(root, TAG + 'rect', {'width': '480', 'height': '270',
                                      'rx': '28', 'fill': '#fff7e8'})
    return root


def write(root, path):
    ET.ElementTree(root).write(path, encoding='unicode', xml_declaration=False)
    with path.open('a', encoding='utf-8') as output:
        output.write('\n')


def main():
    for filename, name in SCENES.items():
        root = scene()
        root.append(character(name, 105, 5, 270, 260, filename + '-1-'))
        write(root, ROOT / 'assets' / 'illust' / (filename + '.svg'))
    root = scene()
    root.append(character('cheer', 55, 20, 205, 230, 'topic-osaka-1-'))
    root.append(character('kushikatsukun-normal', 250, 20, 205, 230, 'topic-osaka-2-'))
    write(root, ROOT / 'assets' / 'illust' / 'topic-osaka.svg')
    for area, name in BANNERS.items():
        filename = 'banner-' + area + '.svg'
        root = ET.parse(ROOT / 'tools' / 'illust_templates' / filename).getroot()
        root.append(character(name, 560, 8, 134.4, 134.4, 'banner-' + area + '-1-'))
        write(root, ROOT / 'assets' / filename)


if __name__ == '__main__':
    main()
