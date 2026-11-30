#!/usr/bin/env python3
"""GitHub Actions 出片的渲染脚本（也在本地可跑，用于验证 workflow）。

两种触发：
  1. workflow_dispatch 手动触发：只跑一个项目，可用输入覆盖
     商品名 / 价格 / 一句话 / 提示词 / 配音。
  2. push 到 projects/*.json：只跑本次 push 改动过的项目；
     改动列表取不到时回落为跑全部项目。

输出：output/<商品 slug>/video.mp4 + video.srt，
同时写 output/summary.json 和 output/summary.md（供 job 总结用）。
任何一个视频失败或没生成 mp4 就以非零退出，绝不把半成品当成功。

用法（本地验证 workflow 用）：
    python3 tools/workflow_render.py --trigger dispatch --project demo-canvas.json
    python3 tools/workflow_render.py --trigger dispatch --project demo-canvas.json \\
        --sentence "新的一句话" --prompt "快节奏" --voice none
    GITHUB_EVENT_NAME=push GITHUB_EVENT_BEFORE=<sha> GITHUB_SHA=<sha> \\
        python3 tools/workflow_render.py --trigger push
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from make_video import build_product, DEFAULT_VOICE  # noqa: E402
from project import load_project, project_filename  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT_ROOT = ROOT / "output"


def changed_projects():
    """本次 push 改动过的 projects/*.json；取不到时返回 None（调用方回落全量）。"""
    before = os.environ.get("GITHUB_EVENT_BEFORE", "")
    sha = os.environ.get("GITHUB_SHA", "")
    if not before or not sha or before.startswith("0000000"):
        return None
    try:
        out = subprocess.run(
            ["git", "diff", "--name-only", before, sha, "--", "projects/*.json"],
            cwd=ROOT, capture_output=True, text=True, timeout=30, check=True,
        )
    except Exception as e:  # noqa: BLE001 - diff 失败就回落全量
        print(f"[warn] git diff 取改动列表失败，回落全量：{e}", file=sys.stderr)
        return None
    names = [line.strip() for line in out.stdout.splitlines() if line.strip()]
    return [ROOT / "projects" / Path(n).name for n in names] or None


def all_projects():
    return sorted((ROOT / "projects").glob("*.json"))


def apply_overrides(data, args):
    """workflow_dispatch 输入覆盖项目字段；没填的用项目原值。"""
    data = dict(data)
    if args.name:
        data["name"] = args.name
    if args.price:
        data["price"] = args.price
    if args.sentence:
        points = list(data.get("points") or [])
        if points:
            points[0] = args.sentence
        else:
            points = [args.sentence]
        data["points"] = points
    if args.prompt:
        data["prompt"] = args.prompt
    return data


def render_one(project_path, args):
    """跑一个项目，返回汇总行 dict；失败抛错。"""
    data = load_project(project_path)
    data = apply_overrides(data, args)
    voice = data.get("voice") or DEFAULT_VOICE
    no_voice = False
    if args.voice == "none":
        no_voice = True
    elif args.voice and args.voice != "default":
        voice = args.voice
    slug = Path(project_filename(data["name"], fallback="product")).stem
    out = OUT_ROOT / slug / "video.mp4"
    # 覆盖后的项目写到 output/ 下的临时文件：图片相对路径仍以仓库根解析
    #（make_video 按 project 文件所在目录及其父目录找图，output/ 的父目录就是仓库根）。
    tmp = OUT_ROOT / "_workflow-input.json"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    result = build_product(data, out, voice=voice, no_voice=no_voice,
                           base_dir=str(tmp.resolve().parent))
    video = Path(result["video"])
    if not video.is_file() or video.stat().st_size == 0:
        raise RuntimeError(f"没生成有效视频：{video}")
    tl = result["timeline"]
    return {
        "name": data["name"], "project": project_path.name, "dir": slug,
        "status": "ok", "duration": tl["total_duration"],
        "segments": len(tl["segments"]), "has_audio": result["has_audio"],
        "voice_note": result["voice_note"],
        "video": str(video.relative_to(ROOT)), "srt": str(Path(result["srt"]).relative_to(ROOT)),
        "size_kb": round(video.stat().st_size / 1024, 1),
    }


def write_summary(rows):
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    (OUT_ROOT / "summary.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["## 出片结果", "",
             "| 商品 | 时长 | 段数 | 配音 | 视频 | 大小 |",
             "| --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        if r["status"] == "ok":
            lines.append(f"| {r['name']} | {r['duration']}s | {r['segments']} | "
                         f"{'有' if r['has_audio'] else '无'} | `{r['video']}` | {r['size_kb']} KB |")
        else:
            lines.append(f"| {r['name']} | 失败 | - | - | {r.get('error', '')} | - |")
    lines += ["", f"配音说明：{rows[0].get('voice_note', '')}" if rows else ""]
    (OUT_ROOT / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="GitHub Actions 出片渲染")
    ap.add_argument("--trigger", choices=["dispatch", "push"], default="dispatch")
    ap.add_argument("--project", default="demo-canvas.json",
                    help="手动触发时要跑的项目（projects/ 下的文件名）")
    ap.add_argument("--name", default="")
    ap.add_argument("--price", default="")
    ap.add_argument("--sentence", default="")
    ap.add_argument("--prompt", default="")
    ap.add_argument("--voice", default="default",
                    help="default=用项目里的音色，none=无声，或指定音色如 zh-CN-YunyangNeural")
    args = ap.parse_args()

    if args.trigger == "push":
        targets = changed_projects() or all_projects()
        print(f"push 触发：跑 {len(targets)} 个项目")
    else:
        targets = [ROOT / "projects" / args.project]
        print(f"手动触发：跑 {targets[0].name}")
    rows, failed = [], 0
    for p in targets:
        if not Path(p).is_file():
            print(f"FAIL 项目文件不存在：{p}", file=sys.stderr)
            rows.append({"name": Path(p).name, "project": Path(p).name,
                         "status": "fail", "error": "项目文件不存在"})
            failed += 1
            continue
        try:
            row = render_one(p, args)
            rows.append(row)
            print(f"OK {row['name']} {row['duration']}s {row['segments']} 段 "
                  f"音频={row['has_audio']} -> {row['video']}")
        except Exception as e:  # noqa: BLE001 - 单个失败记下来，最后以非零退出
            failed += 1
            rows.append({"name": Path(p).stem, "project": Path(p).name,
                         "status": "fail", "error": str(e)})
            print(f"FAIL {p}: {e}", file=sys.stderr)
    # 临时项目文件只在渲染时用，删掉，免得混进上传的 artifact
    try:
        (OUT_ROOT / "_workflow-input.json").unlink(missing_ok=True)
    except OSError:
        pass
    write_summary(rows)
    print(f"汇总：成功 {len(rows) - failed}/{len(rows)}，失败 {failed}，见 output/summary.json")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
