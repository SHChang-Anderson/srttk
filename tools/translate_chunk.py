#!/usr/bin/env python3
"""
translate_chunk.py - 翻譯單個 SRT chunk
供 subagent 使用，接收 chunk 路徑和語言對，輸出翻譯結果
"""

import json
import sys
from pathlib import Path

# 常用音效翻譯字典
SFX_TRANSLATIONS = {
    "[sighs]": "[嘆息]",
    "[suspenseful music]": "[懸疑音樂]",
    "[sinister music]": "[陰森音樂]",
    "[dramatic music]": "[戲劇性音樂]",
    "[waves crashing]": "[海浪拍擊]",
    "[waves lapping]": "[海浪輕拍]",
    "[sea roaring]": "[海浪呼嘯]",
    "[wind blowing]": "[風吹]",
    "[wind whistling]": "[風呼嘯]",
    "[wind howling]": "[風呼嘯]",
    "[thunder cracks]": "[雷聲]",
    "[dog panting]": "[狗喘氣]",
    "[dog whining]": "[狗嗚咽]",
    "[dog barking]": "[狗吠]",
    "[glass clinks]": "[玻璃碰撞聲]",
    "[door slams]": "[門重擊聲]",
    "[knocking on door]": "[敲門聲]",
    "[cork pops]": "[軟木塞爆開]",
    "[liquid pouring]": "[液體傾倒]",
    "[splashing]": "[潑水聲]",
    "[gasps]": "[倒抽氣]",
    "[groans]": "[呻吟]",
    "[grunts]": "[咕噥]",
    "[coughs]": "[咳嗽]",
    "[sobbing]": "[啜泣]",
    "[melancholic music]": "[憂鬱音樂]",
    "[eerie music]": "[怪異音樂]",
    "[dark music]": "[黑暗音樂]",
    "[tense music]": "[緊張音樂]",
    "[poignant music]": "[感傷音樂]",
    "[high-tempo music]": "[快節奏音樂]",
    "[music fades in]": "[音樂漸起]",
    "[music continues]": "[音樂持續]",
    "[music intensifies]": "[音樂增強]",
    "[radio playing]": "[收音機播放]",
    "[boat horn]": "[船笛聲]",
    "[kettle whistling]": "[水壺鳴叫]",
    "[bed creaking]": "[床吱嘎聲]",
    "[drawer opens]": "[抽屜打開]",
    "[water dripping]": "[滴水聲]",
    "[breathing hard]": "[急促呼吸]",
    "[sniffs]": "[抽鼻子]",
    "[screams]": "[尖叫]",
    "[whimpering]": "[嗚咽]",
    "[chuckles]": "[輕笑]",
    "[scoffs]": "[嗤笑]",
    "[slam]": "[重擊聲]",
    "[clanking]": "[咔噠聲]",
    "[clattering]": "[咔噠聲]",
}

def translate_line(text: str, src_lang: str = "en", tgt_lang: str = "zh") -> str:
    """
    翻譯單行文字
    優先使用 SFX 字典，對話需要 LLM 處理
    """
    # 檢查是否為音效描述
    if text.startswith("[") and text.endswith("]"):
        return SFX_TRANSLATIONS.get(text, text)
    return text  # 對話保留原樣，由 LLM 處理

def load_chunk(chunk_path: str) -> list:
    """載入 chunk JSON"""
    with open(chunk_path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_result(result: list, output_path: str) -> None:
    """保存翻譯結果"""
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="翻譯 SRT chunk")
    parser.add_argument("chunk_path", help="輸入 chunk JSON 路徑")
    parser.add_argument("--output-dir", default="/tmp", help="輸出目錄")
    parser.add_argument("--src-lang", default="en", help="來源語言")
    parser.add_argument("--tgt-lang", default="zh", help="目標語言")
    parser.add_argument("--llm-ready", action="store_true", help="僅輸出待翻譯內容供 LLM 處理")

    args = parser.parse_args()

    # 載入 chunk
    chunk_data = load_chunk(args.chunk_path)

    if args.llm_ready:
        # 輸出格式化的 JSON 供 LLM 翻譯
        output = []
        for entry in chunk_data:
            output.append({
                "index": entry["index"],
                "timecode": entry["timecode"],
                "src": entry["text"],
                "tgt": None  # 留空給 LLM 填充
            })
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        # 僅處理音效翻譯（預熱）
        result = []
        for entry in chunk_data:
            src_text = entry["text"]
            tgt_text = translate_line(src_text, args.src_lang, args.tgt_lang)
            result.append({
                "index": entry["index"],
                "timecode": entry["timecode"],
                "src": src_text,
                "tgt": tgt_text
            })

        # 保存結果
        chunk_num = Path(args.chunk_path).stem.replace("_translate_chunk_", "")
        output_path = Path(args.output_dir) / f"_translate_result_{chunk_num}.json"
        save_result(result, str(output_path))
        print(f"已翻譯 {len(result)} 條至 {output_path}")

if __name__ == "__main__":
    main()
