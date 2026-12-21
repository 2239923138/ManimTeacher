"""User defaults. The Agent resolves conversational choices before building."""

import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

from . import models

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "preferences.local.json"
OPTIONS = {
    "teaching": {"adaptive": "按需提问", "direct": "直接制作", "script": "只写文案"},
    "voice": {"ask": "每次询问", "off": "仅字幕", "on": "字幕和配音"},
    "subtitles": {"external": "外挂 ASS", "burn": "烧录到视频"},
    "progress": {True: "显示", False: "不显示"},
    "keep_preview": {True: "保留预览", False: "删除预览"},
}
DEFAULTS = {k: next(iter(v)) for k, v in OPTIONS.items()}
DEFAULTS.update(speaker=models.DEFAULT_SPEAKER, tone=models.DEFAULT_TONE)


def checked(values):
    if not isinstance(values, dict) or any(
        k not in DEFAULTS or type(v) is not type(DEFAULTS[k])
        or (v not in OPTIONS[k] if k in OPTIONS else not v.strip() or Path(v).name != v)
        for k, v in values.items()
    ):
        raise ValueError("Invalid ManimTeacher preferences")
    return {**DEFAULTS, **values}


def load():
    values = json.loads(FILE.read_text(encoding="utf8")) if FILE.exists() else {}
    if isinstance(values, dict) and values.get("speaker") in ("zf_001", "zm_010") and "tone" not in values:
        values.pop("speaker")
    return checked(values)


def save(values):
    tmp = FILE.with_suffix(f".{uuid.uuid4().hex}.tmp")
    tmp.write_text(json.dumps(checked(values), indent=2), encoding="utf8")
    tmp.replace(FILE)


def resolve(prefs, voice=None, burn=None, progress=None, speaker=None, tone=None):
    return dict(
        voice=voice
        if voice is not None
        else {"ask": None, "on": True, "off": False}[prefs["voice"]],
        burn=burn if burn is not None else prefs["subtitles"] == "burn",
        progress=progress if progress is not None else prefs["progress"],
        speaker=speaker or prefs["speaker"],
        tone=tone or (prefs["tone"] if not speaker or speaker == prefs["speaker"] else None),
    )


def launch(job=None):
    exe = Path(sys.executable)
    if os.name == "nt" and exe.with_name("pythonw.exe").exists():
        exe = exe.with_name("pythonw.exe")
    command = [str(exe), "-m", "manim_teacher.ui"]
    if job:
        command.extend([job, str(os.getpid())])
    return subprocess.Popen(
        command,
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
