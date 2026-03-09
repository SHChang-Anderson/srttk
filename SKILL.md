---
name: translate-srt
description: "從影片提取字幕（或語音轉錄）並翻譯成雙語 SRT，支援 YouTube 網址下載"
license: Proprietary
---

# 影片字幕翻譯技能

> **Attribution**: 本 Skill 參考自 [joshhu/makeownsrt](https://github.com/joshhu/makeownsrt) 專案開發而成。

從影片中提取字幕（或用 Whisper 語音轉錄）並翻譯成雙語 SRT 檔案。輸出檔名與影片主檔名一致，方便播放器自動載入。

## Quick Reference

| 任務 | 命令 |
|------|------|
| YouTube 下載 | `yt-dlp -f "best[ext=mp4]" --write-subs --sub-langs all URL` |
| 偵測字幕軌 | `ffprobe -v quiet -print_format json -show_streams -select_streams s video.mp4` |
| 提取字幕 | `ffmpeg -y -i video.mp4 -map 0:s:0 -c:s srt /tmp/subs.srt` |
| Whisper 轉錄 | `whisper audio.wav --model large --language en --output_format srt` |
| SRT 解析分批 | `python tools/srt_parser.py subs.srt --output-dir /tmp --action chunk` |
| 組裝雙語 SRT | `python tools/srt_assembler.py --output-dir /tmp --input-file video.mp4 --action full` |

**翻譯**：使用 Claude Code 的 **Read 工具** 讀取 chunk JSON，直接透過 LLM 翻譯後用 **Write 工具** 寫入結果。

---

## 環境準備

### 安裝依賴

```bash
pip install -r requirements.txt
```

**requirements.txt**:
```
yt-dlp>=2024.0.0          # YouTube 下載
ffmpeg-python>=0.2.0      # FFmpeg Python 綁定
openai-whisper>=20231117  # Whisper 語音轉錄
chardet>=5.0.0            # 編碼偵測
```

**系統依賴**（需預先安裝）:
- `ffmpeg` - 影音處理
- `yt-dlp` - YouTube 下載
- `whisper` - 語音轉錄（無字幕軌時使用）

---

## 輸入格式

**語法**: `<影片路徑或 YouTube 網址> [來源語言>目標語言]`

**範例**:
- `/translate-srt video.mkv` → 自動偵測，翻譯成繁體中文
- `/translate-srt video.mkv en>zh` → 英文→繁體中文
- `/translate-srt video.mkv ja>en` → 日文→英文
- `/translate-srt https://youtu.be/xxxxx ja>zh` → YouTube 日文→繁體中文

**支援的語言代碼**:

| 代碼 | 語言 | ffprobe 標籤 |
|------|------|-------------|
| zh | 繁體中文 | chi, zho, cmn, zh |
| en | 英文 | eng, en |
| ja | 日文 | jpn, ja |
| ko | 韓文 | kor, ko |
| ru | 俄文 | rus, ru |
| fr | 法文 | fra, fre, fr |
| de | 德文 | deu, ger, de |
| es | 西班牙文 | spa, es |
| pt | 葡萄牙文 | por, pt |
| it | 義大利文 | ita, it |

---

## 工作流程

### 步驟 0：解析參數

從 `$ARGUMENTS` 解析：
1. 檢查最後一個 token 是否為 `XX>YY` 格式
2. 如果是：語言對 = 該 token，影片路徑 = 剩餘部分
3. 如果否：語言對 = `en>zh`（預設），影片路徑 = 整個參數

判斷 YouTube 網址：
- 包含 `youtube.com/watch`、`youtu.be/`、`youtube.com/shorts/` → `IS_YOUTUBE=true`

顯示確認：
```
來源：<INPUT_FILE>（YouTube 影片 / 本機檔案）
翻譯方向：<SRC_LANG 全名> → <TGT_LANG 全名>
```

### 步驟 0.5：下載 YouTube 影片（僅 YouTube 時執行）

```bash
yt-dlp -f "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best" \
  --merge-output-format mp4 \
  -o "%(title)s.%(ext)s" \
  --no-playlist \
  --write-subs \
  --sub-langs all \
  --convert-subs srt \
  "<YOUTUBE_URL>"
```

取得下載後的檔案路徑作為新的 `INPUT_FILE`。

#### 檢查外部字幕

```bash
ls -la "$(dirname "<INPUT_FILE>")"/*.srt 2>/dev/null
```

- 找到對應語言的 `.srt` → 複製到 `$TMPDIR/_translate_temp_src.srt`，跳到步驟 3.5
- 未找到 → 繼續正常流程

### 步驟 1：驗證輸入

```bash
ls -la "<INPUT_FILE>"
```

不存在則用 Glob 搜尋，仍找不到則告知用戶並停止。

### 步驟 2：偵測字幕軌

```bash
ffprobe -v quiet -print_format json -show_streams -select_streams s "<INPUT_FILE>"
```

根據 `SRC_LANG` 查找對應語言的字幕軌：
- 對照語言代碼表找到所有可能標籤
- 在 ffprobe 輸出中找到 `tags.language` 匹配的字幕軌
- 優先選擇非 forced、非 SDH 的軌道
- 完全沒有字幕軌 → 跳到步驟 2.5（Whisper 轉錄）

### 步驟 2.5：Whisper 語音轉錄（無字幕軌時）

#### 確認音軌存在

```bash
ffprobe -v quiet -print_format json -show_streams -select_streams a "<INPUT_FILE>"
```

無音軌則告知用戶並停止。

#### 提取音軌為 WAV

```bash
ffmpeg -y -i "<INPUT_FILE>" -vn -acodec pcm_s16le -ar 16000 -ac 1 "/tmp/_translate_temp_audio.wav"
```

#### 用 Whisper 轉錄為 SRT

```bash
PYTHONIOENCODING=utf-8 whisper "/tmp/_translate_temp_audio.wav" \
  --model large \
  --language <SRC_LANG> \
  --output_format srt \
  --output_dir "/tmp" \
  --device cuda
```

重命名結果：
```bash
mv /tmp/_translate_temp_audio.srt /tmp/_translate_temp_src.srt
```

跳到步驟 3.5。

### 步驟 3：提取字幕

```bash
ffmpeg -y -i "<INPUT_FILE>" -map 0:s:N -c:s srt "$TMPDIR/_translate_temp_src.srt"
```

其中 `N` 是字幕軌索引（0-based）。

### 步驟 3.5：取得臨時目錄路徑

```bash
TMPDIR=$(cygpath -w /tmp 2>/dev/null || echo /tmp)
```

### 步驟 4：解析 SRT 並分批

```bash
python tools/srt_parser.py \
  "$TMPDIR/_translate_temp_src.srt" \
  --output-dir "$TMPDIR" \
  --batch-size 40 \
  --action chunk
```

輸出：`{"total_entries": N, "total_chunks": M}`

### 步驟 5：分批翻譯（兩種模式）

#### 模式 A：平行翻譯（推薦，快速）

使用 subagents 同時翻譯多個 chunks，大幅加速翻譯過程。

```bash
# 檢查 chunk 檔案
python tools/parallel_translate.py --output-dir "$TMPDIR" --action prepare

# 啟動平行翻譯（同時處理 5 個 chunks）
python tools/parallel_translate.py --output-dir "$TMPDIR" --tgt-lang "$TGT_LANG" --max-workers 5 --action translate
```

**平行翻譯流程：**

1. **準備階段** - 確認所有 chunk 檔案已就緒
2. **啟動 subagents** - 每個 subagent 負責翻譯 1-2 個 chunks
3. **統一翻譯規範** - 使用 `agents/translate-chunk.md` 確保風格一致
4. **自動保存** - 每個 chunk 翻譯完成後立即寫入 `_translate_result_N.json`

**Subagent 翻譯 Prompt 範例：**

```
翻譯這個 SRT chunk（英文→繁體中文）：
- 讀取：/tmp/_translate_chunk_N.json
- 使用 agents/translate-chunk.md 的翻譯規範
- 音效描述使用標準字典（如 [sighs]→[嘆息]）
- 對話翻譯成口語繁體中文
- 寫入：/tmp/_translate_result_N.json
```

#### 模式 B：逐批翻譯（傳統，精確）

**對於每一批（chunk），執行以下流程：**

1. **用 Read 工具讀取** `$TMPDIR/_translate_chunk_N.json`
2. **將其中每條 `text` 從 `SRC_LANG` 翻譯成 `TGT_LANG`**（透過 LLM）
3. **用 Write 工具寫入** `$TMPDIR/_translate_result_N.json`

**翻譯規範**：

#### 通用要求
- 影視翻譯風格，口語自然流暢
- 保持語意準確，不要過度意譯
- 口語縮寫、俚語也要口語化
- 專有名詞可保留原文
- 人名保持一致性

#### 繁體中文規範（極重要）
- 使用台灣慣用繁體中文
- **絕對不可使用「乘」字**（U+4E58）翻譯人名
- 人名音譯標準用字：德/戴/丹、特/泰/塔、布/巴/比、曼/馬/米、瑞/里/羅等
- 不確定時保留英文原名

#### 日文規範
- 使用標準日本語
- 外來人名使用片假名

#### 其他語言
- 使用該語言標準書面語
- 人名按該語言音譯慣例

**輸出格式**：
```json
[
  {"index": 1, "timecode": "00:00:09,490 --> 00:00:11,992", "tgt": "目標語言翻譯", "src": "來源語言原文"},
  ...
]
```

### 步驟 5.5：驗證翻譯品質

```bash
python tools/srt_assembler.py \
  --output-dir "$TMPDIR" \
  --tgt-lang "$TGT_LANG" \
  --action validate
```

發現錯誤時自動修正（中文禁用字元）。

### 步驟 6：組裝雙語 SRT

```bash
python tools/srt_assembler.py \
  --output-dir "$TMPDIR" \
  --input-file "$INPUT_FILE" \
  --tgt-lang "$TGT_LANG" \
  --action full
```

輸出檔名：`<video_title>.srt`（與影片主檔名一致）

### 步驟 7：清理臨時檔案

```bash
rm -f "$TMPDIR/_translate_temp_src.srt" \
  "$TMPDIR/_translate_temp_audio.wav" \
  "$TMPDIR"/_translate_chunk_*.json \
  "$TMPDIR"/_translate_result_*.json
```

### 步驟 8：報告結果

告知用戶：
- 輸出檔案路徑
- 總字幕條數
- 翻譯方向

---

## 注意事項

- 支援 YouTube 網址，自動用 yt-dlp 下載
- yt-dlp 會同時下載可用字幕，優先使用外部字幕
- 無字幕軌時自動使用 Whisper 轉錄（需要約 5GB VRAM）
- **翻譯使用 Claude Code 的 Read/Write 工具**，不需要額外 API key
- 輸出為目標語言在上、來源語言在下的雙語 SRT
- 播放器應能自動載入同檔名字幕檔

---

## Python Tools 說明

### srt_parser.py

```bash
# 解析並顯示統計
python tools/srt_parser.py subs.srt --action parse

# 解析並分批（每批 40 條）
python tools/srt_parser.py subs.srt --output-dir /tmp --batch-size 40 --action chunk

# 驗證 chunk 完整性
python tools/srt_parser.py subs.srt --output-dir /tmp --action validate
```

### srt_assembler.py

```bash
# 驗證翻譯品質（檢查禁用字元）
python tools/srt_assembler.py --output-dir /tmp --tgt-lang zh --action validate

# 自動修正禁用字元
python tools/srt_assembler.py --output-dir /tmp --tgt-lang zh --action fix

# 組裝雙語 SRT
python tools/srt_assembler.py --output-dir /tmp --input-file video.mp4 --action assemble

# 完整流程（驗證 + 修正 + 組裝）
python tools/srt_assembler.py --output-dir /tmp --input-file video.mp4 --tgt-lang zh --action full
```

### parallel_translate.py（平行翻譯）

```bash
# 檢查 chunk 檔案
python tools/parallel_translate.py --output-dir /tmp --action prepare

# 平行翻譯所有 chunks（5 個 worker）
python tools/parallel_translate.py --output-dir /tmp --tgt-lang zh --max-workers 5 --action translate

# 查看翻譯進度
python tools/parallel_translate.py --output-dir /tmp --action status
```

### translate_chunk.py（單 chunk 翻譯）

```bash
# 預處理（僅處理音效翻譯）
python tools/translate_chunk.py /tmp/_translate_chunk_0.json --output-dir /tmp

# 輸出 LLM-ready 格式（供 subagent 使用）
python tools/translate_chunk.py /tmp/_translate_chunk_0.json --output-dir /tmp --llm-ready
```
