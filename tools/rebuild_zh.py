# -*- coding: utf-8 -*-
"""用有道词典的「第一义项」重建全部释义（有道按常用度排序，比词书源准）。

背景：人教版 xlsx 的中文释义取自词典第一义项，常取到冷门义
（together→新潮的、height→高地、Bob→短发）。有道 trs 首条是按常用
频率排的，抽查 10/10 都对。

规则：
- 只改「小学/初中」分类（人教版源）的释义；音标词/话题词本来就是对的
- 有道查不到 → 保留原释义
- 取 trs 第一条，按 ； 切成前 1~2 个义项，总长 ≤ 26 字
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 项目根（脚本在 tools/ 下）
sys.path.insert(0, HERE)

import kk

WORDS_FILE = os.path.join(HERE, 'data', 'words.json')

POS_MAP = {
    'n.': 'n.', 'v.': 'v.', 'vt.': 'v.', 'vi.': 'v.', 'adj.': 'adj.',
    'adv.': 'adv.', 'pron.': 'pron.', 'prep.': 'prep.', 'conj.': 'conj.',
    'num.': 'num.', 'art.': 'art.', 'aux.': 'aux.', 'int.': 'int.',
    'det.': 'det.', 'abbr.': 'abbr.',
}


def clean(trs0):
    """把有道的一条释义整理成短的：保留词性前缀 + 前 1~2 个义项。"""
    s = str(trs0).strip()
    s = s.replace('\n', ' ')
    # 词性前缀
    m = re.match(r'^([a-z]+\.)\s*', s)
    pos = ''
    if m:
        pos = POS_MAP.get(m.group(1), m.group(1))
        s = s[m.end():]
    # 去掉尖括号标注 <美> 〈口〉 等
    s = re.sub(r'[<〈][^>〉]*[>〉]', '', s)
    # 取前两个义项（按 ； 切），每个义项再按 ： 切掉后面的解释文字
    parts = []
    for p in re.split(r'[；;]', s):
        p = p.strip()
        if not p:
            continue
        if '：' in p:
            p = p.split('：')[0].strip()
        if p:
            parts.append(p)
    out = '；'.join(parts[:2])
    if len(out) > 28:
        out = out[:28].rstrip('，、；') + '…'
    return (pos + ' ' + out).strip() if pos else out


def main():
    words = json.load(open(WORDS_FILE, encoding='utf-8'))
    todo = [x for x in words if (x.get('cat') or '').startswith(('小学', '初中'))]
    print('要重建的人教版词：%d' % len(todo))
    changed = 0
    miss = []
    for i, it in enumerate(todo):
        w = str(it.get('word', '')).strip()
        if not w:
            continue
        try:
            e = kk.lookup(w.lower()) or {}
            trs = e.get('trs') or []
            if not trs:
                miss.append(w)
                continue
            new = clean(trs[0])
            if new and new != it.get('pos'):
                it['pos'] = new
                changed += 1
            elif new:
                pass
        except Exception:
            miss.append(w)
        if (i + 1) % 200 == 0:
            json.dump(words, open(WORDS_FILE, 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=1)
            print('  %d/%d 改 %d' % (i + 1, len(todo), changed))
    json.dump(words, open(WORDS_FILE, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('完成，改 %d，查不到 %d：%s' % (changed, len(miss), miss[:20]))


if __name__ == '__main__':
    main()
