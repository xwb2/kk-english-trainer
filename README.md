# KK 音标英语训练台

离线优先的 **KK 音标**英语训练小工具：查词、音标、例句、场景对话、发音播放，一个 Tk 窗口全包。

> 英语教材多标 DJ 音标，但想学美式发音绕不开 **KK**。这个工具把 KK 音标、词库、场景对话放在本地，不联网也能练。

---

### 界面

| 练词 + 发音 | 揭示释义 |
|---|---|
| ![练词卡片](docs/screenshot.png) | ![揭示释义](docs/screenshot-revealed.png) |

| 表达 + 写作 | 对话扮演 |
|---|---|
| ![表达库](docs/screenshot-write.png) | ![场景对话](docs/screenshot-talk.png) |


## 导入自己的词表

「练词」页右上角有 **⬇ 导入词表**。一行一个词，格式随意：

```
apple                只有单词，音标自动补
apple 苹果            英文 + 中文
apple,苹果,水果        英文 + 中文 + 分类
```

逗号、制表符、全角逗号都认；Excel 里选中两列复制出来直接粘进 txt 也行。已有词自动合并（不会重复），中文释义补进去，音标缺失时自动查。**⬆ 导出** 把整个词库导成 CSV，喂 Anki 或背单词 App 用。

> 仓库里的 `data/words.json` 只有 57 个核心词，**它是个示例 + 起点**，不是词典。真正的用法是你把自己的生词表导进来。

## 功能

| 模块 | 做什么 |
|---|---|
| 练词 + 发音 | 逐词卡片：单词 → KK 音标 → 例句 → 点一下听发音（可慢速） |
| 表达 + 写作 | 常用句型/短语，带使用场合说明 |
| 对话扮演 | 5 个真实场景的分角色对话，练开口 |
| 字号调节 | 右上角 `A+` / `A-`，或 `Ctrl+=` / `Ctrl+-` |
| 进度 | 训练进度存 `data/progress.json`，下次接着练 |

**词库规模**：57 个核心词（6 个主题）、35 条表达、5 组场景对话。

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
build_data.py    词库构建脚本（数据源/模板）
fill_kk.py       批量补音标
data/words.json        单词库
data/phrases.json      表达库
data/scenes.json       场景对话库
requirements.txt
```

## 数据与缓存

- 词库是纯 JSON，**改词库不用改代码**，直接编辑 `data/*.json`
- 查询缓存 `cache.json`、发音缓存 `voice_cache/`、个人进度 `data/progress.json` 都**不入库**，首次运行自动生成
- 音标/发音依赖在线词典与 TTS 接口；断网时用本地缓存，新词查不到
- `build_data.py` 重建词库需要额外安装 `eng_to_ipa`

## 许可

MIT
