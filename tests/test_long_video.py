import asyncio
import runpy
import subprocess
import sys
from contextlib import ExitStack
from types import SimpleNamespace

import pytest

from manim_teacher import delivery, pipeline, preferences, progress, server, timing


@pytest.fixture
def lesson(tmp_path, monkeypatch):
    cfg = pipeline.config()
    monkeypatch.setattr(pipeline, "ROOT", tmp_path)
    monkeypatch.setattr(pipeline, "JOBS", tmp_path / "jobs")
    path = tmp_path / "examples/demo"
    path.mkdir(parents=True)
    pipeline.write(path.parent / "config.json", cfg)
    pipeline.write(path / "narration.json", dict(schema_version=2, scene="Test", cues=[
        dict(id="q", text="甲乙丙丁戊己庚辛", markers=[dict(id="x", spoken="己")])
    ]))
    (path / "scene.py").write_text(
        'raise AssertionError("must not execute")\nclass Test:\n'
        '    def construct(self):\n        with self.narrate("q") as cue:\n'
        '            cue.wait_until("x")\n', encoding="utf8")
    return path


@pytest.mark.parametrize("quality,fps", [("preview", 15), ("final", 60)])
def test_plan_does_not_execute(lesson, quality, fps):
    result = asyncio.run(server.validate_project("demo", quality))
    assert result["warnings"] == []
    assert result["cues"][0]["marker_frames"] == {"x": fps}
    assert pipeline.validate_project("../demo")["state"] == "failed"
    assert pipeline.validate_project("demo", "../")["state"] == "failed"


def test_lint(lesson):
    path = lesson / "scene.py"
    path.write_text(path.read_text().replace('until("x")', 'until("y")') +
                    '        missing_name()\n        VGroup(ImageMobject(None))\n')
    notes = " ".join(pipeline.validate_project("demo")["warnings"])
    assert all(k in notes for k in ("q.y", "missing_name", "Group"))
    path.write_text("if :")
    assert pipeline.validate_project("demo")["error_code"] == "SyntaxError"
    assert pipeline.build_video("demo")["stage"] == "validating"


def test_bad_caption(lesson):
    data = pipeline.read(lesson / "narration.json")
    data["cues"][0]["text"] += "字" * 50
    pipeline.write(lesson / "narration.json", data)
    assert "Split long caption" in pipeline.validate_project("demo")["error"]


def test_mixed_reading():
    data = dict(schema_version=2, scene="Test", cues=[
        dict(id="q", text="ABC 12 甲乙丙丁戊己庚辛", markers=[dict(id="x", spoken="甲")])
    ])
    def estimate(mode):
        c = timing.prepare(dict(data, reading_mode=mode), dict(chars_per_second=5, sentence_pause=0))["q"]
        timing.estimate(c)
        return c["reading"], c["anchors"]["x"]
    assert estimate("uniform") == (3, 67200)
    assert estimate("mixed") == (2.3, 33600)
    with pytest.raises(ValueError):
        estimate("bad")


def test_cue():
    from manim_teacher.scene import Cue
    scene = SimpleNamespace(fps=15, frames=20)
    cue = Cue(scene, dict(id="q", start_frame=10, marker_frames={"m": 25},
                          samples=48000, min_duration=2))
    assert cue.target_frame() == 40 and cue.target_frame("m") == 25
    assert cue.remaining_frames("m", pad=0.1) == 3
    assert cue.remaining(pad=0.3) == 1
    with pytest.raises(ValueError):
        cue.remaining(pad=-1)
    with pytest.raises(ValueError):
        cue.remaining("typo")
    scene.frames = 50
    assert cue.remaining() == 0
    with pytest.raises(ValueError, match="ACTION_OVERRUN"):
        cue.wait_until("m")


def test_timeout(lesson, monkeypatch):
    assert pipeline.timeout_budget("rendering", 600, 60, {}) == 3600
    assert pipeline.timeout_budget("composing", 60, 15, {}) == 900
    monkeypatch.setattr(subprocess, "check_output", lambda *a, **kw: "ffmpeg")
    def timeout(cmd, **kw):
        assert kw["timeout"] == 11
        raise subprocess.TimeoutExpired(cmd, kw["timeout"])
    monkeypatch.setattr(subprocess, "run", timeout)
    result = pipeline.build_video("demo", timeouts={"rendering": 11})
    assert result["state"] == "failed" and result["stage"] == "rendering"
    assert result["last_progress"]["total"] == 1
    assert result["timeout_seconds"] == 11
    assert not (pipeline.ROOT / "output/demo/preview/.busy").exists()
    assert pipeline.build_video("demo", timeouts={"rendering": -1})["stage"] == "validating"


def test_dead_worker(lesson, monkeypatch):
    folder = pipeline.JOBS / ("a" * 32)
    folder.mkdir(parents=True)
    pipeline.write(folder / "status.json", dict(state="queued"))
    pipeline.write(folder / "worker.json", dict(pid=123))
    monkeypatch.setattr(progress, "alive", lambda pid: False)
    assert pipeline.get_status(folder.name)["error_code"] == "WORKER_EXIT"


def test_lock_exclusion(tmp_path):
    with ExitStack() as stack:
        pipeline.acquire_lock(tmp_path, stack)
        assert list(tmp_path.glob(".busy"))
        with pytest.raises(ValueError, match="busy"):
            pipeline.acquire_lock(tmp_path, stack)
    guard = tmp_path / ".busy"
    assert not guard.exists()
    guard.mkdir()
    with ExitStack() as stack, pytest.raises(ValueError, match="busy"):
        pipeline.acquire_lock(tmp_path, stack)
    assert guard.is_dir()


def test_preview_link_and_export(lesson, tmp_path):
    job = "a" * 32
    record = pipeline.JOBS / job
    record.mkdir(parents=True)
    folder = tmp_path / "output/demo/preview" / job
    (folder / "compatibility").mkdir(parents=True)
    data = dict(job_id=job, quality="preview", project="demo", state="succeeded", burn_in=False)
    for name in ("final.mp4", "compatibility/final.srt", "final.ass"):
        (folder / name).write_bytes(b"fixture")
    pipeline.write(record / "status.json", data)
    pipeline.write(folder / "manifest.json", data)
    assert pipeline.published(job, "demo", "preview")[1] == data
    with pytest.raises(ValueError):
        pipeline.published(job, "other", "preview")
    assert pipeline.build_video("demo", preview_job=job)["state"] == "failed"
    (lesson / "prefs.local.json").write_text("{}")
    result = delivery.export(job, tmp_path / "out", True)
    assert "current-source/scene.py" in result["files"]
    assert "current-source/prefs.local.json" not in result["files"]
    with pytest.raises(FileExistsError):
        delivery.export(job, tmp_path / "out")
    with pytest.raises(ValueError):
        delivery.export(job, lesson)


def test_reuse_steps():
    steps, i = progress.window_steps(dict(state="reusing", mode="mock", reuse_job="a",
                                          stages=["validating", "reusing"]))
    assert i == 1
    assert [s["key"] for s in steps] == [
        "validating", "reusing", "subtitling", "composing", "publishing"
    ]


@pytest.mark.parametrize("saved,args,expected", [
    (True, [], True), (False, [], False), (True, ["--no-progress"], False),
    (False, ["--progress"], True)
])
def test_cli_progress(monkeypatch, saved, args, expected):
    received = {}

    def fake_build(*pos, **kw):
        received.update(kw)
        return {"state": "succeeded"}

    monkeypatch.setattr(preferences, "load", lambda: dict(preferences.DEFAULTS, progress=saved))
    monkeypatch.setattr(pipeline, "build_video", fake_build)
    monkeypatch.setattr(sys, "argv", ["mt", "build", "demo", "--mode", "silent", *args])
    with pytest.raises(SystemExit) as result:
        runpy.run_module("manim_teacher.__main__", run_name="__main__")
    assert result.value.code == 0 and received["show_progress"] is expected


def test_mcp_async_parameters(monkeypatch):
    monkeypatch.setattr(preferences, "load", lambda: dict(preferences.DEFAULTS, subtitles="burn"))

    def submit(project, quality, voice, burn, **kwargs):
        return dict(project=project, quality=quality, voice=voice, burn=burn, **kwargs)

    monkeypatch.setattr(server.worker, "submit", submit)
    result = asyncio.run(server.build_video("demo", "final", voice=False, wait=False,
                                             preview_job="e" * 32, timeouts={"rendering": 3500}))
    assert result["burn"] is True and result["preview_job"] == "e" * 32
    assert result["timeouts"] == {"rendering": 3500}
