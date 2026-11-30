# GitHub 自己跑出片（手机上，不用电脑）

手机版现在只能看分镜预览，真视频还得在电脑上跑 `make_video.py`。
加了 GitHub Actions 之后，GitHub 自己就是那台电脑：手机上点一下，
GitHub 跑几分钟，视频就生成好了，直接下载 mp4。

## 手机上怎么用（GitHub App）

1. 打开 **GitHub App**，进 `dijiafreedom/ai-video-auto` 这个仓库。
2. 点底部或顶部的 **Actions**。
3. 点左边的 **Generate video**，再点右上角 **Run workflow**。
4. 填表（都能留空）：
   - **project**：要跑哪个项目，默认 `demo-canvas.json`（便携折叠水杯）。
   - **name / price**：商品名、价格，留空就用项目里的。
   - **sentence**：一句话卖点，留空就用项目里的第一条。
   - **prompt**：提示词，如“年轻活力、快节奏、突出性价比”，留空就用项目里的。
   - **voice**：配音，`default` 用项目里的音色，`none` 无声，
     `zh-CN-YunyangNeural` 换云扬。
5. 点 **Run workflow**，等 1–2 分钟，状态变绿勾就是跑完了。
6. 点进那次运行，拉到最下面 **Artifacts**，下载 `videos-<编号>`，
   里面就是 `video.mp4` + `video.srt`（字幕）。mp4 可以直接发抖音 / 小红书。

不用 GitHub App 也行：手机浏览器打开
`https://github.com/dijiafreedom/ai-video-auto/actions`，同样能点 Run workflow。

## 改项目自动出片

把 `projects/` 下某个商品的 json 改了再 push（手机上在 GitHub App 里
直接改文件也能 push），Actions 会自动跑，只跑本次改动过的项目，
跑完同样在 Artifacts 里下载。

## 免费额度

- **公开仓库的 Actions 是免费的**，跑多少都不扣分钟数。
- 就算按免费账号的额度算：每月 **2000 分钟**，跑一条 9 秒视频
  只要 **1–2 分钟**（装 ffmpeg + 装依赖占大头，出片本身几十秒），
  一个月跑上百条都够。
- 产物 artifact 只保留 **7 天**，过期自动删；想要的视频及时下载，
  7 天后想再拿就重新跑一次（点一下就行）。

## 出片失败怎么办

- 点进那次失败的运行，看 **Generate video(s)** 那一步的日志，
  最后一行写了哪个商品失败、为什么。
- 常见原因：
  - `项目文件不存在`：手动触发时 project 填错了文件名，改回
    `projects/` 下真实存在的文件名。
  - 配音失败：GitHub 机房连不上 edge-tts 是正常的，脚本会自动降级
    为无声 + 字幕，不会因此失败；想听配音就在有网的电脑上跑一次。
  - 超时 10 分钟：正常一条只要 1–2 分钟，超时基本是网络卡住了，
    点 **Re-run jobs** 再跑一次就行。

## 技术细节（给想改的人）

- Workflow 文件：`.github/workflows/generate-video.yml`，
  渲染脚本：`tools/workflow_render.py`（本地也能跑，用法见文件头注释）。
- 运行环境 `ubuntu-latest`，装 `ffmpeg` + `fonts-noto-cjk`
  （中文字体，没有它字幕里的中文会显示成方框）+ Python 3.11，
  `requirements.txt` 里的 edge-tts / pyJianYingDraft 是可选的，
  装失败不阻塞出片。
- 权限最小：`contents: read`，只读仓库，不写任何东西，
  **不用任何 secret / token**。
- 产物：`output/` 整个目录（mp4 + srt + summary.json/md），
  job 总结里有每条视频的时长、段数、文件大小。
