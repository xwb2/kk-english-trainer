# KK 音标英语训练台

本地离线的 **KK 音标**（台湾美语教材体系）英语学习小工具：查词、音标、例句、场景对话、发音播放。不联网、不烧 AI 额度。

大陆英语课本用 DJ 音标，但想学美式发音绕不开 KK。这个工具把 KK 音标、单词例句、场景对话放在一个 Tk 窗口里，点一下就能听。

## 特点

- **KK 音标**：有道美音 IPA 自动转 KK（规则在 `kk.py` 里），带重音标记
- **离线**：词库、音标缓存都在本地，不依赖网络和 API
- **场景对话**：按"会议茶歇 / 打电话"等真实场景组织句子
- **字号可调**：右上角 A+ / A-，或 `Ctrl+=` / `Ctrl+-`
- **出题 & 复习**：训练模式逐词过，进度存 `data/progress.json`

## 安装说明

```bash
pip install -r requirements.txt
python app.py
```

- **Windows**：用系统自带 MCI 播放发音，无需额外依赖；`ffmpeg` 可选（用于慢速播放，会自动 `shutil.which('ffmpeg')` 查找，也可用环境变量 `FFMPEG` 指定）
- **Linux**：需要 `mpv` 或 `ffplay` 播放音频，安装 `tkinter`（Ubuntu: `sudo apt install python3-tk`）
- **macOS**：用系统 `afplay`，开箱可用

`requirements.txt` 只列标准库之外的硬依赖；`build_data.py` 额外需要 `eng_to_ipa`。

## 运行

需要 Python 3.9+（自带 tkinter）。

```bash
python app.py
```

Windows 双击 `启动.bat` 也可以。

## 文件

| 文件 | 作用 |
|---|---|
| `app.py` | 主界面（Tkinter） |
| `kk.py` | KK 音标转换 + 查询（有道 IPA → KK） |
| `build_data.py` | 重建词库，需要 `eng_to_ipa`（pip install eng-to-ipa） |
| `fill_kk.py` | 给词库批量补音标 |
| `data/words.json` | 单词库（含 KK、中文、例句） |
| `data/phrases.json` | 短语库 |
| `data/scenes.json` | 场景对话库 |
（`cache.json` 是本地查询缓存，不随仓库分发，首次运行会自动生成）

## 已知限制

- 依赖 `kk.py` 的有道接口转 KK，断网时用本地缓存 `cache.json`，新词会查不到
- `build_data.py` 需要额外装 `eng_to_ipa`
- Tk 界面在 Windows 上最佳；Linux 需装 tk

## 许可

MIT
