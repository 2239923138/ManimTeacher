"""Synthesize one local demonstration, without rendering or publishing a lesson."""

import os
import subprocess
import sys
import tempfile
import threading
import wave
from pathlib import Path

from . import gsv, models
from .pipeline import JOBS, ROOT, read, write
from .timing import prepare

TEXT = "你好，欢迎来到今天的课堂。让我们从一个简单的问题开始，一步一步找到答案。"


def sample(speaker, folder, tone=None):
    cfg = read(ROOT / "examples/config.json")
    plan = prepare(
        {
            "schema_version": 2,
            "scene": "Preview",
            "cues": [{"id": "test", "text": TEXT}],
        },
        cfg["timeline"],
    )
    models.select(speaker, tone)
    write(folder / "voice_request.json",
          dict(plan=plan, options=dict(cfg["voice"], speaker=speaker, tone=tone)))
    subprocess.run(gsv.command(folder), env=gsv.environment(), check=True, cwd=ROOT,
                   stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return folder / "0.wav"


def play(speaker, tone, controlled=False):
    import winsound

    stopped = threading.Event()
    if controlled:
        # Closing the controller's pipe stops playback even with a venv launcher.
        def listen():
            try:
                os.read(sys.stdin.fileno(), 1)
            finally:
                stopped.set()

        threading.Thread(target=listen, daemon=True).start()
    JOBS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="preview-", dir=JOBS) as folder:
        path = sample(speaker, Path(folder), tone)
        if stopped.is_set():
            return
        with wave.open(str(path)) as audio:
            duration = audio.getnframes() / audio.getframerate()
        winsound.PlaySound(
            str(path),
            winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
        )
        stopped.wait(duration + 0.1)
        winsound.PlaySound(None, 0)


if __name__ == "__main__":
    play(sys.argv[1], sys.argv[2], "--controlled" in sys.argv)
