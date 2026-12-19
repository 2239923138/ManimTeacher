"""Progress is measured in completed utterances, not elapsed wall time."""

import json
from pathlib import Path

STAGES = {
    "validating": "检查项目",
    "voicing": "生成配音",
    "reading": "计算阅读时长",
    "rendering": "绘制动画",
    "timing": "对齐时间轴",
    "subtitling": "生成字幕",
    "composing": "合成视频",
    "publishing": "保存文件",
}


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
    return dict(state, progress=dict(label=STAGES[stage], done=done, total=total))
