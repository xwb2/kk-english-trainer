# -*- coding: utf-8 -*-
"""
KK Phonetic Dictionary - local GUI lookup tool.
US IPA from Youdao -> KK phonetic conversion, cached locally.
Run: python3 kk.py   (or double-click the .bat)
"""
import json, os, re, sys, threading, subprocess, shutil, urllib.request, urllib.parse, ctypes
import tkinter as tk
from tkinter import font as tkfont

APP_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(APP_DIR, 'cache.json')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

# ---- KK conversion rules (Youdao US IPA -> Taiwan KK) ----
# 1. r-colored vowels first
# 2. compound regexes so a rule's output is never re-processed by a later rule
def _e(m):
    return 'e' if m.group(0) == 'e\u026a' else '\u025b'   # eɪ -> e, bare e -> ɛ

def _i(m):
    return 'i' if m.group(0) == 'i\u02d0' else '\u026a'   # iː -> i, bare i -> ɪ

def to_kk(us):
    if not us:
        return ''
    s = us
    s = re.sub(r'\u025c\u02d0r', '\u025d', s)   # ɜːr -> ɝ   (bird)
    s = re.sub(r'\u0259r', '\u025a', s)         # ər  -> ɚ   (water)
    s = re.sub(r'o\u028a', 'o', s)              # oʊ  -> o   (go)
    s = re.sub(r'e\u026a|e', _e, s)             # eɪ -> e, bare e -> ɛ (make/red)
    s = re.sub(r'i\u02d0|i', _i, s)             # iː -> i, bare i -> ɪ (see/city)
    s = s.replace('\u02d0', '')                 # remove length marks (ɑː ɔː uː)
    return s

def load_cache():
    try:
        with open(CACHE, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}

def save_cache(cache):
    try:
        if len(cache) > 2000:  # keep it small
            cache = dict(list(cache.items())[-1500:])
        with open(CACHE, 'w', encoding='utf-8') as f:
            json.dump(cache, f, ensure_ascii=False)
    except Exception:
        pass

def fetch(word):
    """Fetch entry from Youdao API. Returns dict or None."""
    url = 'https://dict.youdao.com/jsonapi?q=' + urllib.parse.quote(word)
    req = urllib.request.Request(url, headers=UA)
    d = json.load(urllib.request.urlopen(req, timeout=12))
    ec = d.get('ec') or {}
    wd = (ec.get('word') or [{}])[0]
    us = wd.get('usphone') or ''
    uk = wd.get('ukphone') or ''
    trs = []
    for t in (wd.get('trs') or []):
        for tr in (t.get('tr') or []):
            l_objs = tr.get('l') or []
            if isinstance(l_objs, dict):
                l_objs = [l_objs]
            for l in l_objs:
                for i in (l.get('i') or []):
                    txt = i if isinstance(i, str) else (i.get('#') if isinstance(i, dict) else '')
                    if txt and isinstance(txt, str):
                        trs.append(txt)
    if not us and not trs:
        return None
    return {'us': us, 'uk': uk, 'trs': trs[:8]}

def lookup(word):
    """Cached lookup, returns dict."""
    cache = load_cache()
    if word in cache:
        return cache[word]
    try:
        e = fetch(word)
    except Exception as ex:
        return {'error': '网络查询失败: %s\n（检查网络或稍后再试）' % ex}
    if e is None:
        return {'error': '没查到这个词: %s' % word}
    cache[word] = e
    save_cache(cache)
    return e

def audio_url(word, us=True):
    if ' ' in word:   # sentence/paragraph: Youdao dictvoice returns 500 for sentences, use Google TTS
        return 'https://translate.googleapis.com/translate_tts?ie=UTF-8&client=tw-ob&tl=%s&q=%s' % (
            'en' if us else 'en-gb', urllib.parse.quote(word))
    return 'https://dict.youdao.com/dictvoice?audio=%s&type=%s' % (
        urllib.parse.quote(word), '2' if us else '1')

def looks_like_sentence(s):
    """A query is a sentence/paragraph if it contains Chinese or more than one word."""
    return bool(re.search(r'[\u4e00-\u9fff]', s)) or len(s.split()) > 1

TRANS_CACHE_FILE = os.path.join(APP_DIR, 'trans_cache.json')

def _load_trans_cache():
    try:
        return json.load(open(TRANS_CACHE_FILE, encoding='utf-8'))
    except Exception:
        return {}

def _save_trans_cache(c):
    try:
        json.dump(c, open(TRANS_CACHE_FILE, 'w', encoding='utf-8'), ensure_ascii=False)
    except Exception:
        pass

def fetch_translation(text):
    """Translate a sentence/paragraph (cached; Google gtx, MyMemory fallback)."""
    c = _load_trans_cache()
    if text in c:
        return c[text]
    has_cn = bool(re.search(r'[\u4e00-\u9fff]', text))
    try:
        sl, tl = ('zh-CN', 'en') if has_cn else ('en', 'zh-CN')
        url = ('https://translate.googleapis.com/translate_a/single?client=gtx&sl=%s&tl=%s&dt=t&q=%s'
               % (sl, tl, urllib.parse.quote(text)))
        req = urllib.request.Request(url, headers=UA)
        d = json.load(urllib.request.urlopen(req, timeout=6))
        parts = [seg[0] for seg in d[0] if seg and seg[0]]
        if parts:
            t = ''.join(parts)
            c[text] = t
            _save_trans_cache(c)
            return t
    except Exception:
        pass
    try:  # fallback: MyMemory
        url = 'https://api.mymemory.translated.net/get?q=%s&langpair=%s' % (
            urllib.parse.quote(text), 'zh-CN|en' if has_cn else 'en|zh-CN')
        d = json.load(urllib.request.urlopen(
            urllib.request.Request(url, headers=UA), timeout=6))
        t = d.get('responseData', {}).get('translatedText')
        if t:
            c[text] = t
            _save_trans_cache(c)
            return t
    except Exception:
        pass
    return None

PLAY_LOCK = threading.Lock()   # serialize playback; MCI alias + mp3 file lock
VOICE_DIR = os.path.join(APP_DIR, 'voice_cache')   # one-time download per word/accent
os.makedirs(VOICE_DIR, exist_ok=True)

def _voice_file(word, us):
    return os.path.join(VOICE_DIR, '%s_%s.mp3' % (
        re.sub(r'[^A-Za-z0-9]', '_', word), 'us' if us else 'uk'))

FFMPEG = os.environ.get('FFMPEG') or shutil.which('ffmpeg') or 'ffmpeg'

def _slow_path(path):
    return path[:-4] + '_slow.mp3'

def _ensure_slow(path):
    """Return a 0.7x-speed version of the audio file (generated once via ffmpeg)."""
    slow = _slow_path(path)
    if os.path.exists(slow):
        return slow
    try:
        subprocess.run([FFMPEG, '-y', '-i', path, '-filter:a', 'atempo=0.7',
                        '-q:a', '4', slow], capture_output=True, timeout=30)
    except Exception:
        pass
    return slow if os.path.exists(slow) else path

def play_audio(url, word, us, slow=False):
    """Preemptive playback: any previous sound is stopped, then the new one plays.
    Returns error message or None."""
    with PLAY_LOCK:
        try:
            path = _voice_file(word, us)
            if not os.path.exists(path):            # download once, cache forever
                req = urllib.request.Request(url, headers=UA)
                data = urllib.request.urlopen(req, timeout=8).read()
                with open(path, 'wb') as f:
                    f.write(data)
            if slow:
                path = _ensure_slow(path)           # 0.7x speed via ffmpeg
            _play_file(path)
            return None
        except Exception as ex:
            return '发音失败: %s' % ex


def _play_file(path):
    """Play an mp3: Windows via MCI, macOS via afplay, Linux via mpv/ffplay."""
    if sys.platform == 'win32':
        mm = ctypes.windll.winmm.mciSendStringW
        mm('stop snd', None, 0, None)
        mm('close snd', None, 0, None)              # cut off old playback, release file
        mm('open "%s" type mpegvideo alias snd' % path, None, 0, None)
        mm('play snd', None, 0, None)               # async, don't wait
        return
    if sys.platform == 'darwin':
        cmd = ['afplay', path]
    elif shutil.which('mpv'):
        cmd = ['mpv', '--no-video', '--really-quiet', path]
    elif shutil.which('ffplay'):
        cmd = ['ffplay', '-nodisp', '-autoexit', '-loglevel', 'quiet', path]
    else:
        raise RuntimeError('需要 mpv 或 ffplay 才能播放音频')
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# ---- GUI ----
class App:
    def __init__(self, root):
        self.root = root
        root.title('KK 查词')
        # custom taskbar/window icon (minimal black square with white border)
        ico_path = os.path.join(APP_DIR, 'kk_icon.ico')
        if os.path.exists(ico_path):
            try:
                root.iconbitmap(ico_path.replace('\\', '/'))
            except Exception:
                pass
        root.geometry('540x640+300+80')
        root.attributes('-topmost', True)
        root.configure(bg='#f5f5f5')

        self.f_big = tkfont.Font(family='Microsoft YaHei', size=17, weight='bold')
        self.f_kk = tkfont.Font(family='Microsoft YaHei', size=24, weight='bold')
        self.f_norm = tkfont.Font(family='Microsoft YaHei', size=14)
        self.f_small = tkfont.Font(family='Microsoft YaHei', size=12)

        top = tk.Frame(root, bg='#f5f5f5')
        top.pack(fill='x', padx=12, pady=(14, 6))
        self.entry = tk.Entry(top, font=self.f_norm, relief='solid', bd=1)
        self.entry.pack(side='left', fill='x', expand=True, ipady=6)
        self.btn = tk.Button(top, text='查词', font=self.f_norm, command=self.search,
                             relief='flat', bg='#333333', fg='white', padx=18, pady=6)
        self.btn.pack(side='right', padx=(8, 0))
        self.entry.bind('<Return>', lambda e: self.search())

        body = tk.Frame(root, bg='white', relief='solid', bd=1)
        body.pack(fill='both', expand=True, padx=12, pady=6)

        self.lab_word = tk.Label(body, text='', font=self.f_big, bg='white', anchor='w')
        self.lab_word.pack(fill='x', padx=14, pady=(14, 0))
        self.lab_kk = tk.Label(body, text='', font=self.f_kk, bg='white', fg='#c0392b', anchor='w')
        self.lab_kk.pack(fill='x', padx=14, pady=(2, 0))
        self.lab_uk = tk.Label(body, text='', font=self.f_norm, bg='white', fg='#555555', anchor='w')
        self.lab_uk.pack(fill='x', padx=14)

        btns = tk.Frame(body, bg='white')
        btns.pack(fill='x', padx=14, pady=8)
        self.b_us = tk.Button(btns, text='▶ 美式发音', font=self.f_small, command=lambda: self.speak(True),
                              relief='flat', bg='#ececec', padx=12, pady=4)
        self.b_us.pack(side='left')
        self.b_uk = tk.Button(btns, text='▶ 英式发音', font=self.f_small, command=lambda: self.speak(False),
                              relief='flat', bg='#ececec', padx=12, pady=4)
        self.b_uk.pack(side='left', padx=8)
        self.slow_on = False
        self.b_slow = tk.Button(btns, text='慢速：关', font=self.f_small, command=self.toggle_slow,
                                relief='flat', bg='#ececec', padx=12, pady=4)
        self.b_slow.pack(side='left', padx=8)

        self.txt = tk.Text(body, font=self.f_norm, bg='white', relief='flat',
                           wrap='word', height=12, padx=6, pady=6)
        self.txt.pack(fill='both', expand=True, padx=8, pady=(0, 10))
        self.txt.tag_configure('num', foreground='#999999', font=self.f_small)

        self.status = tk.Label(root, text='输入单词查词，输入句子翻译（按 F9 呼出/收起）', font=self.f_small, bg='#f5f5f5', fg='#888888', anchor='w')
        self.status.pack(fill='x', padx=12, pady=(0, 8))
        self.last_word = ''
        root.protocol('WM_DELETE_WINDOW', self.hide_window)   # X button = hide, keep process alive
        self.root.after(120, self.check_hotkey)   # poll F9 global hotkey

    def check_hotkey(self):
        try:
            if ctypes.windll.user32.GetAsyncKeyState(0x78) & 1:   # F9 pressed
                self.toggle()
        except Exception:
            pass
        self.root.after(120, self.check_hotkey)

    def toggle(self):
        if self.root.state() == 'normal':
            self.root.withdraw()      # hide
        else:
            self.root.deiconify()     # show
            self.root.lift()
            self.root.attributes('-topmost', True)
            self.entry.focus_set()

    def hide_window(self):
        """X button: hide instead of closing, so F9 can always bring it back."""
        self.root.withdraw()

    def toggle_slow(self):
        self.slow_on = not self.slow_on
        self.b_slow.config(text='慢速：开' if self.slow_on else '慢速：关',
                           bg='#555555' if self.slow_on else '#ececec',
                           fg='white' if self.slow_on else 'black')
        self.status.config(text='慢速已开启（0.7倍速）' if self.slow_on else '慢速已关闭')

    def speak(self, us):
        if self.last_word:
            w = self.last_word
            self.status.config(text='发音中…')
            threading.Thread(target=self._play, args=(w, us), daemon=True).start()

    def _play(self, w, us):
        err = play_audio(audio_url(w, us), w, us, slow=self.slow_on)
        if err:
            self.root.after(0, lambda: self.status.config(text=err))
        else:
            self.root.after(0, lambda: self.status.config(
                text='发音完成（慢速' if self.slow_on else '发音完成（已缓存，下次秒播）'))

    def search(self):
        w = self.entry.get().strip()
        if not w:
            return
        self.last_word = w
        self.status.config(text='查询中…')
        threading.Thread(target=self.do_search, args=(w,), daemon=True).start()

    def do_search(self, w):
        if looks_like_sentence(w):
            trans = fetch_translation(w)
            self.root.after(0, lambda: self.show_translation(w, trans))
        else:
            e = lookup(w.lower())
            self.root.after(0, lambda: self.show(w, e))

    def show_translation(self, src, trans):
        self.txt.delete('1.0', 'end')
        self.txt.insert('end', '原文：' + src + '\n\n译文：' + (trans or '（翻译失败，请检查网络）'))
        if trans:
            self.lab_word.config(text='原文：' + (src if len(src) <= 60 else src[:57] + '…'))
            self.lab_kk.config(text=trans)
            self.lab_uk.config(text='（整句/整段翻译；发音按钮读英文部分）')
            has_cn = bool(re.search(r'[\u4e00-\u9fff]', src))
            self.last_word = trans if has_cn else src   # pronunciation = English side
            self.status.config(text='整句翻译完成')
        else:
            self.lab_word.config(text=src)
            self.lab_kk.config(text='')
            self.lab_uk.config(text='')
            self.status.config(text='翻译失败')

    def show(self, w, e):
        if 'error' in e:
            self.lab_word.config(text=w)
            self.lab_kk.config(text='')
            self.lab_uk.config(text='')
            self.txt.delete('1.0', 'end')
            self.txt.insert('end', e['error'])
            self.status.config(text='没查到')
            return
        self.lab_word.config(text=w)
        self.lab_kk.config(text=to_kk(e.get('us', '')) or '（无美音音标）')
        uk = e.get('uk', '')
        us = e.get('us', '')
        self.lab_uk.config(text=('英式 %s    美式 %s' % (uk, us)) if (uk or us) else '')
        self.txt.delete('1.0', 'end')
        trs = e.get('trs', [])
        if trs:
            for i, t in enumerate(trs, 1):
                self.txt.insert('end', '%d. ' % i, 'num')
                self.txt.insert('end', t + '\n')
        else:
            self.txt.insert('end', '（无中文释义）')
        self.status.config(text='缓存命中' if w.lower() in load_cache() else '已缓存到本地，下次秒开')

if __name__ == '__main__':
    if '--selftest' in sys.argv:
        tests = {
            'water': '\u02c8w\u0254t\u025a', 'see': 'si', 'make': 'mek', 'bird': 'b\u025d' + 'd',
            'letter': '\u02c8l\u025bt\u025a', 'cat': 'k\u00e6t', 'car': 'k\u0251r', 'good': '\u0261\u028ad',
            'boy': 'b\u0254\u026a', 'now': 'na\u028a', 'use': 'juz', 'three': '\u03b8ri',
            'world': 'w\u025dld', 'answer': '\u02c8\u00e6ns\u025a', 'go': '\u0261o', 'home': 'hom',
            'take': 'tek', 'name': 'nem', 'red': 'r\u025bd', 'bed': 'b\u025bd', 'pen': 'p\u025bn',
            'too': 'tu', 'food': 'fud', 'school': 'skul', 'about': '\u0259\u02c8ba\u028at',
            'idea': 'a\u026a\u02c8di\u0259', 'girl': '\u0261\u025dl', 'sir': 's\u025d',
            'doctor': '\u02c8d\u0251kt\u025a', 'teacher': '\u02c8tit\u0283\u025a',
            'mother': '\u02c8m\u028c\u00f0\u025a', 'father': '\u02c8f\u0251\u00f0\u025a',
            'very': '\u02c8v\u025br\u026a', 'city': '\u02c8s\u026at\u026a', 'happy': '\u02c8h\u00e6p\u026a',
        }
        samples = {
            'water': '\u02c8w\u0254\u02d0t\u0259r', 'see': 'si\u02d0', 'make': 'me\u026ak',
            'bird': 'b\u025c\u02d0rd', 'letter': '\u02c8let\u0259r', 'cat': 'k\u00e6t',
            'car': 'k\u0251\u02d0r', 'good': '\u0261\u028ad', 'boy': 'b\u0254\u026a', 'now': 'na\u028a',
            'use': 'ju\u02d0z', 'three': '\u03b8ri\u02d0', 'world': 'w\u025c\u02d0rld',
            'answer': '\u02c8\u00e6ns\u0259r', 'go': '\u0261o\u028a', 'home': 'ho\u028am',
            'take': 'te\u026ak', 'name': 'ne\u026am', 'red': 'red', 'bed': 'bed', 'pen': 'pen',
            'too': 'tu\u02d0', 'food': 'fu\u02d0d', 'school': 'sku\u02d0l', 'about': '\u0259\u02c8ba\u028at',
            'idea': 'a\u026a\u02c8di\u02d0\u0259', 'girl': '\u0261\u025c\u02d0rl', 'sir': 's\u025c\u02d0r',
            'doctor': '\u02c8d\u0251\u02d0kt\u0259r', 'teacher': '\u02c8ti\u02d0t\u0283\u0259r',
            'mother': '\u02c8m\u028c\u00f0\u0259r', 'father': '\u02c8f\u0251\u02d0\u00f0\u0259r',
            'very': '\u02c8veri', 'city': '\u02c8s\u026ati', 'happy': '\u02c8h\u00e6pi',
        }
        bad = 0
        for w, expect in tests.items():
            got = to_kk(samples[w])
            ok = got == expect
            if not ok:
                bad += 1
                print('FAIL', w, 'got', got, 'expect', expect)
        print('selftest:', 'ALL %d PASS' % len(tests) if bad == 0 else '%d FAIL' % bad)
        sys.exit(0 if bad == 0 else 1)

    import sys
    # ---- single instance guard: second launch just brings the existing window up ----
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW(None, False, 'KKLookup_Mutex_2026')
    if kernel32.GetLastError() == 183:      # ERROR_ALREADY_EXISTS
        hwnd = ctypes.windll.user32.FindWindowW(None, 'KK 查词')
        if hwnd:
            # NOTE: c_void_p is required - raw int gets truncated to 32-bit on x64
            ctypes.windll.user32.ShowWindow(ctypes.c_void_p(hwnd), 5)        # SW_SHOW
            ctypes.windll.user32.SetForegroundWindow(ctypes.c_void_p(hwnd))  # bring to front
        sys.exit(0)
    root = tk.Tk()
    root.withdraw()          # start hidden; press F9 to show the window
    App(root)
    root.mainloop()
