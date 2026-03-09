#!/usr/bin/env python3
"""
srt_parser.py - SRT 解析與分批工具

功能：
1. 解析 SRT 檔案結構
2. 將字幕分批（供批次翻譯使用）
3. 輸出 JSON 格式供 LLM 處理
"""

import re
import json
import sys
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class SubtitleEntry:
    """單條字幕資料結構"""
    index: int
    timecode: str
    text: str


def parse_srt(filepath: str) -> List[SubtitleEntry]:
    """
    解析 SRT 檔案

    Args:
        filepath: SRT 檔案路徑

    Returns:
        字幕条目列表
    """
    # 嘗試多種編碼讀取
    encodings = ["utf-8-sig", "utf-8", "utf-16", "latin-1"]
    content = None

    for encoding in encodings:
        try:
            with open(filepath, "r", encoding=encoding) as f:
                content = f.read()
            break
        except UnicodeDecodeError:
            continue

    if content is None:
        raise ValueError(f"無法讀取檔案編碼：{filepath}")

    # 用空行分割字幕區塊
    blocks = re.split(r"\n\s*\n", content.strip())
    entries = []

    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) < 3:
            continue

        # 第一行是索引
        try:
            idx = int(lines[0].strip())
        except ValueError:
            continue

        # 第二行是時間碼
        timecode = lines[1].strip()

        # 驗證時間碼格式 (00:00:00,000 --> 00:00:00,000)
        if not re.match(r"\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}", timecode):
            continue

        # 剩下的是字幕文字
        text = "\n".join(line.strip() for line in lines[2:])

        if text:
            entries.append(SubtitleEntry(
                index=idx,
                timecode=timecode,
                text=text,
            ))

    return entries


def chunk_subtitles(
    entries: List[SubtitleEntry],
    batch_size: int = 40,
) -> List[List[SubtitleEntry]]:
    """
    將字幕分批

    Args:
        entries: 字幕条目列表
        batch_size: 每批數量

    Returns:
        分批後的字幕列表
    """
    chunks = []
    for i in range(0, len(entries), batch_size):
        chunk = entries[i:i + batch_size]
        chunks.append(chunk)
    return chunks


def entries_to_dict(entries: List[SubtitleEntry]) -> List[Dict[str, Any]]:
    """將 SubtitleEntry 轉為 dictionary 列表"""
    return [asdict(e) for e in entries]


def save_chunk(
    chunk: List[SubtitleEntry],
    output_path: str,
) -> None:
    """保存单个 chunk 為 JSON 檔案"""
    data = entries_to_dict(chunk)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def process_srt(
    input_path: str,
    output_dir: str,
    batch_size: int = 40,
) -> Dict[str, int]:
    """
    完整處理流程：解析 SRT 並分批儲存

    Args:
        input_path: 輸入 SRT 路徑
        output_dir: 輸出目錄
        batch_size: 每批數量

    Returns:
        統計資訊 {total_entries, total_chunks}
    """
    # 解析 SRT
    entries = parse_srt(input_path)

    if not entries:
        raise ValueError("未找到任何字幕条目")

    # 分批
    chunks = chunk_subtitles(entries, batch_size)

    # 保存每個 chunk
    for ci, chunk in enumerate(chunks):
        output_path = os.path.join(output_dir, f"_translate_chunk_{ci}.json")
        save_chunk(chunk, output_path)

    return {
        "total_entries": len(entries),
        "total_chunks": len(chunks),
    }


def load_chunk(chunk_path: str) -> List[Dict[str, Any]]:
    """載入 chunk JSON 檔案"""
    with open(chunk_path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_chunk_integrity(
    chunk_data: List[Dict[str, Any]],
    expected_start_index: int,
) -> List[str]:
    """
    驗證 chunk 的完整性（index 連續性）

    Args:
        chunk_data: chunk 資料
        expected_start_index: 預期的起始 index

    Returns:
        錯誤訊息列表，空列表表示驗證通過
    """
    errors = []

    for i, entry in enumerate(chunk_data):
        actual_index = entry.get("index")
        expected_index = expected_start_index + i

        if actual_index != expected_index:
            errors.append(
                f"Index 不連續：預期 {expected_index}, 實際 {actual_index}"
            )

    return errors


def main():
    """主要指令列介面"""
    import argparse

    parser = argparse.ArgumentParser(description="SRT 解析與分批工具")
    parser.add_argument("input", help="輸入 SRT 檔案路徑")
    parser.add_argument("--output-dir", default="/tmp", help="輸出目錄")
    parser.add_argument("--batch-size", type=int, default=40, help="每批字幕數量")
    parser.add_argument(
        "--action",
        choices=["parse", "chunk", "validate", "merge"],
        default="chunk",
        help="執行動作"
    )

    args = parser.parse_args()

    try:
        if args.action == "parse":
            # 僅解析並顯示統計
            entries = parse_srt(args.input)
            print(f"總字幕數：{len(entries)}")
            if entries:
                print(f"第一條：{entries[0]}")
                print(f"最後一條：{entries[-1]}")

        elif args.action == "chunk":
            # 解析並分批
            stats = process_srt(args.input, args.output_dir, args.batch_size)
            print(json.dumps(stats, ensure_ascii=False))

        elif args.action == "validate":
            # 驗證 chunk 完整性
            chunk_files = sorted(
                Path(args.output_dir).glob("_translate_chunk_*.json")
            )
            expected_index = 1
            all_errors = []

            for chunk_file in chunk_files:
                chunk_data = load_chunk(str(chunk_file))
                errors = validate_chunk_integrity(chunk_data, expected_index)
                if errors:
                    all_errors.extend(errors)
                expected_index += len(chunk_data)

            if all_errors:
                print("驗證失敗:")
                for err in all_errors:
                    print(f"  - {err}")
                sys.exit(1)
            else:
                print(f"驗證通過，共 {expected_index - 1} 條字幕")

        elif args.action == "merge":
            # 合併所有 chunk（用於測試）
            chunk_files = sorted(
                Path(args.output_dir).glob("_translate_chunk_*.json")
            )
            all_entries = []

            for chunk_file in chunk_files:
                chunk_data = load_chunk(str(chunk_file))
                all_entries.extend(chunk_data)

            all_entries.sort(key=lambda x: x["index"])
            print(f"合併完成，共 {len(all_entries)} 條字幕")

    except Exception as e:
        print(f"錯誤：{e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
