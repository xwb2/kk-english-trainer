# KK 音标英语训练台 · 中小学英语单词听写工具（人教版词库）

给**中小学英语老师、家长和中学生、小学生**用的离线背单词工具：单词 → 音标 → 听写 → 发音，一个窗口全包。
内置**人教版小学 8 册 + 初中 5 册（2868 词）**，按「学段 → 册 → 单元」分好，选好单元就能练、能听写。

> 国内教材标 **DJ 音标**（英式），想学美式发音要用 **KK 音标**。这个工具**两个都显示**——教材怎么写、怎么读，一眼对上。不联网也能练。

## ⬇ 直接下载（不会用 git 也能装）

1. 点 **[下载 kk-english-trainer.zip](https://github.com/xwb2/kk-english-trainer/releases/latest)**（Release 页里的 zip 附件）
2. 解压，双击 **`启动.bat`**
3. 还没装 Python？先装 https://www.python.org/downloads/ （安装时勾 **Add Python to PATH**）

> 只用 Python 标准库，**不用 pip install**。Mac / Linux 用 `python app.py`。

---

### 界面

| 练词 + 发音 | 揭示释义 |
|---|---|
| ![练词卡片](docs/screenshot.png) | ![揭示释义](docs/screenshot-revealed.png) |

| **听写** | 表达 + 写作 |
|---|---|
| ![听写](docs/screenshot-dictation.png) | ![表达库](docs/screenshot-write.png) |

| 对话扮演 | |
|---|---|
| ![场景对话](docs/screenshot-talk.png) | |


## 导入自己的词表

「练词」页右上角有 **⬇ 导入词表**。一行一个词，格式随意：

```
apple                只有单词，音标自动补
apple 苹果            英文 + 中文
apple,苹果,水果        英文 + 中文 + 分类
```

逗号、制表符、全角逗号都认；Excel 里选中两列复制出来直接粘进 txt 也行。已有词自动合并（不会重复），中文释义补进去，音标缺失时自动查。**⬆ 导出** 把整个词库导成 CSV，喂 Anki 或背单词 App 用。

> 仓库里已经内置 **2868 个词**（人教版小学+初中全套 + 音素例词 + 话题词），按「学段 → 册 → 单元」分好。也可以导进自己的词表（如外研版、苏教版、机构自编词表）。

## 功能

| 模块 | 做什么 |
|---|---|
| 练词 + 发音 | 逐词卡片：单词 → 音标 → 例句 → 点一下听发音（可慢速） |
| **听写** | 点「✍ 听写」：只放音、不打字看答案，打完自动判对错 |
| **音标切换** | 右上角「音标: 双」在下回循环 **KK（美式）→ DJ（英式）→ 双** |
| 表达 + 写作 | 常用句型/短语，带使用场合说明 |
| 对话扮演 | 5 个真实场景的分角色对话，练开口 |
| 导入自己的词表 | 教材单元词表、老师发的默写表，txt/csv 直接导 |
| 字号调节 | 右上角 `A+` / `A-`，或 `Ctrl+=` / `Ctrl+-` |
| 进度 | 训练进度存 `data/progress.json`，下次接着练 |
| **发现错误就改** | 卡片底下「⚑ 这个词有错？点这里改」→ 弹窗里直接改中文/音标/例句，存回 `data/words.json` |

**词库规模**：**2868 个词**：人教版小学 8 册 + 初中 5 册（按册·单元分好，130+ 个单元）+ 307 个按音素编排的例词 + 57 个话题词；35 条表达、5 组场景对话。全部带中文释义，音标 KK + DJ。

### 中小学怎么用

1. 打开「练词」，**左上角先选学段**：小学 / 初中 / 音标 / 话题；再选册·单元（如「初中 · 七年级上 · U1」）
2. 学生按 `Enter` 先自己回想 → 看释义 → 听发音
3. 要默写就点 **✍ 听写**：只放音，学生打字，自动判对错
4. 音标按教材显示：点右上角切到 **DJ**（英式），和人教版/外研版教材一致
5. 老师/家长也可以把自己的一份词表存成 txt 导进来（见下面）

## 发现词条有错？点卡片底下的「⚑ 这个词有错？点这里改」

词库是靠程序整理的，难免有错（释义取偏、音标漏了、例句不对）。**遇到错就直接改**：

1. 卡片最下面点 **⚑ 这个词有错？点这里改**
2. 弹窗里改「中文释义 / KK 音标 / DJ 音标 / 例句 / 例句中文」任一项
3. 点 **保存修改** → 立刻写回 `data/words.json`，下次打开还在

改过的词会同时记到 `data/reports.json`（一行一个词），方便你回看自己改过什么。

### 把你的修改发给别人（或不影响原本词库地分享）

- **📤 导出改动**（右上角，在「⬆ 导出」旁边）：把**你改过的词**导成一个 `kk-patch.json`
- 别人拿到这个文件后，点 **⬇ 导入词表** → 选这个 json → 自动合并进他的词库（**覆盖**原值）
- 也可以把它贴到 GitHub issue，让作者改进内置词库

补丁文件长这样（就是一个词条列表，字段同 `data/words.json`）：

```json
[{"word": "however", "kk": "haʊˈɛvɚ", "dj": "haʊˈevə", "pos": "adv. 然而、不过", ...}]
```

![改词弹窗](docs/screenshot-edit.png)

## 安装 & 运行

```bash
pip install -r requirements.txt
python app.py
```

Windows 直接双击 `启动.bat`。需要 Python 3.9+（自带 tkinter）。

- **Windows**：发音走系统 MCI，无需额外依赖；`ffmpeg` 可选（慢速播放用），可用环境变量 `FFMPEG` 指定
- **Linux**：需要 `mpv` 或 `ffplay` 播放音频；`sudo apt install python3-tk`
- **macOS**：用系统 `afplay`

## 目录结构

```
app.py           主界面（Tkinter，3 个标签页）
kk.py            KK 音标转换 + 查询 + 发音
importer.py      导入词表 / 导出 CSV / 合并改错补丁
data/words.json        单词库（2868 词）
data/phrases.json      表达库
data/scenes.json       场景对话库
docs/            界面截图
tools/           构建词库用的脚本（普通使用不需要，见下）
requirements.txt
```

### tools/ —— 只是构建过程，不影响使用

```
tools/build_data.py           词库骨架（数据源/模板）
tools/build_phoneme_words.py  按音素补例词
tools/build_pep_words.py      人教版小学-初中词库导入
tools/fill_kk.py              批量补音标
tools/fill_kk_all.py          批量补 KK 音标
tools/fill_zh.py              批量补中文释义
tools/rebuild_zh.py           用有道词典重建全部释义
tools/fix_zh.py               人工释义修正表（800+ 条，教材常用义）
```

在项目根目录跑：`python tools/fix_zh.py`。**`tools/fix_zh.py` 里那张修正表是词库质量的底账**——
每次发现新的错误释义，就往表里加一条，下次重建词库不会被覆盖掉。

## 数据与缓存

- 词库是纯 JSON，**改词库不用改代码**，直接编辑 `data/*.json`
- 查询缓存 `cache.json`、发音缓存 `voice_cache/`、个人进度 `data/progress.json` 都**不入库**，首次运行自动生成
- 音标/发音依赖在线词典与 TTS 接口；断网时用本地缓存，新词查不到
- `tools/build_data.py` 重建词库需要额外安装 `eng_to_ipa`

## 数据来源与版权

- **词表**：人教版小学 8 册 + 初中 5 册，来自社区整理的人教词表（[cyforkk/pep-english-words](https://github.com/cyforkk/pep-english-words)，MIT 代码 + 社区整理的词表数据）。
  教材与词表版权归**人民教育出版社**等权利人；本工具只是整理成 JSON 方便练习，**不是官方授权词库**。
- **中文释义**：由开源词典接口整理，再经人工修正表（`tools/fix_zh.py`，800+ 条）校对。
- **音标**：KK / DJ 双音标由词典接口生成（`tools/fill_kk_all.py`）。
- **音素例词 / 话题词**：本项目自编。
- **代码**：MIT（见 `LICENSE`），可自由使用、修改、再分发。

> 词表数据**仅供学习使用**；要商用或大量再分发，请自行评估与人教社等权利人的合规问题。

## 许可

MIT
