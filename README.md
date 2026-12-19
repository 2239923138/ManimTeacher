# ManimTeacher

用一份 Manim 场景和一份中文讲稿制作教学动画。程序在本地合成配音，根据发音时长安排关键动作，再从实际渲染帧生成外置字幕。CLI 与 MCP 使用同一条流程。

当前为 Windows 原型。示例只讲跨网段通信的第一跳，便于比较音色、字幕与动作同步。首版管理界面规划仅包含资源包与语音选择，尚未实现。

## 快速开始

准备 Windows x64、[uv](https://docs.astral.sh/uv/)、可从 PATH 访问的 LaTeX 和 dvisvgm，以及微软雅黑。推荐 TeX Live。下载并解压源码，在项目根目录运行 PowerShell 命令。

~~~powershell
.\setup.cmd
.runtime\Scripts\python.exe -m manim_teacher build ip
~~~

安装脚本创建本地 Python 3.12 环境并下载校验模型和两种音色（约 340 MB，另需 Python 依赖）。已用其他版本创建过 .runtime 时请改用全新目录。语音推理默认走 CPU，制作时不上传讲稿。工程路径含空格时，客户端的命令和参数应分开填写。

默认生成 480p15 预览。打开 output/ip/preview/latest.json 查看当前产物路径。每次制作都在独立子目录，失败保留上一版。将 final.mp4 和 final.ass 放在同一文件夹，使用支持 ASS 的播放器（例如 mpv）。若未自动加载，把 ASS 拖入播放器。播放器覆盖样式或缺少字体时外观可能改变。兼容用的纯文本 SRT 放在 compatibility 子目录，避免播放器误选。只分享单个文件且需保证字幕可见时使用 --burn。

~~~powershell
.runtime\Scripts\python.exe -m manim_teacher build ip --speaker zm_010
.runtime\Scripts\python.exe -m manim_teacher build ip --burn
.runtime\Scripts\python.exe -m manim_teacher build ip --mode silent
.runtime\Scripts\python.exe -m pytest -q
.runtime\Scripts\python.exe tests/mcp_ip.py
~~~

最后一条会启动本机 MCP 客户端，实际制作一份视频并查询状态。可选 --mode mock 仅生成测试音。--mode windows 供已安装 Microsoft Huihui Desktop 的机器做兼容对照。--quality final 单独生成 1080p60。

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

将 [manim-teacher 技能目录](skills/manim-teacher) 复制到客户端识别的技能目录中。客户端还须能写入同一工程的 examples 目录。示例请求为 `build_video({"project":"ip","speaker":"zf_001"})`。默认外置，显式传 `subtitles: true` 兼容旧版烧录参数。可用 `get_status` 读取 job_id 对应的记录。

仅运行可信的场景脚本。构建会在本机执行 Python。新课复制 [示例](examples/ip) 到 examples 下独立子目录。只改本机渲染路径时在 examples/config.local.json 填写 python 和 tex_bin，避免提交个人路径。运行期间保留 jobs 中的逐句音频和诊断信息。

## 语音与同步

默认 [Kokoro 1.1 中文](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh) 女声 zf_001，可切换男声 zm_010。[ONNX 权重及音色文件](https://huggingface.co/onnx-community/Kokoro-82M-v1.1-zh-ONNX) 由安装脚本按固定版本下载，仓库不分发权重。中文发音使用 [Misaki](https://github.com/hexgrad/misaki)。模型、依赖及字体各自适用上游许可。

当前语音按模型给出的发音单元时长定位书签。首版标记须落在中文词首，数字在 spoken_text 中写出读法，支持 IP、MAC、TCP。多音字与实际词首仍需试听验证。预览和正式版分别取整到帧。完整渲染缓存、异步队列、图形管理中心与扩展包下载仍在规划中。

## 设计与开发

[开发规格书](DEVELOPMENT.md) · [教学分镜](docs/01-creative.md) · [时间轴](docs/02-timeline.md) · [制作服务](docs/03-service.md) · [验收清单](docs/04-acceptance.md) · [同步实验](docs/05-sync.md) · [资源包与语音管理](docs/06-packages.md)

设计稿中包含候选接口和早期实验，当前用法以本页和示例为准。

