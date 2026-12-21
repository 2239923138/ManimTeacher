"""Stage history, measured counters and relative work for the progress window."""

import json
import os
from pathlib import Path

STAGES = {
    "validating": "检查项目",
    "reusing": "读取历史母版",
    "voicing": "生成配音",
    "reading": "计算阅读时长",
    "rendering": "绘制动画",
    "timing": "对齐时间轴",
    "subtitling": "生成字幕",
    "mixing": "混合音轨",
    "composing": "合成视频",
    "publishing": "保存文件",
}


def alive(pid):
    if os.name != "nt":
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True
    import ctypes
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x100000, False, pid)
    if not handle:
        return False
    try:
        return kernel.WaitForSingleObject(ctypes.c_void_p(handle), 0) == 258
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))


def label(stage, state):
    if stage == "composing" and state.get("burn_in"):
        return "合成并烧录字幕"
    if stage == "voicing" and state.get("mode") == "mock":
        return "生成测试音"
    return STAGES.get(stage, "准备制作")


def window_steps(state):
    """Replay entered stages in order. Only the upcoming rows are predictions."""
    active = state.get("stage", state["state"])
    mode = state.get("mode")
    if not mode and active in ("voicing", "reading"):
        mode = "silent" if active == "reading" else "gpt-sovits"
    weights = {"validating": 4}
    if state.get("reuse_job"):
        weights.update(reusing=6, subtitling=3, composing=20 if state.get("burn_in") else 4,
                       publishing=3)
    elif mode:
        if mode == "silent":
            weights["reading"] = 2
        else:
            weights["voicing"] = 26
        weights.update(rendering=72, timing=2, subtitling=3)
        if mode != "silent":
            weights["mixing"] = 3
        weights.update(composing=20 if state.get("burn_in") else 4, publishing=3)

    entered = state.get("stages")
    if not entered:
        # A running MCP server may still be writing the previous status format.
        plan = list(weights)
        if active == "succeeded":
            entered = plan
        elif active in plan:
            entered = plan[:plan.index(active) + 1]
        else:
            entered = ["validating"]
    order = entered + [key for key in weights if key not in entered]
    total = sum(weights.get(key, 1) for key in order)
    if state["state"] in ("failed", "succeeded"):
        order = entered
    rows = []
    offset = 0
    for key in order:
        weight = weights.get(key, 1)
        rows.append(dict(
            key=key, label=label(key, state), start=offset / total, span=weight / total,
        ))
        offset += weight
    return rows, len(entered) - 1


def encoded_frames(path):
    # FFmpeg appends key=value records. Ignore an incomplete last line.
    with path.open("rb") as stream:
        size = stream.seek(0, 2)
        stream.seek(max(0, size - 4096))
        lines = stream.read().split(b"\n")
    for line in reversed(lines[:-1]):
        if line.startswith(b"frame="):
            return int(line[6:])
    return 0


def report(folder, stage, done, total):
    # Child processes never modify the parent status file.
    try:
        target = Path(folder) / (stage + ".progress")
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps([done, total]), encoding="utf8")
        tmp.replace(target)
    except OSError:
        pass


def details(folder, state):
    stage = state.get("state")
    if stage not in STAGES:
        return state
    done = total = None
    if stage in ("voicing", "rendering"):
        try:
            done, total = json.loads(
                (folder / (stage + ".progress")).read_text(encoding="utf8")
            )
        except (ValueError, OSError):
            done, total = None, None
    elif stage == "composing" and state.get("total_frames"):
        total = state["total_frames"]
        try:
            done = min(total, encoded_frames(folder / "composing.progress"))
        except (ValueError, OSError):
            done = 0
    return dict(state, progress=dict(label=label(stage, state), done=done, total=total))
