#!/usr/bin/env python3
"""
srt_assembler.py - 雙語 SRT 組裝與驗證工具

功能：
1. 合併所有翻譯結果為完整 SRT
2. 驗證翻譯品質（禁用字元檢查）
3. 輸出雙語字幕（目標語言在上，來源語言在下）
"""

import os
import json
import sys
import glob
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple


# 目標語言為中文時的禁用字元（錯誤譯法）
FORBIDDEN_CHARS_ZH = {
    "\u4e58": "U+4E58（乘）- 人名翻譯禁用字",
}


def load_translation_results(output_dir: str) -> List[Dict[str, Any]]:
    """載入所有翻譯結果"""
    result_files = sorted(glob.glob(os.path.join(output_dir, "_translate_result_*.json")))

    if not result_files:
        raise ValueError(f"在 {output_dir} 中找不到翻譯結果檔案")

    all_results = []
    for rf in result_files:
        with open(rf, "r", encoding="utf-8") as f:
            chunk = json.load(f)
        all_results.extend(chunk)

    all_results.sort(key=lambda x: x["index"])
    return all_results


def assemble_bilingual_srt(results: List[Dict[str, Any]], output_path: str) -> Tuple[int, str]:
    """組裝雙語 SRT"""
    srt_lines = []

    for entry in results:
        srt_lines.append(str(entry["index"]))
        srt_lines.append(entry["timecode"])
        srt_lines.append(entry.get("tgt", ""))
        srt_lines.append(entry.get("src", ""))
        srt_lines.append("")

    srt_content = "\n".join(srt_lines)

    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(srt_content)

    return len(results), output_path


def validate_translation(results: List[Dict[str, Any]], tgt_lang: str) -> Tuple[bool, List[str]]:
    """驗證翻譯品質"""
    errors = []

    bad_chars = {}
    if tgt_lang == "zh":
        bad_chars = FORBIDDEN_CHARS_ZH

    for entry in results:
        tgt = entry.get("tgt", "")
        for char, code in bad_chars.items():
            if char in tgt:
                idx = entry["index"]
                errors.append(f"Index {idx}: 包含禁用字元 {code}: {tgt[:50]}...")

    return len(errors) == 0, errors


def fix_forbidden_chars(results: List[Dict[str, Any]], tgt_lang: str, output_dir: str) -> List[Dict[str, Any]]:
    """修正禁用字元"""
    if tgt_lang != "zh":
        return results

    common_fixes = {
        "亞歷乘": "亞歷山大",
        "乘": "森",
    }

    modified = False
    for entry in results:
        tgt = entry.get("tgt", "")
        for wrong, correct in common_fixes.items():
            if wrong in tgt:
                entry["tgt"] = tgt.replace(wrong, correct)
                modified = True
                print(f"修正 Index {entry['index']}: {wrong} → {correct}")

    if modified:
        results_by_chunk = {}
        for entry in results:
            chunk_num = (entry["index"] - 1) // 40
            if chunk_num not in results_by_chunk:
                results_by_chunk[chunk_num] = []
            results_by_chunk[chunk_num].append(entry)

        for chunk_num, entries in results_by_chunk.items():
            result_path = os.path.join(output_dir, f"_translate_result_{chunk_num}.json")
            entries.sort(key=lambda x: x["index"])
            with open(result_path, "w", encoding="utf-8") as f:
                json.dump(entries, f, ensure_ascii=False, indent=2)

    return results


def generate_output_path(input_file: str, output_dir: Optional[str] = None) -> str:
    """產生輸出 SRT 路徑"""
    base = os.path.splitext(input_file)[0]

    if output_dir:
        filename = os.path.basename(base) + ".srt"
        return os.path.join(output_dir, filename)
    else:
        return base + ".srt"


def process_srt(
    output_dir: str,
    input_file: str = "",
    tgt_lang: str = "zh",
    validate: bool = True,
    auto_fix: bool = True,
) -> Tuple[bool, str]:
    """完整處理流程"""
    results = load_translation_results(output_dir)

    if not results:
        return False, "未找到任何翻譯結果"

    if validate:
        passed, errors = validate_translation(results, tgt_lang)

        if not passed and auto_fix and tgt_lang == "zh":
            print(f"發現 {len(errors)} 個錯誤，嘗試自動修正...")
            results = fix_forbidden_chars(results, tgt_lang, output_dir)
            passed, errors = validate_translation(results, tgt_lang)

        if not passed:
            print("驗證失敗:")
            for err in errors:
                print(f"  - {err}")
            return False, f"驗證失敗：{len(errors)} 個錯誤"

    output_path = generate_output_path(input_file)
    total, path = assemble_bilingual_srt(results, output_path)

    return True, f"成功輸出 {total} 條字幕至 {path}"


def main():
    """主要指令列介面"""
    import argparse

    parser = argparse.ArgumentParser(description="雙語 SRT 組裝與驗證工具")
    parser.add_argument("--output-dir", default="/tmp", help="輸出目錄")
    parser.add_argument("--input-file", default="", help="輸入影片路徑")
    parser.add_argument("--tgt-lang", default="zh", help="目標語言代碼")
    parser.add_argument("--no-validate", action="store_true", help="跳過驗證")
    parser.add_argument("--no-auto-fix", action="store_true", help="跳過自動修正")
    parser.add_argument(
        "--action",
        choices=["assemble", "validate", "fix", "full"],
        default="full",
        help="執行動作"
    )

    args = parser.parse_args()

    try:
        if args.action == "assemble":
            results = load_translation_results(args.output_dir)
            output_path = generate_output_path(args.input_file)
            total, path = assemble_bilingual_srt(results, output_path)
            print(f"已組裝 {total} 條字幕：{path}")

        elif args.action == "validate":
            results = load_translation_results(args.output_dir)
            passed, errors = validate_translation(results, args.tgt_lang)
            if passed:
                print("驗證通過")
            else:
                print("驗證失敗:")
                for err in errors:
                    print(f"  - {err}")
                sys.exit(1)

        elif args.action == "fix":
            results = load_translation_results(args.output_dir)
            results = fix_forbidden_chars(results, args.tgt_lang, args.output_dir)
            print("修正完成")

        elif args.action == "full":
            success, msg = process_srt(
                args.output_dir,
                args.input_file,
                args.tgt_lang,
                not args.no_validate,
                not args.no_auto_fix,
            )
            print(msg)
            if not success:
                sys.exit(1)

    except Exception as e:
        print(f"處理失敗：{e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
