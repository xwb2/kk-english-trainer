# -*- coding: utf-8 -*-
"""按 KK 音标音素补齐例词。

用途：现有的 57 个词是按话题挑的高频词，用来「顺带见见音标」够，但
要真掌握 KK，得更系统的样本：每个音素 8~12 个例词 + 最小对立对。

这个脚本不改已有词的任何字段（中文/例句/分类都不动），只在末尾追加
一批按音素编号的例词，并给每个词标一个新分类「音标 · <音素>」。

用法：python build_phoneme_words.py
注意：要联网查音标（有道 / eng_to_ipa），跑之前确认代理或网络。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 项目根（脚本在 tools/ 下）
sys.path.insert(0, HERE)

DATA = os.path.join(HERE, 'data')
WORDS_FILE = os.path.join(DATA, 'words.json')

# ── 音素 → 例词（KK 音标写法）────────────────────────────────
# 元音 17 个（含 ɚ ɝ 卷舌）+ 辅音 24 个，每个音素给一组词，
# 优先选「这个词的音标里该音素特别明显」的高频词。
PHONEMES = {
    # ---------------- 元音 ----------------
    'i':   ['see', 'tree', 'meet', 'week', 'green', 'keep', 'need', 'sleep', 'feel', 'clean'],
    'ɪ':   ['sit', 'big', 'fish', 'give', 'live', 'think', 'win', 'ship', 'kick', 'chips'],
    'e':   ['bed', 'red', 'pen', 'ten', 'desk', 'help', 'next', 'test', 'step', 'send'],
    'ɛ':   ['get', 'set', 'let', 'met', 'said', 'head', 'friend', 'bread', 'dead', 'many'],
    'æ':   ['cat', 'bat', 'map', 'bag', 'hand', 'plan', 'last', 'fast', 'class', 'thank'],
    'ɑ':   ['far', 'car', 'star', 'park', 'hard', 'dark', 'card', 'farm', 'part', 'start'],
    'ɔ':   ['law', 'saw', 'fall', 'call', 'wall', 'talk', 'walk', 'small', 'tall', 'ball'],
    'o':   ['go', 'so', 'no', 'home', 'open', 'most', 'over', 'show', 'know', 'slow'],
    'u':   ['too', 'two', 'food', 'moon', 'soon', 'room', 'school', 'cool', 'pool', 'true'],
    'ʊ':   ['book', 'look', 'good', 'put', 'full', 'pull', 'push', 'cook', 'foot', 'stood'],
    'ʌ':   ['cup', 'but', 'cut', 'run', 'sun', 'up', 'one', 'come', 'love', 'some'],
    'ə':   ['about', 'above', 'away', 'again', 'around', 'idea', 'sofa', 'panda', 'zebra', 'banana'],
    'ɚ':   ['teacher', 'water', 'father', 'mother', 'dinner', 'summer', 'winter', 'letter', 'computer', 'number'],
    'ɝ':   ['her', 'bird', 'work', 'word', 'girl', 'first', 'third', 'turn', 'learn', 'earth'],
    'eɪ':  ['day', 'say', 'way', 'play', 'make', 'take', 'name', 'late', 'wait', 'rain'],
    'aɪ':  ['time', 'like', 'line', 'fine', 'high', 'night', 'light', 'right', 'my', 'why'],
    'ɔɪ':  ['boy', 'toy', 'joy', 'oil', 'coin', 'voice', 'point', 'noise', 'choice', 'join'],
    'aʊ':  ['now', 'how', 'out', 'house', 'about', 'down', 'found', 'round', 'sound', 'cloud'],
    'oɪ':  ['boy', 'toy', 'join', 'coin'],   # 旧写法合并
    # ---------------- 辅音 ----------------
    'p':   ['pen', 'pie', 'cap', 'keep', 'happy', 'apple', 'paper', 'stop', 'open', 'shop'],
    'b':   ['bed', 'big', 'book', 'bag', 'job', 'club', 'baby', 'table', 'number', 'about'],
    't':   ['ten', 'top', 'cat', 'time', 'water', 'letter', 'little', 'city', 'take', 'sit'],
    'd':   ['dog', 'day', 'red', 'desk', 'door', 'good', 'need', 'read', 'idea', 'ladder'],
    'k':   ['key', 'cat', 'book', 'milk', 'back', 'look', 'school', 'clean', 'quick', 'desk'],
    'g':   ['go', 'get', 'big', 'bag', 'good', 'give', 'girl', 'game', 'again', 'dog'],
    'f':   ['fan', 'fish', 'four', 'fine', 'life', 'leaf', 'coffee', 'office', 'half', 'laugh'],
    'v':   ['van', 'very', 'five', 'give', 'love', 'live', 'have', 'over', 'seven', 'voice'],
    'θ':   ['think', 'three', 'thank', 'thing', 'month', 'math', 'mouth', 'bath', 'both', 'health'],
    'ð':   ['this', 'that', 'they', 'them', 'then', 'there', 'mother', 'father', 'other', 'weather'],
    's':   ['see', 'sun', 'sea', 'nice', 'city', 'house', 'small', 'slow', 'class', 'bus'],
    'z':   ['zoo', 'zero', 'his', 'is', 'easy', 'busy', 'music', 'these', 'nose', 'rose'],
    'ʃ':   ['she', 'ship', 'shop', 'fish', 'show', 'sure', 'short', 'wash', 'wish', 'fresh'],
    'ʒ':   ['usual', 'measure', 'pleasure', 'vision', 'television', 'garage', 'genre', 'massage', 'mirage', 'beige'],
    'h':   ['he', 'hat', 'hot', 'home', 'hand', 'help', 'hope', 'happy', 'house', 'behind'],
    'ʧ':   ['chair', 'cheap', 'child', 'teach', 'watch', 'much', 'lunch', 'catch', 'which', 'picture'],
    'ʤ':   ['job', 'jump', 'just', 'age', 'page', 'large', 'bridge', 'change', 'orange', 'village'],
    'm':   ['man', 'map', 'meet', 'milk', 'name', 'time', 'come', 'some', 'mother', 'small'],
    'n':   ['no', 'name', 'nice', 'nine', 'one', 'sun', 'man', 'open', 'under', 'number'],
    'ŋ':   ['sing', 'song', 'long', 'king', 'thing', 'ring', 'wing', 'bring', 'spring', 'young'],
    'l':   ['let', 'leg', 'long', 'light', 'look', 'like', 'home', 'life', 'little', 'apple'],
    'r':   ['red', 'run', 'right', 'room', 'read', 'rain', 'green', 'friend', 'three', 'car'],
    'j':   ['yes', 'you', 'year', 'yellow', 'young', 'your', 'yesterday', 'beyond', 'music', 'use'],
    'w':   ['we', 'way', 'why', 'want', 'water', 'work', 'week', 'window', 'one', 'quick'],
}

# 音素的中文说明（显示在分类名里）
PHONEME_NAME = {
    'i': '长衣', 'ɪ': '短衣', 'e': '短哎', 'ɛ': '哎口大', 'æ': '大嘴哎',
    'ɑ': '大嘴啊', 'ɔ': '圆口奥', 'o': '长欧', 'u': '长乌', 'ʊ': '短乌',
    'ʌ': '短阿', 'ə': '弱读额', 'ɚ': '卷舌额', 'ɝ': '卷舌耳',
    'eɪ': 'A→I', 'aɪ': '啊→衣', 'ɔɪ': '奥→衣', 'aʊ': '啊→乌',
    'oɪ': '奥→衣(旧)', 'p': '清p', 'b': '浊b', 't': '清t', 'd': '浊d',
    'k': '清k', 'g': '浊g', 'f': '清f', 'v': '浊v', 'θ': '咬舌清', 'ð': '咬舌浊',
    's': '清s', 'z': '浊z', 'ʃ': 'sh', 'ʒ': 'zh', 'h': 'h', 'ʧ': 'ch', 'ʤ': 'j',
    'm': 'm', 'n': 'n', 'ŋ': 'ng', 'l': 'l', 'r': 'r', 'j': 'y', 'w': 'w',
}


def main():
    import importer
    words = json.load(open(WORDS_FILE, encoding='utf-8'))
    have = {str(w.get('word', '')).lower() for w in words}
    added = 0
    for ph, lst in PHONEMES.items():
        cat = '音标 · %s %s' % (ph, PHONEME_NAME.get(ph, ''))
        for wd in lst:
            if wd.lower() in have:
                continue
            kk = importer.fill_kk(wd)
            words.append({
                'word': wd,
                'cat': cat,
                'pos': '',
                'kk': kk,
                'tip': '音素 %s（%s）' % (ph, PHONEME_NAME.get(ph, '')),
                'example': '', 'example_zh': '', 'example_kk': '',
            })
            have.add(wd.lower())
            added += 1
    json.dump(words, open(WORDS_FILE, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('新增 %d 词，总计 %d 词' % (added, len(words)))


if __name__ == '__main__':
    main()
