# -*- coding: utf-8 -*-
"""补音标：读 data 下三个 json，凡 kk 为空/含噪声的条目重新生成。
不动中文、例句、分类等任何其他字段。
用法: 双击 生成音标.bat，或 python fill_kk.py
"""
import os, sys, json, re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 项目根（脚本在 tools/ 下）
sys.path.insert(0, HERE)  # kk.py 随项目附带

try:
    import kk
except Exception as e:
    print('!! 无法导入 kk.py：', e)
    print('   检查 kk.py 是否还在')
    input('按回车退出')
    sys.exit(1)

try:
    import eng_to_ipa as eipa
except Exception:
    eipa = None
    print('提示: eng_to_ipa 未安装，将只用有道')

DATA = os.path.join(HERE, 'data')
SKIP = {'a', 'an', 'the'}
_mem = {}


def one(word):
    """单词 → KK 音标字符串；失败返回 ''"""
    lw = (word or '').strip().lower()
    if not lw or lw in SKIP:
        return ''
    if lw in _mem:
        return _mem[lw]
    res = ''
    try:
        e = kk.lookup(lw) or {}
        us = e.get('us') or ''
        # 有道对短语返回 "ə; e" 这类拼接噪声，含分号即判失败
        if 'error' not in e and us and ';' not in us:
            res = kk.to_kk(us)
    except Exception:
        res = ''
    if (not res or not res.strip('/').strip()) and eipa is not None:
        ipa = eipa.convert(lw)
        if '*' not in ipa and ';' not in ipa:
            res = '/' + ipa + '/'
    _mem[lw] = res
    return res


def line_kk(text):
    """整句 → 逐词音标，空格分隔"""
    out = []
    for w in re.findall(r"[A-Za-z][A-Za-z']*", text or ''):
        k = one(w).strip('/')
        if k:
            out.append(k)
    return ' '.join(out)


def bad(v):
    return (not v) or (';' in v) or ('*' in v)


def fill_words(path):
    arr = json.load(open(path, encoding='utf-8'))
    fixed = 0
    for it in arr:
        if bad(it.get('kk')):
            it['kk'] = one(it.get('word', ''))
            fixed += 1
        if bad(it.get('example_kk')) and it.get('example'):
            it['example_kk'] = line_kk(it['example'])
            fixed += 1
    json.dump(arr, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('  words.json    %d 条，补/修 %d 处' % (len(arr), fixed))


def fill_phrases(path):
    arr = json.load(open(path, encoding='utf-8'))
    fixed = 0
    for it in arr:
        if bad(it.get('kk')):
            it['kk'] = line_kk(it.get('en', ''))
            fixed += 1
    json.dump(arr, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('  phrases.json  %d 条，补/修 %d 处' % (len(arr), fixed))


def fill_scenes(path):
    arr = json.load(open(path, encoding='utf-8'))
    fixed = 0
    for s in arr:
        for ln in s.get('lines', []):
            if bad(ln.get('kk')):
                ln['kk'] = line_kk(ln.get('en', ''))
                fixed += 1
    json.dump(arr, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('  scenes.json   %d 个场景，补/修 %d 处' % (len(arr), fixed))


def main():
    print('=' * 46)
    print('  补音标（不会改动你写的中文/例句/分类）')
    print('=' * 46)
    for name, fn in [('words.json', fill_words),
                     ('phrases.json', fill_phrases),
                     ('scenes.json', fill_scenes)]:
        p = os.path.join(DATA, name)
        if not os.path.exists(p):
            print('  %s 不存在，跳过' % name)
            continue
        try:
            fn(p)
        except json.JSONDecodeError as e:
            print('  !! %s 格式错误（多半是少了个逗号或引号）：%s' % (name, e))
        except Exception as e:
            print('  !! %s 处理失败：%s' % (name, e))
    print('-' * 46)
    print('完成。关掉训练台重新打开就能看到新内容。')
    input('按回车退出')


if __name__ == '__main__':
    main()
