import asyncio

import pytest

from manim_teacher import preferences as prefs
from manim_teacher import server
from manim_teacher.progress import details, report
from manim_teacher.timing import prepare


def test_overrides(monkeypatch, tmp_path):
    monkeypatch.setattr(prefs, "FILE", tmp_path / "prefs.json")
    assert prefs.load()["voice"] == "ask"
    prefs.save(
        {"voice": "on", "progress": True, "subtitles": "burn", "speaker": "zm_010"}
    )
    saved = prefs.load()
    actual = prefs.resolve(saved, False, False, False, "zf_001")
    assert actual == dict(voice=False, progress=False, burn=False, speaker="zf_001")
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
