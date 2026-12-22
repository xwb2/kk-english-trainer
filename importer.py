# -*- coding: utf-8 -*-
"""导入自己的单词表 / 导出成 CSV。

支持的导入格式（每行一条，自动识别）：

    apple                 只有单词
    apple 苹果            英文 + 中文（空格 / 逗号 / 制表符 / 全角逗号都行）
    apple,苹果,水果        英文 + 中文 + 分类
    apple\t苹果\t水果      制表符（Excel 复制出来的最常见）
    abandon                中文列可以空着，导入后再补

也接受 .csv（第一行不是英文单词时自动当表头跳过）和 .txt。

音标用 kk.py 自动补（有道 → eng_to_ipa 兜底）；补不到就留空，不影响使用。
"""

import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

SKIP = {'a', 'an', 'the'}
_EN_WORD = re.compile(r'^[A-Za-z][A-Za-z\'\-\. ]*$')
_HEADER_WORDS = {
    'word', 'words', 'english', 'en', 'term', 'vocab', 'vocabulary',
    '单词', '英文', '英语', '词', '词条',
}


# ---------- 词条解析 ----------
def parse_line(line):
    """一行 → (word, zh, cat)。解析不出单词返回 None。"""
    s = (line or '').strip().lstrip('\ufeff')
    if not s or s.startswith('#'):
        return None
    # 统一分隔符：制表符 / 全角逗号 / 竖线 → 半角逗号
    s = s.replace('\t', ',').replace('，', ',').replace('｜', ',').replace('|', ',')
    parts = [p.strip() for p in s.split(',') if p.strip()]
    if len(parts) == 1:
        # 没有逗号/制表符：按「第一个非 ASCII 字符」切开，支持 "apple 苹果"
        m = re.match(r'^([A-Za-z][A-Za-z\'\-\. ]*?)\s+([^\x00-\x7f].*)$', s)
        if m:
            parts = [m.group(1).strip(), m.group(2).strip()]
    if not parts:
        return None
    word = parts[0].strip()
    if word.lower() in _HEADER_WORDS or word.lower() in _HEADER_WORDS:
        return None                       # 表头
    if not _EN_WORD.match(word) or not re.search(r'[A-Za-z]', word):
        return None
    zh = parts[1].strip() if len(parts) > 1 else ''
    if zh.lower() in _HEADER_WORDS:
        return None                       # 中文表头列
    cat = parts[2].strip() if len(parts) > 2 else ''
    return word, zh, cat


def parse_file(path):
    """文件 → [(word, zh, cat), ...]，按出现顺序去重。"""
    out, seen = [], set()
    encodings = ('utf-8-sig', 'utf-8', 'gb18030', 'latin-1')
    text = None
    for enc in encodings:
        try:
            with open(path, encoding=enc) as f:
                text = f.read()
            break
        except (UnicodeDecodeError, LookupError):
            continue
    if text is None:
        raise ValueError('文件编码认不出来（试过 utf-8 / gb18030）')
    for raw in text.splitlines():
        row = parse_line(raw)
        if not row:
            continue
        key = row[0].lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


# ---------- 音标 ----------
def fill_kk(word):
    """单个词 → KK 音标（失败返回 ''）。"""
    lw = (word or '').strip().lower()
    if not lw or lw in SKIP:
        return ''
    try:
        import kk
        e = kk.lookup(lw) or {}
        us = e.get('us') or ''
        if 'error' not in e and us and ';' not in us:
            return kk.to_kk(us)
    except Exception:
        pass
    try:
        import eng_to_ipa
        ipa = eng_to_ipa.convert(lw)
        if ipa and '*' not in ipa:
            return '/' + ipa + '/'
    except Exception:
        pass
    return ''


def build_entries(rows, cat_default='我的词库', with_kk=True):
    """[(word, zh, cat)] → words.json 条目列表。"""
    out = []
    for word, zh, cat in rows:
        out.append({
            'word': word,
            'cat': cat or cat_default,
            'pos': zh or '',
            'kk': fill_kk(word) if with_kk else '',
            'tip': '',
            'example': '',
            'example_zh': '',
            'example_kk': '',
        })
    return out


# ---------- 合并 ----------
def merge_into(existing, new, replace_kk=True):
    """把 new 合进 existing。返回 (合并后列表, 新增数, 更新数)。

    同名单词（不区分大小写）合并：保留原有的例句/分类，只补空字段和新音标。
    """
    idx = {str(w.get('word', '')).lower(): w for w in existing}
    added = updated = 0
    for it in new:
        key = str(it.get('word', '')).lower()
        cur = idx.get(key)
        if cur is None:
            existing.append(it)
            idx[key] = it
            added += 1
            continue
        changed = False
        # 中文释义以「导入的」为准：原词库里可能是英文词性标注，导入表里通常带中文
        if it.get('pos') and it['pos'] != cur.get('pos'):
            has_cjk = any('\u4e00' <= ch <= '\u9fff' for ch in it['pos'])
            cur_has_cjk = any('\u4e00' <= ch <= '\u9fff' for ch in str(cur.get('pos', '')))
            if has_cjk and not cur_has_cjk:
                cur['pos'] = it['pos']
                changed = True
        for field in ('tip', 'example', 'example_zh', 'example_kk'):
            if not cur.get(field) and it.get(field):
                cur[field] = it[field]
                changed = True
        if replace_kk and not cur.get('kk') and it.get('kk'):
            cur['kk'] = it['kk']
            changed = True
        if it.get('cat') and (not cur.get('cat') or cur.get('cat') in ('', '我的词库')):
            cur['cat'] = it['cat']
            changed = True
        if changed:
            updated += 1
    return existing, added, updated


# ---------- 导出 ----------
def export_csv(words, path):
    """words → CSV（Excel 可直接打开）。返回导出条数。"""
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['word', 'kk', 'pos', 'cat', 'example', 'example_zh'])
        n = 0
        for it in words:
            w.writerow([it.get('word', ''), it.get('kk', ''), it.get('pos', ''),
                        it.get('cat', ''), it.get('example', ''), it.get('example_zh', '')])
            n += 1
    return n


def export_word_list(words, path):
    """只要「单词 + 中文」两列，喂给 Anki / 背单词 App 最省事。"""
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        for it in words:
            w.writerow([it.get('word', ''), it.get('pos', '')])
    return len(words)


# ---------- 补丁（patch）：别人改过的词，合并回来 ----------
PATCH_FIELDS = ('kk', 'dj', 'pos', 'example', 'example_zh', 'example_kk', 'cat', 'tip')


def apply_patch(existing, patch):
    """把 patch（list of dict）合并进 existing。

    和 merge_into 的区别：**patch 是「改过的」，应该覆盖原值**（只有空值不覆盖）。
    patch 里没有的词会被当作新词加进去。

    返回 (合并后列表, 覆盖数, 新增数)。
    """
    idx = {str(w.get('word', '')).lower(): w for w in existing}
    updated = added = 0
    for it in patch:
        if not isinstance(it, dict):
            continue
        word = str(it.get('word', '')).strip()
        if not word:
            continue
        key = word.lower()
        cur = idx.get(key)
        if cur is None:
            existing.append(dict(it))
            idx[key] = existing[-1]
            added += 1
            continue
        touched = False
        for f in PATCH_FIELDS:
            v = it.get(f)
            if v is None:
                continue
            v = str(v).strip()
            if v and v != str(cur.get(f, '') or ''):
                cur[f] = v
                touched = True
        if touched:
            cur['edited'] = True
            updated += 1
    return existing, updated, added
