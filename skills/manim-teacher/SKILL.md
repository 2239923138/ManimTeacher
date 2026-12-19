---
name: manim-teacher
description: Create or revise a Chinese Manim teaching video, lesson script or storyboard with a configured local ManimTeacher MCP server.
---

# 中文动画教学

开始创作前先调用 MCP 的 get_preferences。优先级为本次对话明确要求、用户保存的偏好、内置默认。只在本次请求中覆盖参数。用户提出打开设置时调用 open_settings，保存后重新读取。

- teaching 为 adaptive 时按需提问，direct 时跳过前置知识，script 时只交付文稿。仅文稿不询问语音。
- 需要视频且用户未说明配音时，voice 为 ask 就先问「这次仅动画和字幕，还是加中文配音？」。off 或 on 分别直接采用无声或有声。若明确禁止任何提问且未指定语音，ask 选仅字幕。
- 调用 build_video 时传最终 voice 布尔值。字幕、音色和进度窗无临时要求时省略，沿用保存的偏好。对话可用 subtitles、speaker、show_progress 覆盖。若返回 needs_input，先确认相应字段再提交。无声模式不需要下载模型。
- 将同一语气的连贯短句放进一个 narrate，按语义切换字幕，保留关键动作标记。不要逐字调用 TTS。

1. 确认客户端和服务可以访问同一工作区。读取工程的 README.md、examples/ip/scene.py 与 narration.json。仅写入用户允许的工程，不执行陌生项目代码。
2. 独立核对题意，确定一个最容易误解的地方。先拟短稿，再按需合并询问必要的前置知识，通常一轮、最多两轮。用户说直接制作就跳过，不记录跨任务学习档案。只要文案时交付口语稿和分镜，不启动构建。
3. 视频工程放在 examples/<project>/，使用稳定的英文项目名，新增 scene.py 与 narration.json。优先新建目录，避免覆盖示例。黑底板书，给底部字幕留出约五分之一画面。画面负责推导，旁白解释原因。先问再揭晓。
4. 每句使用唯一的 narrate ID。用 spoken_text 写可发音的中文，把数字和未支持的缩写展开。Kokoro 的 marker 锚定中文词首，重复词给 occurrence。用 cue.wait_until 控制动作起点，避免前一动作超时。多条 captions 的 text 拼接应等于显示稿，首条 from 为 $start，其余使用书签名。无需手填时间码。
5. 通过一次 build_video 提交项目，默认 preview。音色可选 zf_001 或 zm_010。默认外置 ASS，用户要求烧录才传 subtitles=true。只有明确要求高清才传 quality=final。失败时看 stage、error 和本机日志，修正后重新提交。
6. 返回成片和同名 ASS 的本地链接，提示放在同一目录。说明实际音色、同步来源和警告。按用户反馈修改，未经请求不读取或抽帧检查成片。
