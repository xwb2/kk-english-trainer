# -*- coding: utf-8 -*-
"""给所有缺 kk 的词补 KK 音标（联网查有道，慢，跑一次要十几分钟）。

用法：python fill_kk_all.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 项目根（脚本在 tools/ 下）
sys.path.insert(0, HERE)

import kk

WORDS_FILE = os.path.join(HERE, 'data', 'words.json')


def main():
    words = json.load(open(WORDS_FILE, encoding='utf-8'))
    todo = [it for it in words if not it.get('kk')]
    print('待补 KK 的词：%d' % len(todo))
    done = 0
    for i, it in enumerate(todo):
        w = str(it.get('word', '')).strip().lower()
        if not w:
            continue
        try:
            e = kk.lookup(w) or {}
            us = e.get('us') or ''
            if us and ';' not in us and 'error' not in e:
                it['kk'] = kk.to_kk(us)
                done += 1
        except Exception:
            pass
        if (i + 1) % 100 == 0:
            json.dump(words, open(WORDS_FILE, 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=1)
            print('  进度 %d/%d  已补 %d' % (i + 1, len(todo), done))
    json.dump(words, open(WORDS_FILE, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('完成，补上 kk 的词 %d / %d' % (done, len(todo)))


if __name__ == '__main__':
    main()
