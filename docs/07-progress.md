# 开发进度与中文 TTS 测试交接

更新于 2026-12-19 · [运行说明](../README.md) · [同步实验](05-sync.md) · [资源包设计](06-packages.md)

## 下一步先做什么

管理中心的界面改版先告一段落。下一轮先比较中文语音的连贯性和 8 GB 显存下的生成速度。先交付可直接比较的 WAV 和实测数据，由使用者试听，再决定是否更换默认引擎。现阶段不需要为比较音色反复渲染视频。

当前基线是 **Kokoro 中文 1.1**，通过 ONNX Runtime 在 CPU 上推理，支持女声 `zf_001` 和男声 `zm_010`。之前的反馈是部分语句听起来像逐字念，现有 IP 示例的教学节奏和画面同步可以保留。Windows Huihui 仅作历史对照。GPT-SoVITS、IndexTTS2、CosyVoice 都是待测候选，目前没有本项目的性能排名，也没有确定替换方案。

## 当前已实现

- **制作流程**　CLI 与 MCP 共用 `build_video`。配音可选，无声时按阅读时长安排字幕和动画。默认导出同名外挂 ASS，保留 SRT，可选烧录。示例 [examples/ip](../examples/ip) 只讲跨网段通信的第一跳。
- **教学偏好**　Agent 先读 `get_preferences`，对话中的明确要求优先。按需提问最多两轮，也可直接制作或只写文案。默认制作前询问是否配音。只写文案时跳过语音选择。不保存个人知识档案。
- **桌面端**　Qt Quick 管理中心默认显示视频管理，支持分类筛选、预览转 1080p60 成品、勾选多项后批量移入回收站和「关于」页缓存清理。详见[版本管理与清理规则](06-packages.md#4-管理中心-ui)。另有偏好下拉框、已安装资源列表、按语音包展开的同文试听和磁盘占用图。只有设置实际变化时才提示保存。列表悬停不再产生灰色底纹。制作进度窗可关闭，后台任务继续运行。Windows 安装脚本生成无控制台快捷方式。
- **资源**　点击安装才读取 [GitHub 资源目录](https://github.com/2239923138/ManimTeacher/tree/codex/resources)。当前固定到提交 `d8d16b4`，支持三个经过大小和 SHA-256 校验的 SVG 示例。右键卸载会删除未被修改的已安装副本。MCP 通过 `list_resources` 查询。完整学科扩展包仍待开发。
- **验证记录**　27 项自动化测试通过，覆盖时间轴、偏好、150% 缩放下的桌面交互和资源管理。独立短工程已跑通预览转成品，通过渲染日志和时间轴确认 1080p60。该次测试替换了弹窗启动函数，置顶和动画由离屏 Qt 测试单独覆盖。系统回收站和 uv 清理命令均使用独立临时目录实测。另在临时目录实测了三个资源的 GitHub 下载、校验与卸载。已有一次 Kokoro 女声的 480p15 IP 预览成功记录，时长约 45.53 秒，使用外挂字幕。该次构建命中了语音缓存，不能用作推理速度基准。

从仅含仓库文件的目录运行测试时，预期有 26 项通过、1 项跳过。`tests/test_sync.py` 中的 `test_published` 依赖已生成的 IP 预览清单，首次构建后再运行即可覆盖这一项。

## 语音与同步的交接点

1. [timing.py](../manim_teacher/timing.py) 的 `prepare` 读取讲稿，区分显示文本 `text` 和朗读文本 `spoken_text`。没有显式 `captions` 时，`auto_captions` 根据标点和长度规划短字幕，显示稿和朗读稿不匹配时可能保留整段。
2. [kokoro.py](../manim_teacher/kokoro.py) 的 `synthesize` 对每个 cue 的朗读文本整体合成一次，多个字幕段共用连续波形。跨 cue 仍分次合成。当前通过模型输出的音素时长定位短句和动作书签，统一到 48 kHz 单声道 PCM。尚未独立测量实际发音词首误差。
3. [scene.py](../manim_teacher/scene.py) 用 `narrate` 和 `wait_until` 编排动作，[pipeline.py](../manim_teacher/pipeline.py) 按实际写出的帧生成时间轴、字幕和混音。若新模型只返回波形，需要另测中文强制对齐。保留原始连续音频，记录书签来源和失败项，避免用字符比例代替真实词首测量。
4. [preview.py](../manim_teacher/preview.py) 提供统一试听文案和现有合成入口。当前可选音色也写在 `preferences.py`、`models.py` 和 `views/Voices.qml`，接入正式引擎时再联动调整。

## 下一轮可复现的测试

在项目根目录使用 PowerShell。新环境先运行 `.\setup.cmd --voice`。已有环境可直接校验本地 Kokoro 文件并试听。下面两条试听命令会播放声音。

~~~powershell
$py = '.runtime\Scripts\python.exe'
& $py -c "from manim_teacher.models import prepare; prepare()"
& $py -m manim_teacher.preview zf_001
& $py -m manim_teacher.preview zm_010
~~~

统一短文为「你好，欢迎来到今天的课堂。让我们从一个简单的问题开始，一步一步找到答案。」另用 [IP 讲稿](../examples/ip/narration.json) 的 `ask`、`choice`、`end`、`first` 和 `recap` 检查疑问语气、长句停顿、IP/MAC 的读法及重复词定位。加入一段包含多个短句的连贯讲解，保留各候选实际使用的朗读文本和音色配置。

- 给候选模型使用独立环境。记录版本、精度、是否使用参考音频及其授权来源。对照测试保持文本、音量和语速尽量一致。
- 把模型加载、首次推理、热启动推理分开计时。热启动保持模型已加载，关闭成品音频缓存，至少重复三次。记录生成秒数、音频秒数、实时率（推理秒数除以音频秒数）、峰值显存、是否溢出及回退方式。下载时间单列。
- 先听连贯性、停顿和术语读法，再检查「网关」和第二个「目的」等词首。保留一份无声回归。只有入选模型才需要继续做端到端 IP 低清预览。详细指标见[同步实验](05-sync.md)。

~~~powershell
& $py -m pytest -q
& $py -m manim_teacher build ip --mode silent --no-burn
& $py -m manim_teacher build ip --mode kokoro --speaker zf_001 --no-burn
~~~

查看 `output/ip/preview/latest.json` 获取最近一次成功构建的产物路径。逐次记录在 `jobs/<job_id>/`。模型权重、缓存、个人偏好、试听音频和视频产物均留在本地。
