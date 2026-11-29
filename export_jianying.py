#!/usr/bin/env python3
"""导出剪映草稿: 把同一份分段时间线交给剪映继续编辑.

两种形态, 按环境自动选择:
  A. 已安装 pyJianYingDraft (见 requirements.txt, 可选):
     在 <输出目录>/drafts/ 下真生成一个剪映草稿, 含字幕文本轨道(每段一条)
     和配音音频轨道(有配音的段). 把 drafts/ 整个文件夹复制到
     剪映的草稿目录(或在剪映里导入), 打开就能继续改字、改图、加音乐.
  B. 未安装时: 只导出 timeline.json, 含每段文本、起止时间、图片、配音文件,
     人工或脚本按它在剪映里搭时间线.

用法:
    python3 export_jianying.py --project projects/demo-shuibei.json --output-dir output/jianying
    python3 export_jianying.py --input examples/product.json --output-dir output/jianying --no-voice

输出:
    output/jianying/timeline.json   # 一定有
    output/jianying/voice/seg*.mp3  # 有配音时
    output/jianying/drafts/<商品名>/draft_content.json  # 装了 pyJianYingDraft 时才有
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_video import plan_timeline, DEFAULT_VOICE  # noqa: E402

US_PER_SEC = 1_000_000


def write_timeline(timeline, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "product": timeline["name"], "price": timeline["price"],
        "resolution": [1080, 1920], "fps": 30,
        "total_duration": timeline["total_duration"],
        "has_audio": timeline["has_audio"], "voice_note": timeline["voice_note"],
        "segments": timeline["segments"],
    }
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_draft(timeline, drafts_dir, draft_name):
    """用 pyJianYingDraft 真生成草稿. 返回草稿目录, 失败抛错由调用方处理."""
    from pyJianYingDraft import DraftFolder, ScriptFile, TextSegment, AudioSegment, \
        AudioMaterial, Timerange, TrackSpec, TrackType

    Path(drafts_dir).mkdir(parents=True, exist_ok=True)  # DraftFolder 要求根目录已存在
    folder = DraftFolder(str(drafts_dir))
    script = folder.create_draft(draft_name, 1080, 1920, fps=30, allow_replace=True)
    text_track = script.append_track(TrackSpec(TrackType.text, "字幕"))
    for seg in timeline["segments"]:
        script.add_segment(
            TextSegment(seg["text"],
                        Timerange(int(seg["start"] * US_PER_SEC),
                                  int(seg["duration"] * US_PER_SEC))),
            track=text_track)
    if timeline["has_audio"]:
        audio_track = script.append_track(TrackSpec(TrackType.audio, "配音"))
        for seg in timeline["segments"]:
            if seg["voice"]:
                script.add_segment(
                    AudioSegment(AudioMaterial(seg["voice"]),
                                 Timerange(int(seg["start"] * US_PER_SEC),
                                           int(seg["duration"] * US_PER_SEC))),
                    track=audio_track)
    script.save()
    return Path(drafts_dir) / draft_name


def main():
    ap = argparse.ArgumentParser(description="导出剪映草稿 v2")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--input", help="商品 JSON 文件")
    g.add_argument("--project", help="project.json 文件")
    ap.add_argument("--output-dir", default="output/jianying", help="输出目录")
    ap.add_argument("--voice", default=None, help=f"配音音色, 默认 {DEFAULT_VOICE}")
    ap.add_argument("--no-voice", action="store_true", help="强制无声")
    ap.add_argument("--draft-name", default=None, help="草稿名, 默认用商品名")
    args = ap.parse_args()

    src = args.project or args.input
    data = json.loads(Path(src).read_text(encoding="utf-8"))
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    timeline = plan_timeline(data, voice=args.voice, no_voice=args.no_voice,
                             voice_dir=out_dir / "voice",
                             base_dir=str(Path(src).resolve().parent))
    tl_path = write_timeline(timeline, out_dir / "timeline.json")
    print(f"timeline: {tl_path} ({len(timeline['segments'])} 段, {timeline['total_duration']}s)")
    print(f"voice: {timeline['voice_note']}")
    try:
        draft = write_draft(timeline, out_dir / "drafts",
                            args.draft_name or timeline["name"])
        print(f"draft: {draft} (剪映草稿已生成, 把 drafts/ 复制到剪映草稿目录即可打开)")
    except ImportError:
        print("draft: 未安装 pyJianYingDraft, 只导出 timeline.json;"
              " 装上后重跑即可生成真草稿: pip install pyJianYingDraft")
    except Exception as e:  # noqa: BLE001 - 草稿失败不影响 timeline.json
        print(f"draft: 生成失败 ({e}), timeline.json 已导出, 可按它人工搭时间线")


if __name__ == "__main__":
    main()
