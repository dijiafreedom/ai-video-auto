# ai-video-auto v3.1 — 文案一键出带货短视频

> v3.1：智能体预设一键套用（见下文）；v3 新增无限画布出片。打开 `/canvas`，放一张图、写一句话、加提示词，点一键出片。
> 画布用法见下文“无限画布（v3）”，新手教程见 [docs/TUTORIAL.md](docs/TUTORIAL.md) 第 9 步。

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

## 无限画布（v3）：放图 → 一句话 → 提示词 → 出片

```bash
./start.sh          # 打开 http://127.0.0.1:8000/canvas
```

3 步出片：

1. **放一张图**：点“＋图片”上传，或直接把商品图拖进画布。图存在 `assets/<商品名>/`（相对路径），节点上显示缩略图。
2. **写一句话**：点“＋一句话”，写一句卖点，如“食品级硅胶，折叠后只有手机大”。点节点上的文字就能改。
3. **写提示词**：点“＋提示词”，如“年轻活力、快节奏、突出性价比”，也可以点下面的风格小标签快速拼。点“▶ 一键出片”。

画布操作（学自 tldraw / Excalidraw / Miro / Toonflow，详见文末“设计参考”）：

- 拖空白处平移，滚轮在光标处缩放（0.25–3 倍），空格键按住拖动也是平移，右下角有缩放 HUD（− / 百分比 / ＋ / 适应）。
- 点节点拖动，节点之间连线自动跟着走；连线顺序就是出片顺序：图 → 文案 → 提示词 → 出片。
- 双击空白处新建一句话节点；双击节点文字直接改；选中节点按 Delete 删除。
- 手机上：单指拖节点、单指拖空白平移、双指缩放，按钮都 ≥44px；画布用 Pointer Events，鼠标、触摸、笔通用。
- 自动保存：改完 800ms 后自动存到 `projects/<商品名>.json`（含节点位置、缩放、图片路径、文字、提示词），刷新不丢；多端同步就是同步这个 project.json + `assets/`。
- 提示词的用处：写进 project.json 的 `prompt` 字段，出片时做两件事——视频开头加一段提示词字幕，配音语气说明里也带上它；以后接大模型时，提示词就是生成卖点的输入（现在先不调模型，文案还是你写的这句话）。
- 示例：打开 `/canvas?project=demo-canvas.json`，里面已经摆好了图、话、提示词 3 个节点，示例图在 `assets/demo-canvas/product.jpg`，直接点出片就能看到效果。

## 智能体预设：一键套用魔塔提示词，不用存 MD

手机页（`mobile.html`）和画布（`/canvas`）的提示词区都有一排“智能体预设”：**图像提示词工程师、提示词工程师、短视频剪辑指导师、UI 设计师**。点一个，对应智能体的 AGENTS.md 全文就自动填进提示词框，上面显示“已套用”哪个；再点生成就按它出片。不用自己保存 .MD 文件、不用复制粘贴，点风格标签或改提示词会自动清除预设标记。

- 来源：魔塔社区 ModelScope AgentHub，作者 @jnMetaCode，**MIT 协议**：
  - 图像提示词工程师 https://modelscope.cn/agents/@jnMetaCode/DesignImagePromptEngineer
  - 提示词工程师 https://modelscope.cn/agents/@jnMetaCode/PromptEngineer
  - 短视频剪辑指导师 https://modelscope.cn/agents/@jnMetaCode/MarketingShortVideoEditingCoach
  - UI 设计师 https://modelscope.cn/agents/@jnMetaCode/DesignUiDesigner
- 预设全文内置在页面文件里（4 个共约 54KB），点按钮/下拉时才从内置数据里取，打开页面不卡；成片预览里提示词字幕只显示前 80 字，完整提示词存在 project.json 的 `prompt` 字段里。

## GitHub 自己跑出片（手机上，不用电脑）

手机版只能看分镜预览，真视频不用再回电脑跑：GitHub Actions 就是那台电脑。
手机打开 GitHub App → `dijiafreedom/ai-video-auto` → Actions → Generate video →
Run workflow，填商品名、一句话、提示词，等 1–2 分钟，在 Artifacts 里下载 mp4。
改了 `projects/` 下的项目再 push 也会自动跑。公开仓库 Actions 免费，
免费账号每月 2000 分钟，跑一条 9 秒视频只要 1–2 分钟。
详细步骤见 [docs/GITHUB_ACTIONS.md](docs/GITHUB_ACTIONS.md)。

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

## 设计参考：无限画布怎么做最好（v3 研究小结）

用户让自己研究的结论，都已经用到 v3 画布里了：

- **tldraw**：相机就是 x/y/z 三个数，屏幕坐标和画布坐标互相换算（`screenToPage` / `pageToScreen`）；滚轮缩放要定在光标处，缩放按固定档位（0.25、0.5、0.75、1、1.25、1.5、2、3）；空格键按住拖动平移，Ctrl+滚轮缩放；节点是 JSON 可序列化的数据，箭头要粘住节点跟着走；还有缩放适配（zoomToFit）和小地图。v3 照抄了相机模型、定点缩放、缩放档位和“连线跟节点走”。
- **Excalidraw**：点阵背景、滚轮定点缩放、拖空白处平移、双击改字、箭头绑定在图形上、改完 1500ms 自动保存、打开时自动适应全部内容、画板存成一个可携带的 `.excalidraw` JSON 文件。v3 照抄了点阵背景、双击改字、800ms 防抖自动保存、打开适应、project.json 可携带。
- **Miro**：V 选 / H 平移两种工具，鼠标右键拖动平移，触控板双指平移 + 双指缩放，触摸屏单指拖动画布、双指缩放、长按选物体，右下角缩放 HUD（缩放、适应全屏、小地图 M 键）。v3 照抄了平移/选择切换、触摸单指平移双指缩放、右下角缩放 HUD 和适应按钮；Miro 的毛病（鼠标和触控板导航模式容易混）v3 避开了：不分模式，空白处就是平移，节点上就是拖节点。
- **Toonflow（AI 短剧无限画布）**：一块画布就是一个作品，文本节点写剧本和分镜、图片节点管角色和场景资产、视频节点按参考图出片、音频节点管配音，节点连线就是“剧本 → 分镜 → 资产 → 出片”的生产链，角色资产锁定后全片视觉才一致。v3 照抄了这个生产链：图片 → 一句话 → 提示词 → 出片，节点连线就是顺序；提示词节点相当于 Toonflow 的文本节点，以后接大模型时它就是生成卖点的输入；示例图锁定在 `assets/` 里，换图就换整条片子的视觉。

没抄的东西（有意不做）：tldraw/Excalidraw 的多人实时协同和撤销栈、Miro 的小地图和演示模式——v3 只要一个人三步出片，先把操作顺手、手机能用做好，这些以后再加。
