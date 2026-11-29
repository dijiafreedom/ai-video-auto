#!/usr/bin/env python3
"""批量出片: 一次跑出多个商品的视频.

输入二选一:
  1. --dir projects/        (默认) 读该目录下全部 *.json, 一个文件一个商品
  2. --input products.json  JSON 列表, 每项是一个商品 dict, 或一个商品 JSON 文件路径
  3. --dir products/        兼容 v1 的商品 JSON 目录

输出: output/<商品名>/video.mp4 + video.srt (+ 配音在 video_voice/ 下),
同时写 output/summary.json, 并在终端打印汇总表.
单个商品失败不中断其余商品, 最后汇总里标出失败原因.

用法:
    python3 batch.py                                  # 批量跑 projects/
    python3 batch.py --dir products/ --output-dir output
    python3 batch.py --input products.json --no-voice
    python3 batch.py --voice zh-CN-YunyangNeural
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_video import build_product, DEFAULT_VOICE  # noqa: E402
from project import list_projects, load_project, project_filename  # noqa: E402


def safe_dirname(name, index):
    slug = Path(project_filename(name, fallback=f"product-{index}")).stem
    return slug or f"product-{index}"


def collect(args):
    """返回 [(显示名, 商品数据, 来源), ...]."""
    items = []
    if args.input:
        raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            raise ValueError("--input 必须是 JSON 列表")
        for i, entry in enumerate(raw):
            if isinstance(entry, dict):
                items.append((entry.get("name", f"product-{i + 1}"), entry, args.input))
            elif isinstance(entry, str):
                data = load_project(entry)
                items.append((data["name"], data, entry))
            else:
                raise ValueError(f"--input 第 {i + 1} 项格式不对, 要 dict 或文件路径")
    else:
        src_dir = Path(args.dir)
        if not src_dir.is_dir():
            raise ValueError(f"目录不存在: {src_dir}")
        for fname, data in list_projects(src_dir):
            items.append((data["name"], data, str(src_dir / fname)))
    return items


def main():
    ap = argparse.ArgumentParser(description="批量出片 v2")
    ap.add_argument("--dir", default="projects", help="商品 JSON 目录, 默认 projects/")
    ap.add_argument("--input", default=None, help="products.json 列表文件")
    ap.add_argument("--output-dir", default="output", help="输出目录, 默认 output/")
    ap.add_argument("--voice", default=None, help=f"配音音色, 默认 {DEFAULT_VOICE}")
    ap.add_argument("--no-voice", action="store_true", help="强制无声+字幕")
    args = ap.parse_args()

    items = collect(args)
    if not items:
        print(f"没有找到商品: dir={args.dir} input={args.input}")
        return 1
    out_root = Path(args.output_dir)
    summary, failed = [], 0
    for i, (name, data, src) in enumerate(items, 1):
        dname = safe_dirname(name, i)
        out = out_root / dname / "video.mp4"
        try:
            r = build_product(data, out, voice=args.voice, no_voice=args.no_voice,
                              base_dir=str(Path(src).resolve().parent) if Path(src).is_file() else None)
            tl = r["timeline"]
            row = {"name": name, "dir": dname, "status": "ok",
                   "duration": tl["total_duration"], "segments": len(tl["segments"]),
                   "has_audio": r["has_audio"], "video": str(out), "srt": r["srt"]}
            print(f"[{i}/{len(items)}] OK   {name} {tl['total_duration']}s 音频={r['has_audio']} -> {out}")
        except Exception as e:  # noqa: BLE001 - 单个失败不中断批量
            failed += 1
            row = {"name": name, "dir": dname, "status": "fail", "error": str(e)}
            print(f"[{i}/{len(items)}] FAIL {name}: {e}")
        summary.append(row)
    (out_root / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n汇总: 成功 {len(summary) - failed}/{len(summary)}, 失败 {failed}, 见 {out_root / 'summary.json'}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
