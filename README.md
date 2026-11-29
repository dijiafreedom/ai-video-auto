# ai-video-auto v2 — 文案一键出带货短视频

零成本、本机可跑的带货短视频自动化流水线：

```
商品信息 / 文案 JSON → 卖点脚本 → 真配音 + 字幕 → ffmpeg 混剪成片 (1080x1920)
```

## 一键启动（推荐新手）

```bash
./start.sh          # Linux / Mac：检查 ffmpeg、装可选依赖、启动网页界面并打开浏览器
```

Windows 双击 `start.bat`，效果一样。浏览器打开 http://127.0.0.1:8000/ 就能填表出片。
不想用网页界面也可以直接用命令行（见下）。新手请先看 [docs/TUTORIAL.md](docs/TUTORIAL.md)。

## v2 新功能

- **真配音**：edge-tts 按段生成中文配音，每段时长按配音实际时长走（2–8 秒），字幕同步。没装 edge-tts / 没网 / 合成失败时自动降级为无声 + 字幕，不报错；`--no-voice` 可强制无声。
- **批量出片**：`batch.py` 一次跑 `projects/` 下全部商品，各出一个视频并打印汇总表。
- **剪映草稿导出**：`export_jianying.py`，装了 pyJianYingDraft 时真生成剪映草稿（字幕 + 配音轨道），没装时导出 `timeline.json`。
- **网页界面**：`web_ui.py`，只用 Python 标准库，填表、选配音、点生成、预览 / 下载成片；带新手引导页。
- **多端同步**：一个商品就是 `projects/` 下的一个 `project.json`，网页和命令行读写同一份文件；手机和电脑用同一份文件接着做（同步方法见下）。

## 快速开始（命令行）

```bash
python3 make_video.py --project projects/demo-shuibei.json --output output/demo.mp4
python3 make_video.py --project projects/demo-shuibei.json --output output/demo.mp4 --voice zh-CN-YunyangNeural
python3 make_video.py --project projects/demo-shuibei.json --output output/demo.mp4 --no-voice
python3 batch.py                                        # 批量跑 projects/ 全部商品
python3 export_jianying.py --project projects/demo-shuibei.json --output-dir output/jianying
python3 web_ui.py                                       # 网页界面 http://127.0.0.1:8000/
```

## 文件

- `make_video.py` — 主流程：脚本分段 → 配音 → SRT → ffmpeg 混剪；也被 batch / export / web 共用
- `project.py` — project.json 的读写、导入导出（多端同步）
- `batch.py` — 批量出片
- `export_jianying.py` — 剪映草稿 / timeline.json 导出
- `web_ui.py` — 网页界面（只用标准库）
- `start.sh` / `start.bat` — 一键启动
- `projects/` — 每个商品一个 project.json（示例：`demo-shuibei.json`、`demo-liangyijia.json`）
- `examples/product.json` — v1 兼容的商品 JSON 示例
- `docs/TUTORIAL.md` — 新手教程，每步一条命令 + 预期结果
- `tests/test_smoke.sh` — 冒烟测试

## project.json 格式

```json
{
  "name": "便携折叠水杯",
  "price": "29.9元",
  "points": ["食品级硅胶，折叠后只有手机大", "耐高温 100 度，冷热都能装"],
  "images_dir": "images/shuibei",
  "voice": "zh-CN-XiaoxiaoNeural"
}
```

`images_dir` 是相对路径（相对仓库根目录），可为空（没图片时用纯色 + 文字帧）；
`voice` 为 `null` 或缺失时无声。

## 依赖与降级说明

- 硬性依赖只有 **ffmpeg**（`ffmpeg -version` 能跑就行）。
- 可选依赖（见 requirements.txt，`pip install -r requirements.txt`）：
  - `edge-tts`：真配音。没装 / 没网 / 合成失败 → 自动降级无声 + 字幕，不报错。
  - `pyJianYingDraft`：剪映真草稿。没装 → 只导出 `timeline.json`。
- 可选依赖装不上也不阻塞出片；`start.sh` 会自动尝试安装，失败就继续跑。

## 多端同步（手机和电脑接着做）

项目就是 `projects/` 下的一个个 project.json，视频在 `output/` 下。
同步整个项目文件夹，三选一：

1. **Git**：提交推送，另一台设备拉下来接着做。
2. **网盘**：把项目文件夹放进网盘同步目录。
3. **U 盘**：复制 `projects/` 和 `output/` 两个目录。

关键：路径一律用相对路径（`images/shuibei` 这种），不要写 `/home/xxx/...` 这种本机绝对路径，
否则换台设备就找不到图片。换设备后先跑 `ffmpeg -version` 确认，再按上面命令接着生成；
网页界面里点项目后的“下载 project.json”，发给另一台设备放进 `projects/` 就能导入。

## 混剪思路参考

`GuanYixuan/pyJianYingDraft`（剪映草稿）、`xixihhhh/clipforge`（带货成片）。
