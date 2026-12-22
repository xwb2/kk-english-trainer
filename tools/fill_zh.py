# -*- coding: utf-8 -*-
"""给词库补中文释义（词库里 pos 为空的）。

中文来自有道词典的 trs 字段，只取第一义项并截短，写成「词性. 中文」。
已有 pos 的词不动。

用法：python fill_zh.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 项目根（脚本在 tools/ 下）
sys.path.insert(0, HERE)

import kk

WORDS_FILE = os.path.join(HERE, 'data', 'words.json')


def short_zh(trs):
    if not trs:
        return ''
    s = str(trs[0]).strip()
    for sep in ('；', ';'):
        if sep in s:
            s = s.split(sep)[0]
    s = s.replace('\n', ' ').strip()
    if len(s) > 40:
        s = s[:40].rstrip() + '…'
    return s


def main():
    words = json.load(open(WORDS_FILE, encoding='utf-8'))
    filled = 0
    miss = []
    for it in words:
        if it.get('pos'):
            continue
        w = str(it.get('word', '')).strip()
        if not w:
            continue
        if ' ' in w:
            # 短语：逐词拼中文没意义，跳过（让用户自己填）
            miss.append(w)
            continue
        try:
            e = kk.lookup(w.lower()) or {}
            zh = short_zh(e.get('trs'))
        except Exception:
            zh = ''
        if zh:
            it['pos'] = zh
            filled += 1
        else:
            miss.append(w)
    json.dump(words, open(WORDS_FILE, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('补中文 %d 条，仍缺 %d 条：%s' % (filled, len(miss), miss[:20]))


if __name__ == '__main__':
    main()
