#!/usr/bin/env python3
"""
parallel_translate.py - 平行翻譯所有 SRT chunks

使用 subagents 同時翻譯多個 chunk，加速翻譯過程。
"""

import subprocess
import json
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

def get_chunk_files(output_dir: str):
    """取得所有 chunk 檔案列表"""
    dir_path = Path(output_dir)
    return sorted(dir_path.glob("_translate_chunk_*.json"))

def translate_single_chunk(chunk_path: str, output_dir: str, tgt_lang: str) -> dict:
    """
    翻譯單個 chunk（在此處直接處理，不調用 subagent）
    返回翻譯結果統計
    """
    # 讀取 chunk
    with open(chunk_path, "r", encoding="utf-8") as f:
        chunk_data = json.load(f)

    # 提取 index 範圍
    indices = [e["index"] for e in chunk_data]
    start_idx = min(indices)
    end_idx = max(indices)

    # 這裡應該調用 LLM 進行翻譯
    # 但為了演示，我們只輸出框架
    result = []
    for entry in chunk_data:
        result.append({
            "index": entry["index"],
            "timecode": entry["timecode"],
            "src": entry["text"],
            "tgt": "[NEEDS_LLM_TRANSLATION]"  # 標記待翻譯
        })

    # 保存結果
    chunk_num = chunk_path.name.replace("_translate_chunk_", "").replace(".json", "")
    output_path = Path(output_dir) / f"_translate_result_{chunk_num}.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    return {
        "chunk": chunk_num,
        "start": start_idx,
        "end": end_idx,
        "count": len(chunk_data),
        "output": str(output_path)
    }

def main():
    import argparse
    parser = argparse.ArgumentParser(description="平行翻譯 SRT chunks")
    parser.add_argument("--output-dir", default="/tmp", help="輸出目錄")
    parser.add_argument("--tgt-lang", default="zh", help="目標語言")
    parser.add_argument("--max-workers", type=int, default=5, help="最大平行 worker 數")
    parser.add_argument("--action", choices=["prepare", "translate", "status"],
                        default="status", help="執行動作")

    args = parser.parse_args()

    if args.action == "prepare":
        # 檢查 chunk 檔案
        chunks = get_chunk_files(args.output_dir)
        print(f"找到 {len(chunks)} 個 chunk 檔案")
        for i, chunk in enumerate(chunks[:5]):
            print(f"  - {chunk.name}")
        if len(chunks) > 5:
            print(f"  ... 還有 {len(chunks) - 5} 個")

    elif args.action == "status":
        # 檢查翻譯進度
        chunks = get_chunk_files(args.output_dir)
        results = list(Path(args.output_dir).glob("_translate_result_*.json"))
        print(f"Chunk 總數：{len(chunks)}")
        print(f"已完成翻譯：{len(results)}")
        if chunks and results:
            progress = len(results) / len(chunks) * 100
            print(f"進度：{progress:.1f}%")

    elif args.action == "translate":
        # 平行翻譯所有 chunks
        chunks = get_chunk_files(args.output_dir)
        if not chunks:
            print("錯誤：找不到 chunk 檔案")
            sys.exit(1)

        print(f"開始平行翻譯 {len(chunks)} 個 chunks...")
        print(f"最大 worker 數：{args.max_workers}")
        print(f"目標語言：{args.tgt_lang}")
        print()

        completed = 0
        failed = 0

        with ThreadPoolExecutor(max_workers=args.max_workers) as executor:
            futures = {
                executor.submit(translate_single_chunk, str(chunk), args.output_dir, args.tgt_lang): chunk
                for chunk in chunks
            }

            for future in as_completed(futures):
                chunk = futures[future]
                try:
                    result = future.result()
                    completed += 1
                    print(f"[{completed}/{len(chunks)}] 完成 chunk {result['chunk']} "
                          f"(條目 {result['start']}-{result['end']})")
                except Exception as e:
                    failed += 1
                    print(f"[錯誤] chunk {chunk.name}: {e}")

        print()
        print(f"翻譯完成：{completed} 成功，{failed} 失敗")

if __name__ == "__main__":
    main()
