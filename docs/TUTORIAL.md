# 新手教程：从零开始出第一条带货视频

跟着做，15 分钟出片。不用懂代码，每步都是一条能直接复制的命令。

## 第 0 步：装 ffmpeg（只装一次）

```bash
ffmpeg -version
```

- 预期结果：显示 `ffmpeg version ...`，说明已装好，直接去第 1 步。
- 没装的话按系统装一个：
  - Mac：`brew install ffmpeg`
  - Ubuntu / Debian：`sudo apt install ffmpeg`
  - Windows：到 https://ffmpeg.org/download.html 下载，解压后把 `bin` 目录加到 PATH
- 装完再跑一次 `ffmpeg -version`，看到版本号就是成功。

## 第 1 步：一键启动网页界面

```bash
./start.sh
```

- 预期结果：终端显示 `打开浏览器访问: http://127.0.0.1:8000/`，浏览器自动打开一个表单页。
- Windows 双击 `start.bat`，效果一样。
- 如果浏览器没自动打开，手动访问 http://127.0.0.1:8000/ 。
- 关掉网页界面：在终端按 `Ctrl+C`。

## 第 2 步：第一次出片（网页上点两下）

1. 在表单里填：商品名 `便携折叠水杯`，价格 `29.9元`，卖点每行一条：
   - 食品级硅胶，折叠后只有手机大
   - 耐高温 100 度，冷热都能装
   - 防漏密封盖，放包里不洒
2. 配音保持默认 `zh-CN-XiaoxiaoNeural`，点“生成视频”。
3. 预期结果：页面显示“生成完成”，能看到视频预览，点“下载 mp4”就能拿到成片。
4. 生成即自动保存为项目，下次打开首页就能接着改，不用重填。

## 第 3 步：命令行出第一条（和网页是同一份文件）

```bash
python3 make_video.py --project projects/demo-shuibei.json --output output/demo.mp4
```

- 预期结果：最后两行类似
  - `done: output/demo.mp4 (4 段, 12.0s) subtitles: output/demo.srt`
  - `voice: ... (has_audio=False)` 或 `(has_audio=True)`
- `output/demo.mp4` 就是成片，`output/demo.srt` 是字幕。
- 核对一下成片：

```bash
ffprobe -v error -show_entries stream=width,height,codec_name -of default=nw=1 output/demo.mp4
```

- 预期结果：`width=1080`、`height=1920`、`codec_name=h264`，还有一行 `codec_name=aac`（有配音时）或只有视频流（无声降级时）。

## 第 4 步：改第一个商品

1. 打开 `projects/demo-shuibei.json`，改 `name`、`price`、`points` 里的文字，保存。
2. 再跑一次第 3 步的命令。
3. 预期结果：新视频里的文案就是你改后的内容。改商品永远只改这一个文件。

## 第 5 步：加图片

1. 新建一个文件夹放商品图，例如 `images/shuibei/`，把图片放进去（jpg/png 都行）。
2. 在 `projects/demo-shuibei.json` 里把 `images_dir` 改成 `"images/shuibei"`（相对路径，不要写绝对路径）。
3. 再跑一次第 3 步的命令。
4. 预期结果：视频每段轮播一张图，不再是纯色背景；图片不够时，剩下的段还是纯色文字帧。

## 第 6 步：加配音

```bash
python3 make_video.py --project projects/demo-shuibei.json --output output/demo-voice.mp4 --voice zh-CN-YunyangNeural
```

- 预期结果：`voice: 配音 ... 段成功`，视频每段时长跟着配音走（2–8 秒），字幕时间同步。
- 没网或没装 edge-tts 时会显示 `已降级为无声+字幕版`，视频照样能出，只是没声音——这不是报错。
- 想装配音依赖：`pip install edge-tts`（可选，装不上也不影响出片）。
- 强制无声：加 `--no-voice`。

## 第 7 步：批量出片

```bash
python3 batch.py
```

- 预期结果：`projects/` 下每个商品各出一个视频，放在 `output/<商品名>/video.mp4`，最后打印汇总表，`output/summary.json` 里也有同样一份汇总。
- 只想跑某几个商品：把它们的 project.json 放进一个新目录，再 `python3 batch.py --dir 那个目录`。

## 第 8 步：导剪映继续编辑

```bash
python3 export_jianying.py --project projects/demo-shuibei.json --output-dir output/jianying
```

- 预期结果：`output/jianying/timeline.json` 一定有；装了 pyJianYingDraft 时还会多一个 `output/jianying/drafts/<商品名>/` 真草稿。
- 真草稿用法：把 `drafts/` 整个文件夹复制到剪映的草稿目录，在剪映里打开就能继续改字、换图、加音乐。
- 没装 pyJianYingDraft 时只出 timeline.json：`pip install pyJianYingDraft` 装上后重跑一次就有真草稿。
- timeline.json 里有每段的文本、起止时间、图片和配音文件，照着它在剪映里人工搭时间线也行。

## 第 9 步：无限画布出片（v3，三步就行）

```bash
./start.sh
# 打开 http://127.0.0.1:8000/canvas
# 或者直接打开示例：http://127.0.0.1:8000/canvas?project=demo-canvas.json
```

1. **放一张图**：点“＋图片”上传，或把商品图直接拖进画布。图会存到 `assets/<商品名>/`，节点上显示缩略图。
2. **写一句话**：点“＋一句话”，写一句卖点；点节点上的文字就能改，双击空白处也能新建一句话。
3. **写提示词**：点“＋提示词”，如“年轻活力、快节奏、突出性价比”，也可以点风格小标签快速拼；不用存 MD——点提示词区的“智能体预设”（图像提示词 / 提示词工程师 / 剪辑指导 / UI 设计师），对应魔塔智能体的全文就自动填进提示词框，手机页和画布都有，来源是魔塔社区 @jnMetaCode，MIT 协议。
4. 点“▶ 一键出片”，页面上就能预览，点“下载 mp4”拿成片。
- 画布操作：拖空白处平移，滚轮在光标处缩放，空格键按住拖动也是平移；点节点拖动，连线跟着走；选中节点按 Delete 删除；右下角“适应”一下能看到全部节点。
- 手机上：单指拖节点、单指拖空白平移、双指缩放，都能用。
- 预期结果：视频 1080x1920，开头先出一段提示词字幕，然后是你那句话和卖点，背景是你放的那张图；字幕 srt 里也能看到提示词和那句话。
- 改完不用点保存：800ms 后自动存到 `projects/<商品名>.json`，刷新不丢；同步这个文件 + `assets/` 就能在另一台设备接着做。
- 示例项目：`/canvas?project=demo-canvas.json` 里已经摆好了图、话、提示词，示例图在 `assets/demo-canvas/product.jpg`，直接点出片就能看到效果。

## 多端同步：手机和电脑接着做

- 项目就是 `projects/` 下的一个个 project.json，视频在 `output/` 下。
- 同步方法（三选一）：Git 提交推送；网盘同步整个项目文件夹；U 盘复制 `projects/` 和 `output/` 两个目录。
- 关键：路径一律用相对路径（`images/shuibei` 这种），不要写 `/home/xxx/...` 这种本机绝对路径，否则换台设备就找不到图片。
- 换设备后：先确认 `ffmpeg -version` 能跑，再按第 3 步的命令接着生成；也可以在网页界面里点“下载 project.json”发给另一台设备，再用导入功能（把文件放进 `projects/` 即可）。
