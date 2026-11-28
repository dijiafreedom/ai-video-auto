# ai-video-auto — 文案一键出带货短视频

零成本、本机可跑的带货短视频自动化流水线：

```
商品信息 / 文案 JSON → 卖点脚本 → 字幕 SRT → ffmpeg 混剪成片 (1080x1920)
```

- 输入：`examples/product.json`（商品名、卖点、价格、图片目录）
- 输出：`output/*.mp4` + `output/*.srt`，竖屏 1080x1920，可直接发抖音 / 快手 / 小红书 / TikTok
- 无图片时自动生成纯色 + 文字帧；有图片时按卖点轮播、每段 3 秒
- 配音：可选 `edge-tts`，没装就出无声 + 字幕版，不报错
- 混剪核心思路参考：`GuanYixuan/pyJianYingDraft`（剪映草稿）、`xixihhhh/clipforge`（带货成片）

## 快速开始

```bash
pip install -r requirements.txt   # 只有 edge-tts（可选）
python3 make_video.py --input examples/product.json --output output/demo.mp4
python3 make_video.py --input examples/product.json --output output/demo.mp4 --voice zh-CN-XiaoxiaoNeural
```

## 文件

- `make_video.py` — 主流程：脚本分段 → SRT → ffmpeg 混剪
- `examples/product.json` — 示例商品
- `tests/test_smoke.sh` — 冒烟测试：生成 9 秒示例视频并校验时长
