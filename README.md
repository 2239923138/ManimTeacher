# ManimTeacher

用一份 Manim 场景和一份中文讲稿制作教学动画。程序在本地合成配音，根据发音时长安排关键动作，再从实际渲染帧生成外置字幕。CLI 与 MCP 使用同一条流程。

当前为 Windows 原型。可仅生成动画和字幕，也可使用离线中文语音。仓库提供两个可直接制作的示例。

| 示例 | 适合观察的动画 |
|---|---|
| [跨网段通信的第一跳](examples/ip) | 保留终点 IP，把网关接口的 MAC 复制到帧里 |
| [勾股定理](examples/pythagoras_v2) | 平移四块全等三角形，对比空白面积，再从图形得到公式 |

[开发进度与验证记录](docs/07-progress.md) 汇总当前功能、Skill 创作规则和预览验证结果。

新课用 `from manim_teacher.scene import lesson_text`，例如 `lesson_text("第 3 层 Network Layer", font_size=36)`。板书的中文用宋体（SimSun），英文和普通数字用 Times New Roman。公式保留 LaTeX 默认字体。外挂 ASS 和烧录字幕统一用微软雅黑（Microsoft YaHei）。SRT 由播放器决定字体。预览和成品均使用 Cairo。

## 桌面管理中心

首次使用或从旧版升级时运行 `.\setup.cmd` 安装 Qt 6 依赖并生成快捷方式。项目移动后需重新运行一次安装脚本。双击项目根目录的 `ManimTeacher.lnk` 直接启动无控制台的 `pythonw.exe`，或执行 `.runtime\Scripts\python.exe -m manim_teacher manage`。MCP 客户端也可以调用 `open_settings` 打开本机窗口，无需常驻。拖动顶部可移动窗口，拖动四边或四角可调整大小。

- **视频管理**可按全部、预览、成品筛选。点击「制作成品」会显示课程标题、预览时间和本次预览处理方式。确认后使用最新工程，沿用预览的配音与字幕设置重新渲染 1080p60，始终弹出进度窗。点击「刷新」可查看新成片。
- **用户偏好**可选讲解模式、配音、字幕、进度窗和「成品制作成功后」的处理方式。点击「保存设置」写入本机的 `preferences.local.json`。默认「保留预览」，预览和成品都显示在列表中，包括旧版隐藏的预览。选择「删除预览」后，只有从该预览成功制作成品时，才会将它的输出目录、渲染片段和逐句配音等中间文件移入回收站。制作失败保留预览。更改设置不会清理历史版本。
- **手动删除**时点击「管理」，勾选一个或多个版本，也可全选当前分类。点击「删除」并确认后将所选输出目录移入回收站。切换分类或点击「完成」会清空选择。删除当前版本时，latest.json 回退到同项目同画质的最近可用版本。删除最后一版时移除该指针。保留 examples 中的源码和素材、jobs 制作记录及缓存。若目录中有额外文件，请先移出。
- **资源包**顶部是内置示例。列表只显示已安装的附加资源。点击「安装资源」才会访问 [GitHub 资源目录](https://github.com/2239923138/ManimTeacher/tree/codex/resources)，可下载与当前版本匹配的三个 SVG 示例。安装后，MCP 工具 `list_resources` 返回可用文件路径。右键已安装的资源可卸载并删除本地文件。完整学科扩展包仍在规划中。
- **语音**默认收起 GPT-SoVITS。展开后可导入本地语音包目录、选择语音包和参考语气、试听或刷新列表。试听使用当前选择，点击「保存设置」才会更改制作默认值。
- **关于**按类别显示当前项目目录的文件大小及占比。「清除缓存」仅清理项目 cache/uv 下的安装缓存和 cache/voice 下的逐句语音缓存，保留 Python 和语音模型。清理后安装依赖可能需要重新下载，配音需要重新合成。统计包含运行环境、缓存和制作记录，按路径累加逻辑字节，跳过重定向目录。硬链接和磁盘压缩会使结果与实际磁盘分配量不同。

Agent 在写稿前先调用 get_preferences，当前对话明确要求优先，临时覆盖不回写。默认 voice 为 ask。只写文案时不询问配音。制作视频时若未选择语音，MCP 返回 needs_input，确认后显式传入 voice 布尔值。选 off 或 on 则使用保存的默认值。教学模式由 Skill 处理。命令行无交互时 ask 采用仅字幕。

### 课程标题

在 `examples/<project>/narration.json` 顶层填写 `title`（如「跨网段通信的第一跳」），视频管理、制作成品确认框和制作进度窗会显示该标题。修改后在视频管理中点击「刷新」，同一工程的已有视频也会更新显示，无需重新渲染。讲稿缺失或标题为空时，优先显示制作时保存的标题，再回退到工程 ID。文件和目录名称保持不变，调用 `build_video` 仍使用工程 ID。

### 制作进度窗

MCP 开始制作时默认弹出置顶进度窗，单次可传 `show_progress=false`，CLI 同样继承偏好，可加 `--progress` 或 `--no-progress`。窗口按顺序向上滚动，当前步骤在中间，上下两行显示上一步和下一步。关闭窗口不取消任务。仅在服务与用户共享交互桌面时可见。

横条显示当前步骤的进度。配音和绘制动画按完成段数推进，合成按 FFmpeg 输出帧数推进。耗时很短的步骤也会从空到满，依次播完。右上角圆环按本次任务各步骤的权重估算总体进度，不能直接用来推算剩余时间。保存成功后显示 100%，圆环变成勾并浮现「完成」，随后窗口自动收起。后台制作无需等待界面动画。

![制作进度窗依次展示配音、绘制、字幕、混音、合成和保存，最后画出完成勾](docs/assets/progress-window.gif)

动图使用模拟进度驱动实际 Qt 窗口。更新源码后，已在运行的 MCP 服务需重启才能加载新版制作流程。也可以运行 `.runtime\Scripts\python.exe -m manim_teacher build ip --mode silent --no-burn --progress`，制作一份带进度窗的无声预览。

## 快速开始

准备 Windows x64、[uv](https://docs.astral.sh/uv/)、可从 PATH 访问的 LaTeX 和 dvisvgm，以及微软雅黑。推荐 TeX Live。下载并解压源码，在项目根目录运行 PowerShell 命令。

~~~powershell
.\setup.cmd
.runtime\Scripts\python.exe -m manim_teacher build ip
~~~

也可以直接制作无配音、外挂字幕的勾股定理预览。运行后在 `output/pythagoras_v2/preview/latest.json` 查看文件路径。

~~~powershell
.runtime\Scripts\python.exe -m manim_teacher build pythagoras_v2 --mode silent --no-burn
~~~

安装脚本创建本地 Python 3.12 环境，无声制作无需语音模型。配音使用独立的 [GPT-SoVITS 环境](#语音与同步)。`setup.cmd --voice` 仅额外检查本机语音环境并列出语音包，不自动安装 GPU 依赖或下载模型。

默认生成 480p15 预览。打开 output/ip/preview/latest.json 查看当前产物路径。每次制作都在独立子目录，失败保留上一版。将 final.mp4 和 final.ass 放在同一文件夹，使用支持 ASS 的播放器（例如 mpv）。若未自动加载，把 ASS 拖入播放器。播放器覆盖样式或缺少字体时外观可能改变。兼容用的纯文本 SRT 放在 compatibility 子目录，避免播放器误选。只分享单个文件且需保证字幕可见时使用 --burn。

~~~powershell
.runtime\Scripts\python.exe -m manim_teacher build ip --mode gpt-sovits --speaker 派蒙 --tone 说话
.runtime\Scripts\python.exe -m manim_teacher build ip --burn
.runtime\Scripts\python.exe -m manim_teacher build ip --mode silent
.runtime\Scripts\python.exe -m pytest -q
.runtime\Scripts\python.exe tests/mcp_ip.py
~~~

最后一条需要语音包，会启动本机 MCP 客户端，实际制作一份视频并查询状态。可选 --mode mock 仅生成测试音。--quality final 单独生成 1080p60。

## MCP 与 Skill

在支持 stdio 的客户端中注册下列配置，将示例目录替换为解压目录。若宿主不接受 cwd，请在项目目录启动服务或按宿主文档设置工作目录。安装脚本不会改动全局客户端配置。

~~~json
{
  "mcpServers": {
    "manim-teacher": {
      "command": "C:/Projects/ManimTeacher/.runtime/Scripts/python.exe",
      "args": ["-m", "manim_teacher.server"],
      "cwd": "C:/Projects/ManimTeacher"
    }
  }
}
~~~

安装或升级时，完整复制 [manim-teacher 技能目录](skills/manim-teacher) 到客户端识别的技能目录中，保留 `SKILL.md` 与 `references/` 的相对位置。如果旧版附有本机工程路径，更新后保留该配置。客户端还须能写入同一工程的 examples 目录。

创作新课时，Skill 根据[分镜与动作示例](skills/manim-teacher/references/visual-storytelling.md)设计能看出因果关系的动作，再按[强调与时间轴示例](skills/manim-teacher/references/focus-and-timing.md)安排提问、停顿、圈选和揭晓。无配音时也可以用书签让动作跟上字幕。直接构建已有工程会执行现有场景；更新 Skill 后如需改变旧课的分镜，请让 Agent 修改场景和讲稿。

示例请求为 `build_video({"project":"ip","voice":true,"speaker":"派蒙","tone":"说话"})`。省略 `subtitles` 时使用提交时的偏好，传 `true` 烧录，传 `false` 外挂 ASS。可用 `get_status` 读取 job_id 对应的记录。

仅运行可信的场景脚本。构建会在本机执行 Python。新课复制 [示例](examples/ip) 到 examples 下独立子目录。只改本机渲染路径时在 examples/config.local.json 填写 python 和 tex_bin，避免提交个人路径。运行期间保留 jobs 中的逐句音频和诊断信息。

## 长课、预检与重新合成

升级后重启 MCP 服务并刷新客户端工具列表，同时复制完整的 Skill 目录。新版兼容原来的同步调用。普通预览仍是 480p15，强调画面精致和动作流畅时也先做预览。

| 操作 | MCP 调用示例 |
|---|---|
| 写完脚本，估计段长和书签位置 | `validate_project({"project":"ip"})` |
| 只提交一次，立即得到任务号 | `build_video({"project":"ip","voice":false,"wait":false})` |
| 用返回的任务号查询 | `get_status({"job_id":"<job_id>"})` |
| 用旧时间轴、纯动画及配音改出烧录版 | `recompose_video({"job_id":"<job_id>","burn_subtitles":true,"wait":false})` |
| 导出播放文件到新子目录 | `export_video({"job_id":"<job_id>","destination":"D:/Courses"})` |

CLI 提供相同入口。在下方命令中用实际任务号替换占位符。

~~~powershell
$py = '.runtime\Scripts\python.exe'
& $py -m manim_teacher validate ip
& $py -m manim_teacher build ip --mode silent --no-wait --no-progress
$job = '替换为已完成或正在制作的任务号'
& $py -m manim_teacher status $job
# 确认原任务成功后，切换到烧录字幕并导出新版本
$new = & $py -m manim_teacher recompose $job --burn | ConvertFrom-Json
if ($new.state -eq 'succeeded') {
    & $py -m manim_teacher export $new.job_id --destination D:/Courses --include-source
}
~~~

- 预检不执行课程脚本。返回无声估算、字幕长度检查和静态诊断。辅助函数、动态 ID 及部分第三方符号仍需运行确认。用 [时间控制](skills/manim-teacher/references/focus-and-timing.md) 中的 `cue.remaining("mark", pad=0.2)` 分配时间，用 [布局检查](skills/manim-teacher/references/manim-pitfalls.md) 检查关键状态。中英混排可在讲稿顶层或单段选择 `"reading_mode":"mixed"`。
- 后台任务先返回 `queued`，每隔数秒查询，直到 `succeeded` 或 `failed`。制作期间保持客户端开启。断线后凭原任务号续查。每个任务独立启动进程，同工程同画质忙时返回失败，不排队重试。宿主若终止整个进程树，任务可能中断，Windows 新版构建锁随进程退出释放，详见 [服务协议](docs/03-service.md)。
- 以制作结果的 `burn_in` 为准。重新合成仅适用于仍保留完整母版的历史版本。字幕文字和切换点来自原时间轴，字体来自当前配置。源文件改动需要重新构建。高清请求可传 `preview_job` 或 CLI 的 `--preview-job` 关联同工程预览，仍使用当前源码和本次选择的参数，保留预览。
- 导出目录为绝对本机路径，自动新建以工程、画质和任务号命名的子目录，已有同名目录时拒绝覆盖。默认提供 MP4、ASS 和兼容 SRT。可选 `include_source=true`，同时复制当前工程的 Python、JSON、SVG、PNG、JPEG、CSV、NPY 文件到 `current-source`，跳过隐藏文件、Python 缓存和 `*.local.json`。不含历史源码快照、外部引用或模型。
- [连续动作示例](skills/manim-teacher/references/continuous-animation.md) 演示曲线和实时读数。[排错指南](skills/manim-teacher/references/debugging.md) 说明静态诊断、日志与警告。运行 `.runtime\Scripts\python.exe tests/mcp_long.py` 可在临时目录实测低清后台制作、切换字幕与导出。

## 语音与同步

启用配音后使用 [GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS)，默认选择「派蒙 · 正常说话」。配音开关沿用「用户偏好」。`get_preferences` 返回 `engine`、`voice_runtime`、`voice_packs`、`speaker` 和 `tone`。临时指定语音包和语气时，使用列表中的原始名称。选择其他包但省略语气时优先用「说话」，否则取该包首条。旧引擎的预览转成品时改用已保存的 GPT-SoVITS 设置。重新合成已有母版仍复用原音轨。

- 本机默认在 `cache/gsv`，可用 `MT_GSV_HOME` 指向同样结构的独立目录。目录中需要 `env/Scripts/python.exe` 和 `GPT-SoVITS-main/`。按上游说明在独立环境准备推理依赖与共享模型，包括中文 RoBERTa、HuBERT、G2PW、fastText 和 Pro 系列需要的说话人模型。把 FFmpeg 放在上游根目录或加入 PATH。中英混读需 g2p-en、wordsegment 和 `nltk_data` 下的 cmudict、averaged_perceptron_tagger、averaged_perceptron_tagger_eng 数据。管理中心只检查关键文件，能否推理以实际试听为准。
- 导入可信的本地文件夹，每个文件夹放一对配套的 `.ckpt` 和 `.pth` 权重，旁边或「参考音频」子目录中放 3 至 10 秒的 PCM WAV，按 `语气-台词.wav` 命名。语音包保存在 `voice_models/GPT-SoVITS/音色名/`，模型和录音不随源码发布。首次试听需要加载模型。每次制作只为未缓存的讲稿加载一次，使用 CUDA 半精度或 CPU 单精度。合成结果重采样为 48 kHz 单声道，讲稿不上传。
- 每段使用实际 PCM 时长。段内的动作书签和分句字幕暂按文字位置估算，返回 `sync_level=estimated` 和警告。没有段内标记时为 `pcm`。精确词首定位待实现。

## 设计与开发

[开发规格书](DEVELOPMENT.md) · [教学分镜](docs/01-creative.md) · [时间轴](docs/02-timeline.md) · [制作服务](docs/03-service.md) · [验收清单](docs/04-acceptance.md) · [同步实验](docs/05-sync.md) · [资源包与语音管理](docs/06-packages.md)

设计稿中包含候选接口和早期实验，当前用法以本页和示例为准。

