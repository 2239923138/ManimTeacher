import asyncio

import pytest

from manim_teacher import preferences as prefs
from manim_teacher import server
from manim_teacher.progress import details, report, window_steps
from manim_teacher.timing import prepare


def test_overrides(monkeypatch, tmp_path):
    monkeypatch.setattr(prefs, "FILE", tmp_path / "prefs.json")
    assert prefs.load()["voice"] == "ask"
    prefs.save(
        {"voice": "on", "progress": True, "subtitles": "burn", "speaker": "测试", "tone": "平静"}
    )
    saved = prefs.load()
    actual = prefs.resolve(saved, False, False, False, "派蒙")
    assert actual == dict(voice=False, progress=False, burn=False, speaker="派蒙", tone=None)
    assert prefs.load() == saved
    for item in ({"voice": True}, {"progress": 1}, {"learner": "test"}):
        with pytest.raises(ValueError):
            prefs.save(item)


def test_ask_then_build(monkeypatch):
    monkeypatch.setattr(prefs, "load", lambda: prefs.DEFAULTS.copy())

    def record(project, quality, voice, burn, **kw):
        return dict(project=project, voice=voice, burn=burn, **kw)

    monkeypatch.setattr(server.pipeline, "build_video", record)
    assert asyncio.run(server.build_video("ip"))["state"] == "needs_input"
    result = asyncio.run(server.build_video("ip", voice=False, show_progress=False))
    assert not result["voice"] and not result["show_progress"]


def test_progress(tmp_path):
    report(tmp_path, "rendering", 3, 10)
    assert details(tmp_path, dict(state="rendering"))["progress"]["done"] == 3
    assert details(tmp_path, dict(state="composing"))["progress"]["done"] is None
    assert details(tmp_path, dict(state="succeeded")) == dict(state="succeeded")


def test_ffmpeg_progress(tmp_path):
    state = dict(state="composing", total_frames=100, burn_in=True)
    path = tmp_path / "composing.progress"
    assert details(tmp_path, state)["progress"]["done"] == 0
    path.write_bytes(b"frame=32\r\nprogress=continue\r\nframe=4")
    assert details(tmp_path, state)["progress"] == dict(
        label="合成并烧录字幕", done=32, total=100
    )
    path.write_bytes(b"frame=100\nprogress=end\n")
    assert details(tmp_path, state)["progress"]["done"] == 100


@pytest.mark.parametrize("mode", ["silent", "gpt-sovits"])
def test_stage_weights(mode):
    spoken = mode != "silent"
    order = ["validating", "voicing" if spoken else "reading", "rendering",
             "timing", "subtitling"]
    if spoken:
        order.append("mixing")
    order.extend(["composing", "publishing"])
    state = dict(state="validating", stages=["validating"], mode=mode)
    steps, current = window_steps(state)
    assert current == 0 and [step["key"] for step in steps] == order
    assert sum(step["span"] for step in steps) == pytest.approx(1)
    assert all(step["span"] > 0 for step in steps)
    for i, key in enumerate(order):
        state.update(state=key, stages=order[:i + 1])
        assert window_steps(state) == (steps, i)
    assert window_steps(dict(state, state="succeeded")) == (steps, len(order) - 1)
    assert window_steps(dict(state, state="failed", stages=order[:3])) == (steps[:3], 2)


def test_one_paragraph_multiple_captions():
    text = "甲想把数据发给乙。中间隔着一台路由器。第一跳应该交给谁？"
    data = dict(
        schema_version=2,
        scene="Test",
        cues=[dict(id="a", text=text, markers=[dict(id="router", spoken="路由器")])],
    )
    c = prepare(data, dict(chars_per_second=5, sentence_pause=0.3))["a"]
    assert len(c["captions"]) == 3 and c["spoken_text"] == text
    assert "".join(p["text"] for p in c["captions"]) == text
    assert list(c["offsets"].values()) == sorted(c["offsets"].values())
