"""Synthesize one local demonstration, without rendering or publishing a lesson."""

import os
import subprocess
import sys
import tempfile
import threading
import wave
from pathlib import Path

import imageio_ffmpeg

from .kokoro import synthesize
from .pipeline import JOBS, ROOT, read
from .timing import prepare

TEXT = "你好，欢迎来到今天的课堂。让我们从一个简单的问题开始，一步一步找到答案。"


def sample(speaker, folder):
    cfg = read(ROOT / "examples/config.json")
    plan = prepare(
        {
            "schema_version": 2,
            "scene": "Preview",
            "cues": [{"id": "test", "text": TEXT}],
        },
        cfg["timeline"],
    )
    synthesize(
        plan,
        dict(cfg["voice"], speaker=speaker),
        folder,
        ROOT / "cache/voice",
        imageio_ffmpeg.get_ffmpeg_exe(),
        lambda cmd: subprocess.run(
            cmd,
            check=True,
            stdin=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ),
    )
    return folder / "0.wav"


def play(speaker, controlled=False):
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
        path = sample(speaker, Path(folder))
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
    play(sys.argv[1], "--controlled" in sys.argv)
