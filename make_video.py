#!/usr/bin/env python3
"""ai-video-auto v2: 文案一键出带货短视频.

商品 JSON / project.json -> 卖点脚本 -> 配音 + 字幕 -> ffmpeg 竖屏混剪.

功能:
- 真配音: edge-tts 按段生成中文配音, 每段时长按配音实际时长走
  (最短 2 秒、最长 8 秒), 字幕时间同步跟配音走.
  没装 edge-tts / 没网 / 合成失败时自动降级为无声 + 字幕, 不报错.
- 图片: 有图片时按卖点轮播, 没图片时用纯色 + 文字帧.
- 输出: 1080x1920 竖屏 mp4 + 同名字幕 .srt, 可直接发抖音/快手/小红书/TikTok.

用法:
    python3 make_video.py --input examples/product.json --output output/demo.mp4
    python3 make_video.py --project projects/demo-shuibei.json --output output/demo.mp4
    python3 make_video.py --input examples/product.json --output output/demo.mp4 --no-voice
    python3 make_video.py --input examples/product.json --output output/demo.mp4 --voice zh-CN-YunyangNeural

依赖: ffmpeg 是唯一硬性依赖; edge-tts 是可选依赖 (见 requirements.txt).
本文件也被 batch.py / export_jianying.py / web_ui.py import 使用,
对外接口: load_product / plan_timeline / build_product.
"""
import argparse
import asyncio
import json
import subprocess
import sys
import tempfile
from pathlib import Path

W, H = 1080, 1920
DEFAULT_SEG_SECONDS = 3.0
MIN_SEG_SECONDS = 2.0
MAX_SEG_SECONDS = 8.0
DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"
FONT = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"

# ---------------------------------------------------------------- 入口数据


def load_product(path):
    """读商品 JSON / project.json, 返回 (name, segments, raw_data)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return build_segments(data), data


def build_segments(data):
    """商品数据 -> (name, segments).

    v3 画布: 有 prompt 时先加一段提示词开场字幕(字幕里能看到提示词原文),
    配音语气说明也写进时间线, 以后接大模型时 prompt 就是生成卖点的输入.
    没 prompt 的 v1/v2 项目行为不变.
    """
    name = data.get("name", "商品")
    price = data.get("price", "")
    points = data.get("points") or data.get("selling_points") or []
    if not points:
        points = [data.get("desc", "好物推荐")]
    segments = [f"{name}，{points[0]}"]
    segments += points[1:]
    segments.append(f"现在下单 {price}，点左下角链接" if price else "点左下角链接，马上带回家")
    prompt = (data.get("prompt") or "").strip()
    if prompt:
        segments = [f"风格：{prompt}"] + segments
    return name, segments


def _resolve_one(rel, base_dir):
    """一条相对图片路径 -> 绝对路径(存在才返回). 依次试 base_dir、仓库根、当前目录."""
    rel = str(rel)
    cands = [Path(rel)]
    if base_dir:
        cands.insert(0, Path(base_dir) / rel)
        cands.insert(1, Path(base_dir).parent / rel)
    for cand in cands:
        if cand.is_file():
            return str(cand)
    return None


def resolve_images(data, base_dir):
    """images_dir 一律按相对路径解析: 先相对 base_dir, 再相对当前目录.

    v3 画布还会传 images: 图片相对路径列表(assets/...), 按顺序做背景轮播,
    有它就优先用它, 没有才回落到 images_dir 目录.
    """
    explicit = data.get("images") or []
    if explicit:
        out = []
        for rel in explicit:
            hit = _resolve_one(rel, base_dir)
            if hit:
                out.append(hit)
        if out:
            return out
    img_dir = data.get("images_dir") or ""
    if not img_dir:
        return []
    candidates = [Path(img_dir)]
    if base_dir:
        candidates.insert(0, Path(base_dir) / img_dir)
    for cand in candidates:
        if cand.is_dir():
            return sorted(str(p) for p in cand.glob("*")
                          if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
    return []


# ---------------------------------------------------------------- 工具


def fmt_srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def probe_duration(path):
    """ffprobe 读媒体时长(秒), 失败返回 None."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, timeout=30,
        )
        return float(out.stdout.strip())
    except Exception:
        return None


def wrap(text, width=13):
    return "\n".join(text[i:i + width] for i in range(0, len(text), width))


# ---------------------------------------------------------------- 配音


def synthesize_voices(segments, voice, voice_dir):
    """每段生成一个配音 mp3, 返回 (voice_files, note).

    voice_files: 与 segments 等长的列表, 成功为 mp3 路径(str), 失败为 None.
    任何一步失败(未安装/没网/合成超时)都只影响当段, 其余段继续,
    全部失败时调用方降级为无声版, 全程不抛错.
    """
    voice_dir = Path(voice_dir)
    voice_dir.mkdir(parents=True, exist_ok=True)
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        return [None] * len(segments), "edge-tts 未安装, 已降级为无声+字幕版"
    files, failures = [], 0
    for i, text in enumerate(segments):
        mp3 = voice_dir / f"seg{i}.mp3"
        try:
            asyncio.run(_speak_once(text, voice, mp3, timeout=25))
            if mp3.exists() and mp3.stat().st_size > 0:
                files.append(str(mp3))
                continue
        except Exception as e:  # noqa: BLE001 - 任何合成失败都降级, 不中断出片
            print(f"  [voice] 第 {i + 1} 段配音失败, 该段用无声: {e}", file=sys.stderr)
        # 合成失败可能留下 0 字节空文件, 删掉, 免得误以为有配音
        try:
            if mp3.exists() and mp3.stat().st_size == 0:
                mp3.unlink()
        except OSError:
            pass
        failures += 1
        files.append(None)
    if failures == len(segments):
        return files, "配音全部失败(可能没网或 edge-tts 服务不可达), 已降级为无声+字幕版"
    if failures:
        return files, f"配音 {len(segments) - failures}/{len(segments)} 段成功, 失败段用无声"
    return files, f"配音 {len(segments)}/{len(segments)} 段成功"


async def _speak_once(text, voice, mp3, timeout=25):
    import edge_tts
    communicate = edge_tts.Communicate(text, voice)
    await asyncio.wait_for(communicate.save(str(mp3)), timeout=timeout)


# ---------------------------------------------------------------- 时间线


def plan_timeline(data, voice=None, no_voice=False, voice_dir=None, base_dir=None):
    """算出每段的起止时间、配音文件, 不渲染视频.

    返回 dict: name / price / segments[{index,text,start,end,duration,image,voice}]
              / total_duration / has_audio / voice_note
    """
    name, segments = build_segments(data)
    images = resolve_images(data, base_dir)
    voice_files, note = [None] * len(segments), "无配音(--no-voice)"
    if not no_voice:
        if voice_dir is None:
            voice_dir = Path(tempfile.mkdtemp(prefix="ai-video-voice-"))
        voice_files, note = synthesize_voices(segments, voice or DEFAULT_VOICE, voice_dir)
    planned, t = [], 0.0
    for i, text in enumerate(segments):
        dur = DEFAULT_SEG_SECONDS
        if voice_files[i]:
            vd = probe_duration(voice_files[i])
            if vd:
                dur = min(MAX_SEG_SECONDS, max(MIN_SEG_SECONDS, vd + 0.3))
        planned.append({
            "index": i, "text": text, "start": round(t, 3),
            "end": round(t + dur, 3), "duration": round(dur, 3),
            "image": images[i] if i < len(images) else None,
            "voice": voice_files[i],
        })
        t += dur
    return {
        "name": name, "price": data.get("price", ""), "segments": planned,
        "total_duration": round(t, 3),
        "has_audio": any(v is not None for v in voice_files),
        "voice_note": note,
        "prompt": (data.get("prompt") or "").strip(),
    }


def write_srt(timeline, path):
    lines = []
    for seg in timeline["segments"]:
        lines += [str(seg["index"] + 1),
                  f"{fmt_srt_time(seg['start'])} --> {fmt_srt_time(seg['end'])}",
                  seg["text"], ""]
    Path(path).write_text("\n".join(lines), encoding="utf-8")
    return path


# ---------------------------------------------------------------- 渲染


def build_video(timeline, output):
    """按时间线渲染竖屏 mp4. 每段都带音频轨(配音或静音), 便于拼接."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    colours = ["0x1a1a2e", "0x16213e", "0x0f3460", "0x533483", "0x2d4059", "0x222831"]
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        parts = []
        for seg in timeline["segments"]:
            i, text, dur = seg["index"], seg["text"], seg["duration"]
            img = seg["image"]
            seg_path = td / f"seg{i}.mp4"
            txt = td / f"seg{i}.txt"
            txt.write_text(wrap(text), encoding="utf-8")
            font = f":fontfile={FONT}" if Path(FONT).exists() else ""
            dt = (f"drawtext=textfile='{txt}'{font}:fontcolor=white:fontsize=56:"
                  f"x=(w-text_w)/2:y=(h-text_h)/2:box=1:boxcolor=black@0.5:boxborderw=20")
            if img and Path(img).exists():
                src = ["-loop", "1", "-i", str(img)]
                vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},{dt}"
            else:
                colour = colours[i % len(colours)]
                src = ["-f", "lavfi", "-i", f"color=c={colour}:s={W}x{H}:d={dur}"]
                vf = dt
            if seg["voice"]:
                audio = ["-i", seg["voice"]]
            else:
                audio = ["-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={dur}"]
            cmd = ["ffmpeg", "-y", *src, *audio, "-vf", vf, "-t", str(dur),
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                   "-c:a", "aac", "-b:a", "128k", str(seg_path)]
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            parts.append(seg_path)
        concat = td / "list.txt"
        concat.write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
               "-c", "copy", str(output)]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    return output


def build_product(data, output, voice=None, no_voice=False, base_dir=None):
    """一次出片: 返回 {video, srt, timeline, has_audio, voice_note}."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    voice_dir = output.parent / f"{output.stem}_voice"
    timeline = plan_timeline(data, voice=voice, no_voice=no_voice,
                             voice_dir=voice_dir, base_dir=base_dir)
    srt = str(output.with_suffix(".srt"))
    write_srt(timeline, srt)
    build_video(timeline, output)
    return {"video": str(output), "srt": srt, "timeline": timeline,
            "has_audio": timeline["has_audio"], "voice_note": timeline["voice_note"]}


# ---------------------------------------------------------------- CLI


def main():
    ap = argparse.ArgumentParser(description="文案一键出带货短视频 v2")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--input", help="商品 JSON 文件")
    g.add_argument("--project", help="project.json 文件(projects/ 下)")
    ap.add_argument("--output", required=True, help="输出 mp4 路径")
    ap.add_argument("--voice", default=None,
                    help=f"配音音色, 默认 {DEFAULT_VOICE}, 如 zh-CN-YunyangNeural")
    ap.add_argument("--no-voice", action="store_true", help="强制无声+字幕, 不调 edge-tts")
    args = ap.parse_args()

    src = args.project or args.input
    data = json.loads(Path(src).read_text(encoding="utf-8"))
    base_dir = str(Path(src).resolve().parent)
    result = build_product(data, args.output, voice=args.voice,
                           no_voice=args.no_voice, base_dir=base_dir)
    tl = result["timeline"]
    print(f"done: {result['video']} ({len(tl['segments'])} 段, {tl['total_duration']}s)"
          f" subtitles: {result['srt']}")
    print(f"voice: {result['voice_note']} (has_audio={result['has_audio']})")


if __name__ == "__main__":
    main()
