# 调试与长视频交付

## 开始绘制前

1. 调用 `validate_project(project, quality)`。它不会执行课程脚本、配音或渲染。检查 `state` 和 `warnings`。语法、讲稿、字幕超长等错误先修复。未定义名称、静态书签和分组提示需结合代码判断，动态生成的 ID、分支和辅助模块可能无法静态判断。
2. 对照 `cues` 里的计划长度和相对书签帧安排动作。预估不包含实际动作延长，配音词首要等真实合成。保持 `scene.py` 和 `narration.json` 为入口，允许导入同目录模块。渲染工作目录在任务目录，素材用 `Path(__file__).resolve().parent / "data.json"`。
3. 当前客户端若只列出旧工具，提醒用户更新服务并重启客户端。可在本机项目根目录用 CLI 预检，旧服务不传新版参数。

## 长任务

```json
{"project":"lesson","quality":"preview","voice":false,"wait":false}
```

仅在用户选择无声时使用这个例子。拿到 `queued` 后保存 `job_id`，间隔数秒调用 `get_status`，直到 `succeeded` 或 `failed`。制作期间保持 MCP 客户端开启。Windows 客户端退出时可能终止整个进程树。中途断线先查旧任务，若为 `WORKER_EXIT`，确认中断后用原参数重新提交。绘制按段数计数，合成按帧计数，一段较长不代表卡死。同项目同画质同一时间只能写一个版本。不要自行删除忙碌锁。

## 去哪里查

| 信号 | 下一步 |
|---|---|
| `stage`、`error`、`error_code` | 从 `log` 指向的 build.log 尾部定位场景行号。场景 print 也在这里 |
| `ACTION_OVERRUN` | 动作越过待等待的书签。检查动作开始帧和 `cue.remaining`，提前准备或拆段 |
| `ACTION_EXTENDED` | 动作超出计划至少半秒，本段已自动延长。确认是否需要保留观察时间 |
| `LAYOUT_BOUNDS`、`LAYOUT_OVERLAP` | 根据帧和对象名检查位置、间距、字幕区域 |
| `TimeoutExpired` | 看 `last_progress`、`timeout_seconds` 和阶段耗时。确认还在推进后再为对应阶段增加预算 |
| 构建成功 | `artifacts.timeline` 记录实际帧和动作。核对目标与实际帧只说明计时结果，不代表观察过画面 |

## 修改与交付

只切换字幕时调用 `recompose_video(job_id, burn_subtitles, wait=false)`，轮询新任务号。它沿用旧时间轴、音轨和动画。改了稿子、素材或画质要重新构建。传 `preview_job` 只记录同项目预览的关联，高清制作读取当前工程，不自动删除旧版本。用户指定目录时用 `export_video`，工程副本为当前文件，确认它与目标版本是否一致。
