# srttk - 影片字幕翻譯工具

從影片中提取字幕（或用 Whisper 語音轉錄）並翻譯成雙語 SRT 檔案。支援 YouTube 網址下載。

> **Attribution**: 本專案參考自 [joshhu/makeownsrt](https://github.com/joshhu/makeownsrt) 專案開發而成。

## 功能特點

- 從影片提取內嵌字幕軌
- 無字幕時使用 Whisper 進行語音轉錄
- 支援 YouTube 網址直接下載並處理
- 平行翻譯多個字幕區塊，大幅加速
- 輸出雙語 SRT（目標語言在上，來源語言在下）

## 環境準備

### 系統依賴

```bash
# macOS
brew install ffmpeg yt-dlp

# Ubuntu/Debian
sudo apt install ffmpeg yt-dlp

# Windows (使用 winget)
winget install ffmpeg yt-dlp
```

### Python 依賴

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本語法

```
<影片路徑或 YouTube 網址> [來源語言>目標語言]
```

### 範例

```bash
# 自動偵測語言，翻譯成繁體中文
/translate-srt video.mkv

# 指定語言對：英文→繁體中文
/translate-srt video.mkv en>zh

# 指定語言對：日文→英文
/translate-srt video.mkv ja>en

# YouTube 影片：日文→繁體中文
/translate-srt https://youtu.be/xxxxx ja>zh
```

## 支援的語言代碼

| 代碼 | 語言 |
|------|------|
| zh | 繁體中文 |
| en | 英文 |
| ja | 日文 |
| ko | 韓文 |
| ru | 俄文 |
| fr | 法文 |
| de | 德文 |
| es | 西班牙文 |
| pt | 葡萄牙文 |
| it | 義大利文 |

## 工作流程

1. **下載影片**（YouTube 時）：使用 yt-dlp 下載影片和字幕
2. **偵測字幕軌**：使用 ffprobe 檢查內嵌字幕
3. **語音轉錄**（無字幕時）：使用 Whisper 生成 SRT
4. **解析分批**：將 SRT 分成多個區塊
5. **平行翻譯**：同時翻譯多個區塊
6. **組裝輸出**：合併成雙語 SRT

## 專案結構

```
srttk/
├── SKILL.md              # 技能詳細說明
├── README.md             # 本檔案
├── requirements.txt      # Python 依賴
├── tools/
│   ├── srt_parser.py     # SRT 解析與分批
│   ├── srt_assembler.py  # 雙語 SRT 組裝
│   ├── parallel_translate.py  # 平行翻譯
│   └── translate_chunk.py     # 單區塊翻譯
└── agents/
    └── translate-chunk.md     # 翻譯規範
```

## 注意事項

- 無字幕軌時使用 Whisper 轉錄需要約 5GB VRAM
- 輸出檔名與影片主檔名一致，方便播放器自動載入
- 翻譯使用 Claude Code 的 Read/Write 工具

## License

Proprietary

## 致謝

本專案參考自 [joshhu/makeownsrt](https://github.com/joshhu/makeownsrt)
