# MCP、CLI 与制作服务

## 一次请求的边界

AI 写完源文件后提交 build_video。服务内部完成校验、TTS、时长清单、Manim、时间轴、字幕、音频、FFmpeg、产物发布。服务不需要调用大语言模型。正常路径中没有让 AI 再去读取 SRT、逐句合成、手算时长或手工拼命令的步骤。

## 后台任务与超时

`build_video` 与 `recompose_video` 默认等待完成。传 `wait=false` 后由独立进程制作。保存返回的任务号，调用 `get_status` 查询。初始 `queued` 表示已提交，未获得该画质的写入锁时会失败。服务重启后可查询落盘记录。制作中不要修改项目文件。宿主强制关闭进程树或机器重启时无法自动续渲，若状态为 `WORKER_EXIT`，检查任务日志，确认中断后重新提交。Windows 制作锁以独占临时文件 `.busy` 实现，进程退出时系统自动释放。旧版和管理操作可能使用同名目录，确认没有活动任务后再处理残留目录。

每个子进程单独计时。默认预算至少 900 秒，配音取预计阅读总时长的 6 倍，绘制按计划段长含停顿取 3 倍（15 FPS）或 6 倍（60 FPS），合成取实际时间轴的 3 倍。预算只是保护上限，不是预计耗时。MCP 可传 `timeouts={"rendering":3600,"composing":1200}`，CLI 用 `--rendering-timeout 3600 --composing-timeout 1200`，语音对应 `voicing`。也可在 examples/config.local.json 顶层加入 `timeouts`，单次请求按阶段覆盖，单位为正整数秒。

`elapsed_seconds` 记录总耗时，`stage_seconds` 记录各阶段耗时，发布计时截止到产物移入版本目录。超时返回 `timeout_seconds` 和 `last_progress`。绘制进度单位为段，合成进度单位为帧。查看 `jobs/<job_id>/build.log` 可定位具体出错代码。

## 当前制作进度协议

`build_video` 确定配音选项并创建任务后，在检查项目时按偏好启动进度窗。若返回 `needs_input`，尚未开始制作。Agent 写稿、调用 `get_preferences` 和查询 `get_status` 都不会启动进度窗。

[制作核心](../manim_teacher/pipeline.py)将当前状态写入 `jobs/<job_id>/status.json` 的 `state`，用 `stages` 按顺序保留已进入的阶段。无声任务经过 7 步，配音任务经过 8 步。历史母版重合成只经过 validating、reusing、subtitling、composing、publishing 五步。

| 阶段 | 何时执行 | 进度来源 |
|---|---|---|
| `validating` 检查项目 | 全部 | 检查完成 |
| `reusing` 读取历史母版 | 重合成 | 校验并复制纯动画、时间轴及已有音轨 |
| `reading` 计算阅读时长 | 无声 | 估算完成 |
| `voicing` 生成配音 | 新构建启用语音或测试音 | 已完成段数 / 讲稿总段数 |
| `rendering` 绘制动画 | 新构建 | 已绘制段数 / 讲稿总段数 |
| `timing` 对齐时间轴 | 新构建 | 渲染结果校验完成 |
| `subtitling` 生成字幕 | 全部 | SRT 和 ASS 写入完成 |
| `mixing` 混合音轨 | 新构建启用语音或测试音 | 混音完成 |
| `composing` 合成视频 | 全部，烧录字幕也在此步执行 | FFmpeg 已输出帧数 / 时间轴总帧数 |
| `publishing` 保存文件 | 全部 | 文件和版本指针写入成功 |

`get_status` 在制作期间返回 `progress.label`、`progress.done` 和 `progress.total`。没有计数时，后两项为 `null`。任务成功后 `state` 为 `succeeded`，失败时为 `failed`，并由 `stage` 指明失败位置。终态保留 `stages`，不再附加临时计数。

[进度窗](../manim_teacher/views/Progress.qml)按阶段历史补播，窗口显示可能略晚于任务状态。右上角的百分比由[阶段权重](../manim_teacher/progress.py)和当前横条的填充比例计算，启用配音和烧录字幕会改变权重。MCP 无需等待窗口播完动画即可返回结果。

## 早期设计与候选接口

建议把 Python 核心、MCP 适配层和命令行分开。MCP 负责参数、返回值与进度通知，CLI 便于脱离 AI 调试和批处理。两者共享相同配置解析、缓存和错误语义。Windows 本地可先做 stdio，协议输出与诊断日志分离。

~~~text
manim_teacher/
  pipeline.py          负责编排与可恢复任务
  scene.py             TeachingScene 与时间轴记录
  config.py            配置合并、校验、环境探测
  voice/               无声估时、测试音频、本地及在线适配器
  subtitles.py         SRT、ASS 与样式
  render.py            Manim 子进程
  compose.py           音频与 FFmpeg 合成
  cache.py             缓存键、清单、失效判断
  cli.py / server.py   CLI 和 MCP 入口
~~~

### 最小请求与返回示意

~~~json
{"project":"ip","quality":"preview","voice":false,"subtitles":true}
~~~

project 解析到配置项目根下的目录。quality 缺省 preview，voice 与 subtitles 不传则继承配置。配置好语音后普通请求只要传 project。CLI 拟用 `manim-teacher build ip --quality preview`。下面表示接口目标，路径与时长均为示意。

~~~json
{
  "job_id":"demo-001","state":"succeeded","quality":"preview",
  "artifacts":{"final":"output/ip/preview/final.mp4","silent":"output/ip/preview/silent.mp4","srt":"output/ip/preview/subtitles.srt","ass":"output/ip/preview/subtitles.ass","timeline":"output/ip/preview/timeline.json"},
  "voice_used":false,"warnings":[],"cache_hits":[],"duration_seconds":12.0
}
~~~

正式实现返回可点击的本机绝对路径。长任务默认支持等待完成与进度通知。如客户端超时限制需要异步，返回 job_id，由 get_status 取回结果。查询状态不应重新触发构建。状态与日志落盘，断线后能查。任务结束以合成退出码和产物发布成功为准。

| 工具 | 设计范围 |
|---|---|
| build_video | 核心入口，自动判断复用与重建 |
| get_status | 当前阶段、句数、渲染进度、警告、最终产物或错误 |
| rebuild_video | 可选便捷入口，支持 changed 和强制刷新指定阶段。变更提示不能覆盖真实依赖判断 |
| get_config / set_config | 读取脱敏配置，修改可管理字段，区分全局与项目 |
| cancel_job / list_projects / create_project | 后续按需要实现。取消清理本次临时文件，保留上次成功产物 |

render_preview、render_final、generate_subtitles、generate_voice、sync_timeline、compose_video、update_subtitles 可先保留为内部阶段与调试子命令。无需暴露一长串必须按序调用的工具。

### 配置与执行

配置优先级从低到高为内置默认、用户全局、项目配置、本次请求。示例见 [config.json](../examples/config.json)。分开记录请求值与实际采用值。音色、语速、字体、字幕位置、停顿、分辨率、缓存策略全都可集中调整。密钥仅通过环境或凭据存储读取，日志脱敏。

- 任务排队和取消属于后续候选功能。已支持的阶段见[当前制作进度协议](#当前制作进度协议)。
- 失败返回 stage、error_code、cue_id、简短原因、日志路径、是否可重试。引擎网络超时有限重试。输入错误直接给出可定位信息。单句失败后可复用已成功音频。
- Manim 场景会执行 Python。仅在可信工作区运行授权项目。规范化路径，阻止越界与误覆盖。子进程用参数列表，避免字符串拼接与 shell 注入。FFmpeg 滤镜内部路径另行转义，优先在任务工作目录使用短相对文件名，覆盖中文与带空格路径。
- 语音在线服务会收到朗读文本。用户明确选择并配置后按既定规则使用，避免反复询问。默认不上传源代码、截图或其他文件，不把凭据写进样例。
- 同项目同档位加任务锁。每次工作写入独立临时目录，成功后原子发布清单与产物，失败不覆盖最近可用版本。保留 preview 与 final 两套输出。

### 输出与缓存

~~~text
projects/ip/
  scene.py
  narration.json
  assets/
  project.json                  可选项目覆盖
output/ip/
  preview/                      final 档位为并列目录
    silent.mp4                  纯动画
    narration.wav               启用配音时生成
    subtitles.srt
    subtitles.ass
    timeline.json
    manifest.json               配置摘要、依赖、版本、警告与产物
    final.mp4                   默认给用户的文件
  final/
cache/voice/                    单句缓存，可跨画质复用
jobs/<job_id>/                  状态、日志、临时文件
~~~

缓存按内容与依赖判断。语音键含归一化朗读文本、引擎与模型版本、声音、语速、音调、发音词典、音频参数与标记请求。画面键含场景及依赖脚本、素材、实际影响动画的时间计划、帧率、分辨率、渲染器与字体。字幕键含显示文本、样式和真实时间轴。合成键含各轨内容和编码设置。无法确定依赖时保守重建。缓存缺失或损坏按未命中处理。

| 修改 | 配音 | Manim | 其他 |
|---|---|---|---|
| 只改字幕颜色、字号或 display_text | 复用 | 布局和时间不变可复用 | 重新生成相关字幕，烧录时重新合成 |
| 修改某个图形 | 复用 | 重画 | 重新取得时间轴并合成 |
| 修改一句朗读 | 仅该句 | 时间计划改变时重画 | 重排后续时间和音轨，刷新字幕 |
| 换音色或语速 | 重新生成受影响句 | 时长影响画面时重画 | 重建音轨和成片 |
| 预览转高清 | 复用 | 按 60 FPS 重画 | 重新量化时间并合成，保留预览 |
| 关闭烧录字幕 | 复用 | 复用 | 用纯动画与配音重新封装 |
| 修改等待时长或句内标记 | 内容一致可复用 | 按新时间计划重画 | 刷新时间轴及成片 |

第一版可以整场重渲染，先保证单句语音缓存和纯字幕修改跳过绘图。后续才考虑分场景或片段复用。注意 Manim 自身的缓存跳过路径也必须能生成完整时间记录。

