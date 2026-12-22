# -*- coding: utf-8 -*-
"""KK音标英语训练台 —— 本地离线，不烧AI额度。
词库: data/words.json
用法: python app.py
字号: 首次启动默认偏大；可用右上角 A+ / A- 调节，或 Ctrl+= / Ctrl+-；设置存 data/settings.json
"""
import os, sys, json, random, threading
import tkinter as tk
from tkinter import ttk, messagebox

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # kk.py 随项目附带

DATA = os.path.join(HERE, 'data')
os.makedirs(DATA, exist_ok=True)
VOICE = os.path.join(HERE, 'voice')
os.makedirs(VOICE, exist_ok=True)
WORDS_FILE = os.path.join(DATA, 'words.json')
PHRASES_FILE = os.path.join(DATA, 'phrases.json')
STATE_FILE = os.path.join(DATA, 'progress.json')
SETTINGS_FILE = os.path.join(DATA, 'settings.json')
REPORTS_FILE = os.path.join(DATA, 'reports.json')

NL = chr(10)
BG, FG, MUTED, LINE, ACC = '#1a1a1a', '#f2f2f2', '#b8b8b8', '#3a3a3a', '#e6e6e6'
CARD = '#242424'

# 字号档位（默认第 3 档，偏大一档）
SCALE_PRESETS = [1.0, 1.15, 1.3, 1.45, 1.62]
SCALE = [1.3]
# 音标体系：'kk' 只看 KK（美式）/ 'dj' 只看 DJ（英式）/ 'both' 两个都看
PHON = ['both']
DPI = [1.0]      # 系统缩放系数（150% -> 1.5），由 main() 在 Tk() 之后填入


def _dpi():
    return DPI[0]


def _sz(n):
    """字号 = 基准 * 用户档位 * 系统DPI系数（DPI 感知后必须自己乘，否则字偏小）"""
    return max(10, int(round(n * SCALE[0] * _dpi())))


def _wrap(px):
    """换行宽度随 DPI 缩放"""
    return int(px * _dpi())


def fonts():
    """每次调用按当前缩放生成字体元组，改字号后可整体刷新"""
    return {
        'title': ('Microsoft YaHei UI', _sz(20), 'bold'),
        'small': ('Microsoft YaHei UI', _sz(14)),
        'body':  ('Microsoft YaHei UI', _sz(17)),
        'big':   ('Microsoft YaHei UI', _sz(22), 'bold'),
        'word':  ('Consolas', _sz(42), 'bold'),
        'kk':    ('Consolas', _sz(28), 'bold'),
        'kkdj':  ('Consolas', _sz(22)),
        'pos':   ('Microsoft YaHei UI', _sz(26), 'bold'),
        'ex':    ('Microsoft YaHei UI', _sz(19)),
        'exkk':  ('Consolas', _sz(17)),
        'en':    ('Consolas', _sz(19), 'bold'),
        'who':   ('Microsoft YaHei UI', _sz(16), 'bold'),
    }


def font_entry():
    """听写输入框的字体（等宽，输入英文好认）"""
    return ('Consolas', _sz(20))


def load_json(p, default):
    try:
        with open(p, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def save_json(p, obj):
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


# ---------------- 发音 ----------------
_voice_cache = {}


def play_mp3(path):
    """Windows MCI 播放，不带 wait（带 wait 在子线程会卡死）"""
    import ctypes
    mci = ctypes.windll.winmm.mciSendStringW
    mci('close kkvoice', None, 0, 0)
    mci('open "{}" type mpegvideo alias kkvoice'.format(path), None, 0, 0)
    mci('play kkvoice', None, 0, 0)


def speak_async(content, rate, on_done=None):
    """edge_tts 生成 mp3 并播放（首次联网生成，之后离线复用，不烧 AI 额度）"""
    import hashlib
    if not isinstance(content, str):
        return
    content = content.strip()
    if not content:
        return
    key = hashlib.md5((content + str(rate)).encode('utf-8')).hexdigest()[:16]
    path = _voice_cache.get(key)
    if not path or not os.path.exists(path):
        path = os.path.join(VOICE, key + '.mp3')

    def work():
        try:
            if not os.path.exists(path):
                import asyncio, edge_tts

                async def gen():
                    c = edge_tts.Communicate(content, 'en-US-AriaNeural', rate=rate)
                    await c.save(path)

                asyncio.run(gen())
            play_mp3(path)
        except Exception as e:
            print('TTS失败', e)
        if on_done:
            on_done()

    _voice_cache[key] = path
    threading.Thread(target=work, daemon=True).start()


# ---------------- 主程序 ----------------

def edit_word(parent, app, it):
    """弹出编辑框：发现词条有错，直接改好存回词库。

    只改 app.words 里那一条（按 word 匹配），保存走 app._after_edit()。
    """
    top = tk.Toplevel(parent)
    top.title('修改词条 · %s' % it.get('word', ''))
    top.configure(bg=BG)
    top.resizable(False, False)
    try:
        top.transient(parent)
        top.grab_set()
    except Exception:
        pass

    pad = {'padx': 12, 'pady': 6}
    tk.Label(top, text=it.get('word', ''), bg=BG, fg=FG,
             font=('Consolas', _sz(20), 'bold')).grid(row=0, column=0, columnspan=2,
                                                      sticky='w', padx=12, pady=(12, 4))
    fields = [('word', '单词'), ('kk', 'KK 音标'), ('dj', 'DJ 音标'),
              ('pos', '中文释义'), ('example', '例句'), ('example_zh', '例句中文')]
    vars_ = {}
    for i, (key, label) in enumerate(fields, start=1):
        tk.Label(top, text=label, bg=BG, fg=MUTED,
                 font=('Microsoft YaHei UI', _sz(14))).grid(row=i, column=0, sticky='e', **pad)
        v = tk.StringVar(value=str(it.get(key, '') or ''))
        w = tk.Entry(top, textvariable=v, bg='#2f2f2f', fg=FG, insertbackground=FG,
                     relief='flat', width=46)
        w.grid(row=i, column=1, sticky='w', **pad)
        vars_[key] = v

    def do_save():
        changed = False
        for key, v in vars_.items():
            new = v.get().strip()
            old = str(it.get(key, '') or '').strip()
            if new != old:
                it[key] = new
                changed = True
        if it.get('example') and not it.get('example_zh'):
            pass  # 允许只有英文例句
        try:
            top.grab_release()
        except Exception:
            pass
        top.destroy()
        app._after_edit(it, changed)

    btns = tk.Frame(top, bg=BG)
    btns.grid(row=len(fields) + 1, column=1, sticky='e', pady=(4, 12))
    tk.Button(btns, text='取消', bg=CARD, fg=MUTED, relief='flat', cursor='hand2',
              command=lambda: (top.grab_release(), top.destroy())).pack(side='right')
    tk.Button(btns, text='保存修改', bg=ACC, fg='#111', relief='flat', cursor='hand2',
              command=do_save).pack(side='right', padx=(0, 8))
    tk.Label(top, text='注意：这条只改你这台电脑上的词库（data/words.json），不影响别人。',
             bg=BG, fg='#8a8a8a', font=('Microsoft YaHei UI', _sz(12))).grid(
        row=len(fields) + 2, column=0, columnspan=2, sticky='w', padx=12, pady=(0, 10))
    top.wait_window(top)



class App:
    def __init__(self, root):
        self.root = root
        self.settings = load_json(SETTINGS_FILE, {})
        if self.settings.get('scale') in SCALE_PRESETS:
            SCALE[0] = self.settings['scale']
        if self.settings.get('phon') in ('kk', 'dj', 'both'):
            PHON[0] = self.settings['phon']

        root.title('KK 音标英语训练台')

        # DPI 感知后 winfo_* 给的是真实像素；先把系统缩放读出来
        try:
            DPI[0] = root.winfo_fpixels('1i') / 96.0
        except Exception:
            DPI[0] = 1.0
        if DPI[0] < 1.0:
            DPI[0] = 1.0

        # 窗口尺寸：拿真实可用工作区（已扣任务栏），别用 screenheight 硬算
        sw = root.winfo_screenwidth()
        sh = root.winfo_screenheight()
        try:
            import ctypes, ctypes.wintypes as wt
            rc = wt.RECT()
            ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rc), 0)
            avail_w, avail_h = rc.right - rc.left, rc.bottom - rc.top
        except Exception:
            avail_w, avail_h = sw, int(sh * 0.95)
        # 留出边距，保证底部按钮一定在屏幕内
        w = min(int(1800 * DPI[0]), avail_w - int(80 * DPI[0]))
        h = min(int(1120 * DPI[0]), avail_h - int(90 * DPI[0]))
        x = max(0, (sw - w) // 2)
        y = max(0, (avail_h - h) // 2)
        root.geometry('%dx%d+%d+%d' % (w, h, x, y))
        root.configure(bg=BG)
        root.minsize(int(1080 * DPI[0]), int(720 * DPI[0]))

        self.words = load_json(WORDS_FILE, [])
        self.phrases = load_json(PHRASES_FILE, [])
        self.scenes = load_json(os.path.join(DATA, 'scenes.json'), [])
        self.prog = load_json(STATE_FILE, {'known': [], 'day': 1, 'log': {}})

        self.queue = []
        self.idx = 0
        self.revealed = False
        self.dictation = False

        self.build_ui()
        self.reload_bank()
        self.apply_fonts()

    def toggle_phon(self):
        """KK → DJ → 双，循环切换"""
        order = ['kk', 'dj', 'both']
        i = order.index(PHON[0]) if PHON[0] in order else 2
        PHON[0] = order[(i + 1) % len(order)]
        self.settings['phon'] = PHON[0]
        save_json(SETTINGS_FILE, self.settings)
        self.phon_btn.config(text='音标: ' + {'kk': 'KK', 'dj': 'DJ', 'both': '双'}[PHON[0]])
        self.show_card()

    # ---- 字号 ----
    def bump_scale(self, delta):
        i = SCALE_PRESETS.index(SCALE[0]) if SCALE[0] in SCALE_PRESETS else 2
        i = max(0, min(len(SCALE_PRESETS) - 1, i + delta))
        SCALE[0] = SCALE_PRESETS[i]
        self.settings['scale'] = SCALE[0]
        save_json(SETTINGS_FILE, self.settings)
        self.apply_fonts()
        self.show_card()

    def apply_fonts(self):
        """把所有控件的字体按当前缩放刷新一遍"""
        f = fonts()
        for w, key in getattr(self, '_font_binds', []):
            try:
                w.config(font=f[key])
            except Exception:
                pass
        # 文本区里的 tag 字体
        for txt, tags in getattr(self, '_tag_binds', []):
            for tag, key in tags.items():
                try:
                    txt.tag_config(tag, font=f[key])
                except Exception:
                    pass
        # 下拉列表字体
        for combo, fix in getattr(self, '_popdown_fixes', []):
            fix()
        # notebook 标签页字体
        try:
            ttk.Style().configure('TNotebook.Tab', font=f['body'], padding=[22, 11])
        except Exception:
            pass
        self.scale_lbl.config(text='字号 %d%%' % int(SCALE[0] * 100))

    def reg(self, widget, key):
        """登记控件字体，供统一刷新"""
        self._font_binds.append((widget, key))
        return widget

    def _combo_popdown_fix(self, combo):
        """ttk.Combobox 展开的下拉列表是内部 Listbox，默认不吃 font，
        必须直接给 popdown 里的 listbox 设字体，否则选项还是小字"""
        def fix(_=None):
            try:
                pd = self.root.tk.call('ttk::combobox::PopdownWindow', combo)
                lb = '%s.f.l' % pd
                self.root.tk.call(lb, 'configure', '-font', fonts()['body'])
            except Exception as e:
                print('popdown fix failed', e)
        combo.bind('<Button-1>', lambda e: (fix(), None)[1], add='+')
        self._popdown_fixes = getattr(self, '_popdown_fixes', [])
        self._popdown_fixes.append((combo, fix))
        fix()

    # ---- UI ----
    def build_ui(self):
        self._font_binds = []
        self._tag_binds = []
        f = fonts()

        top = tk.Frame(self.root, bg=BG)
        top.pack(fill='x', padx=28, pady=(18, 6))

        self.reg(tk.Label(top, text='KK 音标英语训练台', bg=BG, fg=FG), 'title').pack(side='left')

        # 字号调节（右上角）
        self.scale_lbl = tk.Label(top, text='', font=f['small'], bg=BG, fg=MUTED)
        self.reg(self.scale_lbl, 'small').pack(side='right', padx=(8, 0))
        self.reg(tk.Button(top, text='A+', command=lambda: self.bump_scale(1),
                           bg=CARD, fg=FG, relief='flat', cursor='hand2', width=3),
                 'body').pack(side='right', padx=2)
        self.reg(tk.Button(top, text='A-', command=lambda: self.bump_scale(-1),
                           bg=CARD, fg=FG, relief='flat', cursor='hand2', width=3),
                 'body').pack(side='right', padx=2)

        self.phon_btn = tk.Button(top, text='音标: ' + {'kk': 'KK', 'dj': 'DJ', 'both': '双'}[PHON[0]],
                                  font=f['small'], bg=CARD, fg=MUTED,
                                  relief='flat', cursor='hand2', command=self.toggle_phon)
        self.phon_btn.pack(side='right', padx=(10, 0))

        self.stat = tk.Label(top, text='', font=f['small'], bg=BG, fg=MUTED)
        self.reg(self.stat, 'small').pack(side='right', padx=20)

        nb = ttk.Notebook(self.root)
        nb.pack(fill='both', expand=True, padx=20, pady=(0, 14))
        style = ttk.Style()
        try:
            style.theme_use('default')
        except Exception:
            pass
        style.configure('TNotebook', background=BG, borderwidth=0)
        style.configure('TNotebook.Tab', font=f['body'], padding=[22, 11])

        self.tab_train = tk.Frame(nb, bg=BG)
        self.tab_write = tk.Frame(nb, bg=BG)
        self.tab_talk = tk.Frame(nb, bg=BG)
        nb.add(self.tab_train, text='  练词 + 发音  ')
        nb.add(self.tab_write, text='  表达 + 写作  ')
        nb.add(self.tab_talk, text='  对话扮演  ')

        self.build_train(self.tab_train)
        self.build_write(self.tab_write)
        self.build_talk(self.tab_talk)

        self.root.bind('<Control-equal>', lambda e: self.bump_scale(1))
        self.root.bind('<Control-plus>', lambda e: self.bump_scale(1))
        self.root.bind('<Control-minus>', lambda e: self.bump_scale(-1))

    # ---- Tab1 练词 ----
    def build_train(self, p):
        f = fonts()
        bar = tk.Frame(p, bg=BG)
        bar.pack(fill='x', padx=10, pady=(14, 8))

        # 两级筛选：先选学段（小学/初中/音标/话题），再选册·单元
        self.stage_var = tk.StringVar(value='全部')
        self.reg(tk.Label(bar, text='学段', bg=BG, fg=MUTED), 'small').pack(side='left', padx=(0, 4))
        self.stage_box = ttk.Combobox(bar, textvariable=self.stage_var, state='readonly',
                                      width=7, font=f['body'])
        self.stage_box.pack(side='left', ipady=4)
        self.stage_box.bind('<<ComboboxSelected>>', lambda e: self._on_stage_change())
        self._font_binds.append((self.stage_box, 'body'))
        self._combo_popdown_fix(self.stage_box)

        self.reg(tk.Label(bar, text='单元', bg=BG, fg=MUTED), 'small').pack(side='left', padx=(8, 4))
        self.cat_var = tk.StringVar(value='全部')
        self.cat_box = ttk.Combobox(bar, textvariable=self.cat_var, state='readonly',
                                    width=18, font=f['body'])
        self.cat_box.pack(side='left', ipady=4)
        self.cat_box.bind('<<ComboboxSelected>>', lambda e: self.reload_bank())
        self._font_binds.append((self.cat_box, 'body'))
        self._combo_popdown_fix(self.cat_box)

        # 左侧：学词用的主按钮组
        left_grp = tk.Frame(bar, bg=BG)
        left_grp.pack(side='left')
        self.reg(tk.Button(left_grp, text='▶ 下一个', bg=ACC, fg='#111', relief='flat',
                           command=self.next_card, cursor='hand2',
                           activebackground='#fff'), 'body').pack(side='left', padx=(10, 0))
        self.reg(tk.Button(left_grp, text='✔ 已会', bg=CARD, fg=FG, relief='flat',
                           command=self.mark_known, cursor='hand2'), 'body').pack(side='left', padx=(8, 0))
        self.reg(tk.Button(left_grp, text='🔊 慢速', bg=CARD, fg=FG, relief='flat',
                           command=self.say_slow, cursor='hand2'), 'body').pack(side='left', padx=(8, 0))
        self.reg(tk.Button(left_grp, text='↺ 复习', bg=CARD, fg=MUTED, relief='flat',
                           command=self.review_marked, cursor='hand2'), 'body').pack(side='left', padx=(8, 0))
        self.dict_btn = tk.Button(left_grp, text='✍ 听写', bg=CARD, fg=FG, relief='flat',
                                  cursor='hand2', command=self.toggle_dictation)
        self.reg(self.dict_btn, 'body').pack(side='left', padx=(8, 0))

        # 右侧：词库管理，跟学习按钮分隔开
        right_grp = tk.Frame(bar, bg=BG)
        right_grp.pack(side='right')
        self.reg(tk.Button(right_grp, text='⬆ 导出', bg=CARD, fg=MUTED, relief='flat',
                           command=self.export_words, cursor='hand2'), 'body').pack(side='right')
        self.reg(tk.Button(right_grp, text='📤 导出改动', bg=CARD, fg=MUTED, relief='flat',
                           command=self.export_patch, cursor='hand2'), 'body').pack(side='right', padx=(0, 8))
        self.reg(tk.Button(right_grp, text='⬇ 导入词表', bg=CARD, fg=FG, relief='flat',
                           command=self.import_words, cursor='hand2'), 'body').pack(side='right', padx=(0, 8))
        # 中间一根竖线分隔「学习」和「词库」
        tk.Frame(bar, bg=LINE, width=1).pack(side='right', fill='y', padx=(0, 12))


        # 卡片 = 可滚动容器，字号调多大都不会把内容挤出窗口
        outer = tk.Frame(p, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        outer.pack(fill='both', expand=True, padx=10, pady=(4, 10))

        self._card_canvas = tk.Canvas(outer, bg=CARD, highlightthickness=0, bd=0)
        vbar = tk.Scrollbar(outer, orient='vertical', command=self._card_canvas.yview)
        self._card_canvas.configure(yscrollcommand=vbar.set)
        vbar.pack(side='right', fill='y')
        self._card_canvas.pack(side='left', fill='both', expand=True)

        card = tk.Frame(self._card_canvas, bg=CARD)
        self._card_win = self._card_canvas.create_window((0, 0), window=card, anchor='nw')
        card.bind('<Configure>', lambda e: self._card_canvas.configure(
            scrollregion=self._card_canvas.bbox('all')))
        self._card_canvas.bind('<Configure>', lambda e: self._card_canvas.itemconfig(
            self._card_win, width=max(1, e.width - 2)))
        # 鼠标滚轮滚动卡片
        self._card_canvas.bind_all(
            '<MouseWheel>', lambda e: self._card_canvas.yview_scroll(int(-e.delta / 120), 'units'))

        self.word_lbl = self.reg(tk.Label(card, text='—', bg=CARD, fg=FG), 'word')
        self.word_lbl.pack(pady=(22, 4))

        self.kk_lbl = self.reg(tk.Label(card, text='', bg=CARD, fg=ACC), 'kk')
        self.kk_lbl.pack(pady=(0, 0))

        self.dj_lbl = self.reg(tk.Label(card, text='', bg=CARD, fg=MUTED), 'kkdj')
        self.dj_lbl.pack(pady=(0, 6))

        self.mask_btn = tk.Button(card, text='点击 / 按 Enter 显示释义  ▼', bg=CARD, fg=MUTED,
                                  relief='flat', cursor='hand2', command=self.reveal)
        self.reg(self.mask_btn, 'body').pack(pady=(2, 0))

        self.pos_lbl = self.reg(tk.Label(card, text='', bg=CARD, fg=FG,
                                         wraplength=_wrap(940), justify='center'), 'pos')
        self.pos_lbl.pack(pady=(10, 2))

        self.tip_lbl = self.reg(tk.Label(card, text='', bg=CARD, fg='#bdbdbd',
                                         wraplength=_wrap(940), justify='center'), 'body')
        self.tip_lbl.pack(pady=(8, 2))

        self.ex_lbl = self.reg(tk.Label(card, text='', bg=CARD, fg='#dedede',
                                        wraplength=_wrap(940), justify='center'), 'ex')
        self.ex_lbl.pack(pady=(8, 2))

        self.ex_kk = self.reg(tk.Label(card, text='', bg=CARD, fg=MUTED,
                                       wraplength=_wrap(940), justify='center'), 'exkk')
        self.ex_kk.pack(pady=(2, 6))

        row = tk.Frame(card, bg=CARD)
        row.pack(pady=(8, 12))
        self._btn_row = row
        self.reg(tk.Button(row, text='🔊 读单词', bg=CARD, fg=FG, relief='flat',
                           highlightbackground=LINE, highlightthickness=1, cursor='hand2',
                           command=lambda: self.say(self.cur_word(), False)), 'body'
                 ).pack(side='left', padx=6)
        self.reg(tk.Button(row, text='🐢 慢速单词', bg=CARD, fg=FG, relief='flat',
                           highlightbackground=LINE, highlightthickness=1, cursor='hand2',
                           command=self.say_slow), 'body').pack(side='left', padx=6)
        self.reg(tk.Button(row, text='🔊 读例句', bg=CARD, fg=FG, relief='flat',
                           highlightbackground=LINE, highlightthickness=1, cursor='hand2',
                           command=self.say_example), 'body').pack(side='left', padx=6)
        self.reg(tk.Button(row, text='🐢 慢速例句', bg=CARD, fg=FG, relief='flat',
                           highlightbackground=LINE, highlightthickness=1, cursor='hand2',
                           command=self.say_example_slow), 'body').pack(side='left', padx=6)

        # 词条有问题？点一下记下来（写 data/reports.json，不联网）
        self.report_btn = tk.Button(card, text='⚑ 这个词有错？点这里改', bg=CARD, fg='#8a8a8a',
                                    relief='flat', cursor='hand2', activebackground=CARD,
                                    command=self.report_word)
        self.reg(self.report_btn, 'small').pack(pady=(0, 14))

        # ---- 听写模式：只放音，输入单词 ----
        self.dict_bar = tk.Frame(card, bg=CARD)
        self.dict_tip = self.reg(tk.Label(self.dict_bar, text='听发音，打出单词：', bg=CARD, fg=MUTED), 'body')
        self.dict_tip.pack(side='left', padx=(0, 8))
        self.dict_var = tk.StringVar()
        self.dict_entry = tk.Entry(self.dict_bar, textvariable=self.dict_var,
                                   font=font_entry(), bg='#2f2f2f', fg=FG,
                                   insertbackground=FG, relief='flat', width=22)
        self.dict_entry.pack(side='left', ipady=6, padx=(0, 8))
        self.dict_entry.bind('<Return>', lambda e: self.check_dictation())
        self.reg(tk.Button(self.dict_bar, text='检查', bg=ACC, fg='#111', relief='flat',
                           command=self.check_dictation, cursor='hand2'), 'body').pack(side='left')
        self.dict_result = self.reg(tk.Label(self.dict_bar, text='', bg=CARD, fg=ACC), 'body')
        self.dict_result.pack(side='left', padx=(12, 0))

        self.root.bind('<space>', lambda e: self._key_next(e))
        self.root.bind('<Return>', lambda e: self._key_enter())
        self.root.bind('<Right>', lambda e: self.mark_known())
        self.root.bind('<l>', lambda e: self.say_slow())
        self.root.bind('<L>', lambda e: self.say_slow())
        self.root.bind('<k>', lambda e: self.say_example_slow())
        self.root.bind('<K>', lambda e: self.say_example_slow())

    def _key_next(self, e):
        if isinstance(e.widget, (tk.Entry, tk.Text)):
            return
        self.next_card()

    def _key_enter(self):
        self.reveal()

    @staticmethod
    def stage_of(cat):
        """分类 → 学段：小学 / 初中 / 音标 / 话题"""
        c = cat or ''
        for key in ('小学', '初中', '音标'):
            if c.startswith(key):
                return key
        return '话题'

    def _on_stage_change(self):
        self.cat_var.set('全部')
        self.reload_bank()

    def reload_bank(self):
        # 学段列表
        stages = ['全部']
        for s in ('小学', '初中', '音标', '话题'):
            if any(self.stage_of(w.get('cat', '')) == s for w in self.words):
                stages.append(s)
        self.stage_box['values'] = stages
        if self.stage_var.get() not in stages:
            self.stage_var.set('全部')

        # 当前学段下的分类列表
        stage = self.stage_var.get()
        cats = ['全部'] + sorted({
            w.get('cat', '未分类') for w in self.words
            if stage == '全部' or self.stage_of(w.get('cat', '')) == stage})
        self.cat_box['values'] = cats
        if self.cat_var.get() not in cats:
            self.cat_var.set('全部')

        cat = self.cat_var.get()
        pool = [w for w in self.words
                if (stage == '全部' or self.stage_of(w.get('cat', '')) == stage)
                and (cat == '全部' or w.get('cat') == cat)]
        known = set(self.prog.get('known', []))
        pool = [w for w in pool if w['word'] not in known]
        random.shuffle(pool)
        self.queue, self.idx = pool, 0
        self.show_card()

    def cur_word(self):
        if not self.queue:
            return ''
        return self.queue[self.idx % len(self.queue)]['word']

    def _show_phon(self, kk, dj):
        """按当前音标体系显示：kk / dj / both（默认两个都显示）"""
        mode = PHON[0]
        if mode == 'kk':
            self.kk_lbl.config(text=kk or '')
            self.dj_lbl.pack_forget()
        elif mode == 'dj':
            self.kk_lbl.config(text=dj or '')
            self.dj_lbl.pack_forget()
        else:
            self.kk_lbl.config(text=kk or '')
            if dj and dj != kk:
                self.dj_lbl.config(text='英 ' + dj)
                self.dj_lbl.pack(pady=(0, 6), after=self.kk_lbl)
            else:
                self.dj_lbl.pack_forget()

    def show_card(self):
        if getattr(self, 'report_btn', None) is not None:
            self.report_btn.config(text='⚑ 这个词有错？点这里改', fg='#8a8a8a')
        known = set(self.prog.get('known', []))
        total = len(self.words)
        self.stat.config(text='词库 %d 词   已掌握 %d   剩余 %d'
                              % (total, len(known), total - len(known)))
        if not self.queue:
            self.word_lbl.config(text='词库已清空 🎉')
            self.kk_lbl.config(text='')
            self.dj_lbl.pack_forget()
            self.dict_bar.pack_forget()
            self.pos_lbl.config(text='去「表达 + 写作」继续吧')
            self.tip_lbl.config(text='')
            self.ex_lbl.config(text='')
            self.ex_kk.config(text='')
            self.mask_btn.config(text='')
            return
        w = self.queue[self.idx % len(self.queue)]
        self.revealed = False
        self._show_phon(w.get('kk', ''), w.get('dj', ''))
        if self.dictation:
            # 听写：单词和音标都藏起来，只留输入框
            self.word_lbl.config(text='♪ 听写')
            self.kk_lbl.config(text='')
            self.dj_lbl.pack_forget()
            self.mask_btn.config(text='')
            for lbl in (self.pos_lbl, self.tip_lbl, self.ex_lbl, self.ex_kk):
                lbl.config(text='')
                lbl.pack_forget()
            self.dict_bar.pack(pady=(10, 14), before=self._btn_row)
            self.dict_var.set('')
            self.dict_result.config(text='')
            self.dict_entry.focus_set()
            self.say(self.cur_word(), False)
        else:
            self.dict_bar.pack_forget()
            self.word_lbl.config(text=w['word'])
        for lbl in (self.pos_lbl, self.tip_lbl, self.ex_lbl, self.ex_kk):
            lbl.config(text='')
            lbl.pack_forget()
        if self.dictation:
            self.mask_btn.config(text='')
            self.mask_btn.pack_forget()
        else:
            self.mask_btn.config(text='点击 / 按 Enter 显示释义  ▼')
            self.mask_btn.pack(pady=(2, 0), before=self._btn_row)
        try:
            self._card_canvas.yview_moveto(0)
        except Exception:
            pass

    def toggle_dictation(self):
        """开/关听写模式。开=只放音、打字；关=恢复正常卡片。"""
        self.dictation = not self.dictation
        self.dict_btn.config(bg=ACC if self.dictation else CARD,
                             fg='#111' if self.dictation else FG)
        if self.dictation:
            self.say(self.cur_word(), False)
        self.show_card()

    def check_dictation(self):
        """检查听写答案：对了标绿、错了给正确拼写。"""
        if not self.queue:
            return
        w = self.queue[self.idx % len(self.queue)]
        ans = self.dict_var.get().strip().lower()
        right = str(w.get('word', '')).strip().lower()
        if not ans:
            self.dict_result.config(text='先打点什么')
            return
        if ans == right:
            self.dict_result.config(text='✔ 对了', fg='#7dd97d')
            self.root.after(350, self.next_card)
        else:
            self.dict_result.config(text='✘ 是 ' + w.get('word', ''), fg='#ff8a8a')
            if not self.revealed:
                self.revealed = True

    def reveal(self):
        if not self.queue or self.revealed:
            return
        w = self.queue[self.idx % len(self.queue)]
        self.revealed = True
        self.pos_lbl.config(text=w.get('pos', ''))
        self.tip_lbl.config(text=w.get('tip', ''))
        self.ex_lbl.config(text=w.get('example', '') + '\n' + w.get('example_zh', ''))
        self.ex_kk.config(text=w.get('example_kk', ''))
        self.mask_btn.config(text='')
        # 空文本时 Label 仍占一行高（44~65px）→ 只有有内容才 pack，避免卡片底部一大片空白
        # 必须 before=按钮行：重新 pack 会排到末尾，把按钮行顶到中间
        self.pos_lbl.pack(pady=(10, 2), before=self._btn_row)
        self.tip_lbl.pack(pady=(8, 2), before=self._btn_row)
        self.ex_lbl.pack(pady=(8, 2), before=self._btn_row)
        self.ex_kk.pack(pady=(2, 6), before=self._btn_row)
        try:
            self._card_canvas.yview_moveto(0)
        except Exception:
            pass
        self.say(w['word'], False)

    def say(self, content, slow=False):
        speak_async(content, '-35%' if slow else '+0%')

    def say_slow(self):
        self.say(self.cur_word(), True)

    def say_example(self):
        if self.queue:
            self.say(self.queue[self.idx % len(self.queue)].get('example', ''), False)

    def say_example_slow(self):
        if self.queue:
            self.say(self.queue[self.idx % len(self.queue)].get('example', ''), True)

    def _cur_item(self):
        if not self.queue:
            return None
        return self.queue[self.idx % len(self.queue)]

    def report_word(self):
        """发现词条有错？弹出编辑框，可以直接改中文/音标/例句并存回词库。

        改完写 data/words.json（下次启动还在），同时把词记到 data/reports.json
        当作「有人改过」的线索。
        """
        it = self._cur_item()
        if not it:
            return
        edit_word(self.root, self, it)

    def _after_edit(self, it, changed):
        """编辑框保存后：刷新当前卡片，并把改过的词记一笔。"""
        if not changed:
            return
        it['edited'] = True
        try:
            save_json(WORDS_FILE, self.words)
        except Exception as e:
            messagebox.showerror('保存失败', str(e))
            return
        try:
            reps = load_json(REPORTS_FILE, [])
            if not isinstance(reps, list):
                reps = []
            it['edited'] = True
            if it.get('word') and it['word'] not in reps:
                reps.append(it['word'])
                save_json(REPORTS_FILE, reps)
        except Exception:
            pass
        self.show_card()
        if self.revealed:
            self.reveal()
        self.report_btn.config(text='已保存 ✓ 谢谢纠错', fg=ACC)
        self.root.after(1600, lambda: self.report_btn.config(
            text='⚑ 这个词有错？点这里改', fg='#8a8a8a'))

    def next_card(self):
        if not self.queue:
            return
        self.idx = (self.idx + 1) % len(self.queue)
        self.show_card()
        if self.queue:
            self.say(self.cur_word(), False)

    def mark_known(self):
        if not self.queue:
            return
        w = self.queue[self.idx % len(self.queue)]
        known = self.prog.setdefault('known', [])
        if w['word'] not in known:
            known.append(w['word'])
        import datetime
        d = datetime.date.today().isoformat()
        log = self.prog.setdefault('log', {})
        log[d] = log.get(d, 0) + 1
        save_json(STATE_FILE, self.prog)
        self.queue.pop(self.idx % len(self.queue))
        if self.idx >= len(self.queue):
            self.idx = 0
        self.show_card()
        if self.queue:
            self.say(self.cur_word(), False)

    def review_marked(self):
        known = set(self.prog.get('known', []))
        if not known:
            messagebox.showinfo('复习', '还没有标记为「已掌握」的词。')
            return
        self.prog['known'] = []
        save_json(STATE_FILE, self.prog)
        self.reload_bank()
        messagebox.showinfo('复习', '已把 %d 个掌握的词放回队列重新过一遍。' % len(known))

    # ---- 导入 / 导出词表 ----
    def import_words(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(
            title='选一个词表文件（txt / csv / json 补丁）',
            filetypes=[('词表文件', '*.txt *.csv'), ('改错补丁（json）', '*.json'),
                       ('所有文件', '*.*')])
        if not path:
            return
        # .json = 别人改过词的 patch，走覆盖式合并
        if path.lower().endswith('.json'):
            self.import_patch(path)
            return
        try:
            import importer
            rows = importer.parse_file(path)
        except Exception as e:
            messagebox.showerror('导入失败', '这个文件读不出来：' + NL + str(e))
            return
        if not rows:
            tips = [NL.join([
                '每行放一个词，格式随意：',
                '    apple                只有单词',
                '    apple 苹果            英文 + 中文',
                '    apple,苹果,水果        再加一列分类'])][0]
            messagebox.showwarning('没找到单词', '一行都没解析出单词。' + NL + NL + tips)
            return
        # 音标要联网补，补的时候别让界面僵住
        self.root.config(cursor='watch')
        self.root.update_idletasks()
        try:
            new = importer.build_entries(rows)
        finally:
            self.root.config(cursor='')
        merged, added, updated = importer.merge_into(self.words, new)
        self.words = merged
        save_json(WORDS_FILE, self.words)
        self.reload_bank()
        no_kk = sum(1 for e in new if not e.get('kk'))
        msg = '文件里 %d 个词：新增 %d，补充 %d 条。' % (len(rows), added, updated)
        msg += NL + '现在词库共 %d 词。' % len(self.words)
        if no_kk:
            msg += NL * 2 + '有 %d 个词没查到音标（离线或生造词），可以手动补 data/words.json。' % no_kk
        messagebox.showinfo('导入完成', msg)

    def import_patch(self, path):
        """导入别人做的改错补丁（json）：覆盖式合并进词库。"""
        try:
            import importer
            patch = load_json(path, None)
            if not isinstance(patch, list):
                raise ValueError('这个 json 不是补丁文件（应该是一个词条列表）')
            merged, updated, added = importer.apply_patch(self.words, patch)
        except Exception as e:
            messagebox.showerror('导补丁失败', '这个补丁读不出来：' + NL + str(e))
            return
        self.words = merged
        save_json(WORDS_FILE, self.words)
        self.reload_bank()
        messagebox.showinfo('补丁已合并',
                            '改过 %d 条，新增 %d 条。现在词库共 %d 词。'
                            % (updated, added, len(self.words)))

    def export_words(self):
        from tkinter import filedialog
        if not self.words:
            messagebox.showinfo('导出', '词库是空的，没什么可导出。')
            return
        path = filedialog.asksaveasfilename(
            title='导出成 CSV', defaultextension='.csv',
            initialfile='kk-words.csv',
            filetypes=[('CSV 文件', '*.csv')])
        if not path:
            return
        try:
            import importer
            n = importer.export_csv(self.words, path)
        except Exception as e:
            messagebox.showerror('导出失败', str(e))
            return
        messagebox.showinfo('导出完成', '已导出 %d 个词到：' % n + NL + path)

    def export_patch(self):
        """把改过的词（edited=True）导出成 patch 文件，别人可以合并。"""
        from tkinter import filedialog
        changed = [w for w in self.words if w.get('edited')]
        if not changed:
            messagebox.showinfo('导出改动', '还没有改过任何词。' + NL +
                                '先在上面的卡片底部点「⚑ 这个词有错？点这里改」修改一个。')
            return
        path = filedialog.asksaveasfilename(
            title='导出改过的词（patch）', defaultextension='.json',
            initialfile='kk-patch.json',
            filetypes=[('JSON 补丁', '*.json')])
        if not path:
            return
        data = [{k: w.get(k, '') for k in
                 ('word', 'kk', 'dj', 'pos', 'example', 'example_zh', 'cat')}
                for w in changed]
        try:
            save_json(path, data)
        except Exception as e:
            messagebox.showerror('导出失败', str(e))
            return
        messagebox.showinfo('导出完成', '已导出 %d 个改过的词到：' % len(data) + NL + path +
                            NL * 2 + '把它发给作者，或者自己拿去合并。')

    # ---- Tab2 表达 ----
    def build_write(self, p):
        f = fonts()
        head = tk.Frame(p, bg=BG)
        head.pack(fill='x', padx=12, pady=(14, 6))
        self.reg(tk.Label(head, text='真实口语表达（照着念，不背语法）', bg=BG, fg=FG),
                 'big').pack(side='left')

        body = tk.Frame(p, bg=BG)
        body.pack(fill='both', expand=True, padx=12)

        left = tk.Frame(body, bg=BG)
        left.pack(side='left', fill='y', padx=(0, 14))
        self.reg(tk.Label(left, text='分类', bg=BG, fg=MUTED), 'small').pack(anchor='w')
        self.phrase_cats = tk.Listbox(left, font=f['body'], bg=CARD, fg=FG, width=20,
                                      relief='flat', highlightthickness=0,
                                      selectbackground=ACC, selectforeground='#111',
                                      activestyle='none')
        self.phrase_cats.pack(fill='y', expand=True, pady=6)
        self.phrase_cats.bind('<<ListboxSelect>>', lambda e: self.load_phrases())
        self._font_binds.append((self.phrase_cats, 'body'))

        right = tk.Frame(body, bg=BG)
        right.pack(side='left', fill='both', expand=True)

        # 按钮行必须先 pack（side=bottom），否则 Text 的 expand=True 会把它挤成 1x1
        btnrow = tk.Frame(right, bg=BG)
        btnrow.pack(side='bottom', fill='x', pady=(10, 4))
        self.reg(tk.Button(btnrow, text='🔊 读全部', bg=CARD, fg=FG, relief='flat',
                           cursor='hand2', command=self.read_all_phrases), 'body'
                 ).pack(side='left')
        self.reg(tk.Button(btnrow, text='🔊 读选中的行', bg=CARD, fg=FG, relief='flat',
                           cursor='hand2', command=self.read_selected_phrase), 'body'
                 ).pack(side='left', padx=10)
        self.reg(tk.Label(btnrow, text='选中一行 → 点「读选中的行」', bg=BG, fg=MUTED),
                 'small').pack(side='left', padx=8)

        self.phrase_txt = tk.Text(right, font=f['body'], bg=CARD, fg=FG, relief='flat',
                                  wrap='word', padx=22, pady=18, spacing1=4, spacing3=12,
                                  height=1, width=1,
                                  highlightthickness=1, highlightbackground=LINE)
        self.phrase_txt.pack(side='top', fill='both', expand=True, pady=(0, 10))
        self.phrase_txt.bind('<Key>', lambda e: 'break')
        self._font_binds.append((self.phrase_txt, 'body'))
        for tag, key in [('en', 'en'), ('kk', 'exkk'), ('zh', 'body'), ('form', 'small')]:
            self.phrase_txt.tag_config(tag, foreground=FG if tag == 'en' else
                                       (MUTED if key in ('exkk', 'small') else '#dcdcdc'))
        self.phrase_txt.tag_config('form', foreground=ACC)
        self._tag_binds.append((self.phrase_txt,
                                {'en': 'en', 'kk': 'exkk', 'zh': 'body', 'form': 'small'}))

        self.load_phrase_cats()

    def load_phrase_cats(self):
        cats = []
        for ph in self.phrases:
            c = ph.get('cat', '未分类')
            if c not in cats:
                cats.append(c)
        if not cats:
            cats = ['空']
        self.phrase_cats.delete(0, 'end')
        for c in cats:
            self.phrase_cats.insert('end', c)
        self.phrase_cats.selection_set(0)
        self.load_phrases()

    def cur_phrase_cat(self):
        sel = self.phrase_cats.curselection()
        return self.phrase_cats.get(sel[0]) if sel else None

    def load_phrases(self):
        c = self.cur_phrase_cat()
        t = self.phrase_txt
        t.delete('1.0', 'end')
        if not c:
            return
        for p in [x for x in self.phrases if x.get('cat') == c]:
            t.insert('end', p['en'] + '\n', 'en')
            if p.get('kk'):
                t.insert('end', p['kk'] + '\n', 'kk')
            t.insert('end', p.get('zh', '') + '\n', 'zh')
            if p.get('when'):
                t.insert('end', '  什么时候用：' + p['when'] + '\n', 'kk')
            if p.get('levels'):
                t.insert('end', '  ' + p['levels'] + '\n', 'form')
            t.insert('end', '\n')

    def read_all_phrases(self):
        c = self.cur_phrase_cat()
        if not c:
            return
        items = [p['en'] for p in self.phrases if p.get('cat') == c]
        if items:
            self.say(' . '.join(items))

    def read_selected_phrase(self):
        try:
            ln = self.phrase_txt.index('insert').split('.')[0]
        except Exception:
            return
        self.say(self.phrase_txt.get(ln + '.0', ln + '.end').strip())

    # ---- Tab3 对话 ----
    def build_talk(self, p):
        f = fonts()
        head = tk.Frame(p, bg=BG)
        head.pack(fill='x', padx=12, pady=(14, 8))
        self.reg(tk.Label(head, text='对话扮演（提示卡 + 可以直接说）', bg=BG, fg=FG),
                 'big').pack(side='left')

        self.reg(tk.Label(p, text='挑一个场景 → 看角色台词 → 照着念出声。读完点「读整段对话」练语速。',
                          bg=BG, fg=MUTED, wraplength=_wrap(1100), justify='left'), 'small'
                 ).pack(anchor='w', padx=12, pady=(0, 8))

        self.scene_var = tk.StringVar()
        self.scene_box = ttk.Combobox(p, textvariable=self.scene_var, state='readonly',
                                      font=f['body'], width=52)
        self.scene_box.pack(anchor='w', padx=12, ipady=4)
        self.scene_box.bind('<<ComboboxSelected>>', lambda e: self.load_scene())
        self._font_binds.append((self.scene_box, 'body'))
        self._combo_popdown_fix(self.scene_box)

        # 按钮行先 pack(side=bottom)，否则会被 Text 的 expand 挤成 1x1
        row = tk.Frame(p, bg=BG)
        row.pack(side='bottom', fill='x', padx=12, pady=(8, 6))
        self.reg(tk.Button(row, text='🔊 读整段对话', bg=CARD, fg=FG, relief='flat',
                           cursor='hand2', command=self.read_scene), 'body').pack(side='left')
        self.reg(tk.Button(row, text='🔊 读选中的一句', bg=CARD, fg=FG, relief='flat',
                           cursor='hand2', command=self.read_selected_scene), 'body'
                 ).pack(side='left', padx=10)

        self.scene_txt = tk.Text(p, font=f['body'], bg=CARD, fg=FG, relief='flat',
                                 wrap='word', padx=24, pady=18, spacing1=4, spacing3=12,
                                 height=1, width=1,
                                 highlightthickness=1, highlightbackground=LINE)
        self.scene_txt.pack(side='top', fill='both', expand=True, padx=12, pady=10)
        self.scene_txt.bind('<Key>', lambda e: 'break')
        self._font_binds.append((self.scene_txt, 'body'))
        self.scene_txt.tag_config('who', foreground=ACC)
        self.scene_txt.tag_config('en', foreground=FG)
        self.scene_txt.tag_config('zh', foreground='#dcdcdc')
        self.scene_txt.tag_config('tip', foreground=MUTED)
        self._tag_binds.append((self.scene_txt,
                                {'who': 'who', 'en': 'en', 'zh': 'body', 'tip': 'small'}))

        self.scene_box['values'] = [s['title'] for s in self.scenes]
        if self.scenes:
            self.scene_box.current(0)
            self.load_scene()

    def load_scene(self):
        i = self.scene_box.current()
        if i < 0 or i >= len(self.scenes):
            return
        s = self.scenes[i]
        t = self.scene_txt
        t.delete('1.0', 'end')
        t.insert('end', s.get('setting', '') + '\n\n', 'tip')
        for line in s.get('lines', []):
            t.insert('end', line['who'] + '：\n', 'who')
            t.insert('end', line['en'] + '\n', 'en')
            if line.get('kk'):
                t.insert('end', line['kk'] + '\n', 'tip')
            t.insert('end', line.get('zh', '') + '\n\n', 'zh')
        if s.get('note'):
            t.insert('end', '要点：' + s['note'] + '\n', 'tip')

    def read_scene(self):
        i = self.scene_box.current()
        if i < 0:
            return
        self.say(' . '.join(l['en'] for l in self.scenes[i].get('lines', [])))

    def read_selected_scene(self):
        ln = self.scene_txt.index('insert').split('.')[0]
        self.say(self.scene_txt.get(ln + '.0', ln + '.end').strip())


def main():
    # 必须在 Tk() 之前声明 DPI 感知，否则 150% 缩放下窗口尺寸算不准、右侧被截
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(2)   # 2 = PER_MONITOR_AWARE
    except Exception:
        try:
            from ctypes import windll
            windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == '__main__':
    main()
