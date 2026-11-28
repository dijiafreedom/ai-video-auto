#!/usr/bin/env python3
"""文案一键出带货短视频：商品 JSON -> 卖点脚本 -> SRT -> ffmpeg 竖屏混剪.

Usage:
    python3 make_video.py --input examples/product.json --output output/demo.mp4
    python3 make_video.py --input examples/product.json --output output/demo.mp4 --voice zh-CN-XiaoxiaoNeural
No images needed: solid-colour frames with burnt-in text are generated.
ffmpeg is the only hard requirement.
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path

W, H = 1080, 1920
SEG_SECONDS = 3.0

def load_product(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    name = data.get("name", "商品")
    price = data.get("price", "")
    points = data.get("points") or data.get("selling_points") or []
    if not points:
        points = [data.get("desc", "好物推荐")]
    segments = [f"{name}，{points[0]}"]
    segments += points[1:]
    segments.append(f"现在下单 {price}，点左下角链接" if price else "点左下角链接，马上带回家")
    return name, segments

def fmt_srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def write_srt(segments, path):
    lines = []
    for i, text in enumerate(segments):
        start, end = i * SEG_SECONDS, (i + 1) * SEG_SECONDS
        lines += [str(i + 1), f"{fmt_srt_time(start)} --> {fmt_srt_time(end)}", text, ""]
    Path(path).write_text("\n".join(lines), encoding="utf-8")
    return path

def esc(text):
    return text.replace("\\", "\\\\").replace("'", "\\'").replace(":", "\\:")

FONT = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"

def wrap(text, width=13):
    return "\n".join(text[i:i+width] for i in range(0, len(text), width))

def build_video(segments, images, output, voice=None):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    colours = ["0x1a1a2e", "0x16213e", "0x0f3460", "0x533483", "0x2d4059", "0x222831"]
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        parts = []
        for i, text in enumerate(segments):
            img = images[i] if i < len(images) else None
            seg = td / f"seg{i}.mp4"
            txt = td / f"seg{i}.txt"
            txt.write_text(wrap(text), encoding="utf-8")
            dt = f"drawtext=textfile='{txt}':fontfile={FONT}:fontcolor=white:fontsize=56:x=(w-text_w)/2:y=(h-text_h)/2:box=1:boxcolor=black@0.5:boxborderw=20"
            if img and Path(img).exists():
                src = ["-loop", "1", "-i", str(img)]
                vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},{dt}"
            else:
                colour = colours[i % len(colours)]
                src = ["-f", "lavfi", "-i", f"color=c={colour}:s={W}x{H}:d={SEG_SECONDS}"]
                vf = dt
            cmd = ["ffmpeg", "-y", *src, "-vf", vf, "-t", str(SEG_SECONDS),
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", str(seg)]
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            parts.append(seg)
        concat = td / "list.txt"
        concat.write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
               "-c", "copy", str(output)]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    return output

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--voice", default=None, help="edge-tts voice, e.g. zh-CN-XiaoxiaoNeural (optional)")
    args = ap.parse_args()
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    name, segments = load_product(args.input)
    images = []
    img_dir = data.get("images_dir")
    if img_dir and Path(img_dir).is_dir():
        images = sorted(str(p) for p in Path(img_dir).glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    srt = str(Path(args.output).with_suffix(".srt"))
    write_srt(segments, srt)
    out = build_video(segments, images, args.output, voice=args.voice)
    print(f"done: {out} ({len(segments)} segments, {len(segments)*SEG_SECONDS:.0f}s) subtitles: {srt}")
    if args.voice:
        print("note: --voice requested, TTS track is a follow-up step (edge-tts optional dependency); video is silent + subtitled for now.")

if __name__ == "__main__":
    main()
