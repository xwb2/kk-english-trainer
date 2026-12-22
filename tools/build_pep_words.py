# -*- coding: utf-8 -*-
"""把「人教版小学-初中英语」分册词库（data_src/pep/*.json）并进 data/words.json。

数据来源：github.com/cyforkk/pep-english-words 的 public/data/textbooks/
（源自 lilinji/English 的人教版 xlsx，社区整理，仅供个人学习）

规则：
- 按册/单元建立分类：`小学 · 三年级上 · U1` / `初中 · 七年级上 · U1`
- 中文释义：取 zh 里的第一义项（去掉重复、截短）
- 音标：数据里自带 DJ（带 / ），同时用 kk.lookup 补 KK
- 已有词（同名单词）只补空字段，不覆盖原有例句/分类
"""
import json
import os
import re
import sys
import glob

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 项目根（脚本在 tools/ 下）
sys.path.insert(0, HERE)

PEP_DIR = os.path.join(HERE, 'data_src', 'pep')
WORDS_FILE = os.path.join(HERE, 'data', 'words.json')

# 册 → 学段中文 + 册名
BOOK_TAG = {
    'pep-primary-g3-s1': ('小学', '三年级上'),
    'pep-primary-g3-s2': ('小学', '三年级下'),
    'pep-primary-g4-s1': ('小学', '四年级上'),
    'pep-primary-g4-s2': ('小学', '四年级下'),
    'pep-primary-g5-s1': ('小学', '五年级上'),
    'pep-primary-g5-s2': ('小学', '五年级下'),
    'pep-primary-g6-s1': ('小学', '六年级上'),
    'pep-primary-g6-s2': ('小学', '六年级下'),
    'pep-junior-g7-s1': ('初中', '七年级上'),
    'pep-junior-g7-s2': ('初中', '七年级下'),
    'pep-junior-g8-s1': ('初中', '八年级上'),
    'pep-junior-g8-s2': ('初中', '八年级下'),
    'pep-junior-g9': ('初中', '九年级全'),
}


def short_zh(zh):
    """把 zh 整理成简短中文：取第一义项（按 ； 切），去掉词性前缀重复。"""
    s = (zh or '').strip()
    if not s:
        return ''
    for sep in ('；', ';'):
        if sep in s:
            s = s.split(sep)[0]
    s = s.replace('\n', ' ').strip()
    # 去掉 "[测]" 这类标注
    s = re.sub(r'\[[^\]]*\]', '', s).strip()
    if len(s) > 32:
        s = s[:32].rstrip() + '…'
    return s


def main():
    sys.setrecursionlimit(10000)
    import kk

    words = json.load(open(WORDS_FILE, encoding='utf-8'))
    have = {str(w.get('word', '')).lower() for w in words}
    added = 0
    merged = 0

    for path in sorted(glob.glob(os.path.join(PEP_DIR, '*.json'))):
        book = os.path.basename(path)[:-5]
        stage, vol = BOOK_TAG.get(book, ('?', book))
        d = json.load(open(path, encoding='utf-8'))
        for ui, unit in enumerate(d.get('units', []), 1):
            cat = '%s · %s · U%d' % (stage, vol, ui)
            for item in unit.get('words', []):
                en = str(item.get('en', '')).strip()
                zh = short_zh(item.get('zh'))
                if not en:
                    continue
                key = en.lower()
                if key in have:
                    # 已有词：只补中文
                    for w in words:
                        if str(w.get('word', '')).lower() == key:
                            if not w.get('pos') and zh:
                                w['pos'] = zh
                            break
                    merged += 1
                    continue
                kk_str = ''
                dj_str = ''
                ph = item.get('phonetic', '') or ''
                if ph:
                    # 数据自带音标是英式（DJ），带 /
                    dj_str = ph.strip().strip('/').split(';')[0].strip()
                words.append({
                    'word': en,
                    'cat': cat,
                    'pos': zh,
                    'kk': kk_str,
                    'dj': dj_str,
                    'tip': '',
                    'example': '', 'example_zh': '', 'example_kk': '',
                })
                have.add(key)
                added += 1

    json.dump(words, open(WORDS_FILE, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('新增 %d 词，合并 %d，总计 %d 词' % (added, merged, len(words)))


if __name__ == '__main__':
    main()
