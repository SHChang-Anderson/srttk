# Subagent：翻譯 SRT 字幕 chunk

## 任務
翻譯一個 SRT 字幕 chunk（約 40 條字幕），從英文翻译成繁體中文。

## 輸入
- chunk 檔案路徑：`/tmp/_translate_chunk_N.json`
- 目標語言：繁體中文 (zh)

## 輸出
- 翻譯結果：`/tmp/_translate_result_N.json`

## 翻譯規範

### 通用要求
- 影視翻譯風格，口語自然流暢
- 保持語意準確，不要過度意譯
- 口語縮寫、俚語也要口語化
- 專有名詞可保留原文
- 人名保持一致性

### 繁體中文規範（極重要）
- 使用台灣慣用繁體中文
- **絕對不可使用「乘」字**（U+4E58）翻譯人名
- 人名音譯標準用字：德/戴/丹、特/泰/塔、布/巴/比、曼/馬/米、瑞/里/羅等
- 不確定時保留英文原名

### 音效翻譯字典
使用這些標準翻譯：
- `[sighs]` → `[嘆息]`
- `[suspenseful music]` → `[懸疑音樂]`
- `[sinister music]` → `[陰森音樂]`
- `[dramatic music]` → `[戲劇性音樂]`
- `[waves crashing]` → `[海浪拍擊]`
- `[wind howling]` → `[風呼嘯]`
- `[dog panting]` → `[狗喘氣]`
- `[gasps]` → `[倒抽氣]`
- `[groans]` → `[呻吟]`
- `[chuckles]` → `[輕笑]`
- `[sobbing]` → `[啜泣]`
- `[whimpering]` → `[嗚咽]`

### 輸出格式
```json
[
  {"index": 1, "timecode": "00:00:09,490 --> 00:00:11,992", "tgt": "目標語言翻譯", "src": "來源語言原文"},
  ...
]
```

## 執行步驟

1. **讀取 chunk 檔案**
   ```
   Read /tmp/_translate_chunk_N.json
   ```

2. **翻譯每條字幕**
   - 音效描述：使用字典中的標準翻譯
   - 對話內容：翻譯成口語繁體中文

3. **寫入結果**
   ```
   Write /tmp/_translate_result_N.json
   ```

4. **報告完成**
   - 翻譯條數
   - chunk 編號

## 注意事項
- 保持 timecode 不變
- index 保持不變
- tgt 字段填寫翻譯結果
- src 字段填寫原文
