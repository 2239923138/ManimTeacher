import math
import re
import wave
from pathlib import Path

import pytest

from manim_teacher import subtitles as sub
from manim_teacher import timing as tm
from manim_teacher.pipeline import ROOT, read


def parse(data):
    return tm.prepare(
        dict(schema_version=1, scene="Lesson", cues=data),
        dict(chars_per_second=5, sentence_pause=0.3),
    )


@pytest.mark.parametrize("fps", [15, 60])
def test_long_run(fps):
    start = 7
    for i in range(100):
        n = 48001 + i * 139
        action = [fps * 2, fps // 2, tm.frame_for(n, fps)][i % 3]
        length = tm.duration_frames(dict(samples=n), fps, action)
        end = start + length
        assert length == max(action, math.ceil(n * fps / 48000))
        assert tm.sample_at(end, fps) - tm.sample_at(start, fps) >= n
        sample = n - 41
        marker = start + tm.frame_for(sample, fps)
        delta = tm.sample_at(marker, fps) - tm.sample_at(start, fps) - sample
        assert 0 <= delta < 48000 // fps
        for frame in (start, marker, end):
            stamp = sub.stamp(frame, fps, True)
            h, m, s, cs = map(int, re.split("[:.]", stamp))
            ticks = ((h * 60 + m) * 60 + s) * 100 + cs
            assert (frame - 1) * 100 < ticks * fps <= frame * 100
        start = end + i % 7


def test_example():
    c = dict(samples=153600)
    assert tm.duration_frames(c, 15, 39) == 48
    assert tm.frame_for(100800, 15) + 20 == 52
    assert tm.sample_at(68, 15) == 217600


@pytest.mark.parametrize("bad", [-1, float("inf"), float("nan"), False])
def test_invalid_time(bad):
    with pytest.raises(ValueError):
        parse([dict(id="q", text="你好", pause_after=bad)])


def test_ids():
    c = dict(id="a", text="哪一跳", pause_after=0)
    assert parse([c])["a"]["pause_after"] == 0
    for cues in ([], [c, c], [dict(id="", text="a")], [dict(id="x", text="")]):
        with pytest.raises(ValueError):
            parse(cues)


def test_events():
    c = dict(id="pick", text="甲和甲", markers=[dict(id="a", spoken="甲")])
    with pytest.raises(ValueError):
        parse([c])
    c["markers"][0]["occurrence"] = 2
    row = parse([c])["pick"]
    assert '甲和<mark name="a"/>甲' in tm.ssml(row)
    for events in ({}, {"a": 54135000}, {"a": -1000}):
        with pytest.raises(ValueError):
            tm.set_events(row, 151440, events)
    tm.set_events(row, 151440, dict(a=18050000))
    assert row["anchors"] == {"a": 86640}


def test_ass_escaping():
    assert sub.styled("x{1}\\N\n网关", []) == "x｛1｝＼N\\N网关"


def test_mixed_fonts():
    from manim_teacher.typography import text_options

    assert text_options("中文") == {"font": "SimSun"}
    assert text_options("Times 12") == {"font": "Times New Roman"}
    assert text_options("从 IPv6 到") == {
        "font": "SimSun", "t2f": {"[2:6]": "Times New Roman"}
    }
    assert read(ROOT / "examples/config.json")["subtitle"]["font"] == "Microsoft YaHei"
    assert sub.styled("从 IPv6 到", ["IPv6"]) == (
        r"从 {\b1\c&H77E4FF&}IPv6{\r} 到"
    )


@pytest.mark.skipif(
    not (ROOT / "output/ip/preview/latest.json").exists(), reason="build IP first"
)
def test_published():
    result = read(ROOT / "output/ip/preview/latest.json")
    files = result["artifacts"]
    t = read(Path(files["timeline"]))
    fps = t["fps"]
    assert t["scene"] == "FirstHop" and len(t["cues"]) == 11
    last = 0
    for c in t["cues"]:
        assert c["start_frame"] == last
        last = c["end_frame_exclusive"] + c["pause_frames"]
        for action in c["actions"]:
            assert action["actual"] == action["target"]
        if "audio" in files:
            with wave.open(c["audio"]) as f:
                assert f.getnframes() == c["samples"]
                assert f.getframerate() == 48000
    assert last == t["total_frames"]
    if "audio" in files:
        with wave.open(files["audio"]) as f:
            assert f.getnframes() == tm.sample_at(last, fps)
    srt = Path(files["srt"]).read_text(encoding="utf8").strip().split("\n\n")
    ass = [
        l
        for l in Path(files["ass"]).read_text(encoding="utf8").splitlines()
        if l.startswith("Dialogue:")
    ]
    parts = list(sub.captions(t))
    assert len(srt) == len(ass) == len(parts)
    for i, (start, end, text, _) in enumerate(parts):
        assert (
            srt[i].splitlines()[1]
            == f"{sub.stamp(start, fps)} --> {sub.stamp(end, fps)}"
        )
        assert ass[i].split(",")[1:3] == [sub.stamp(k, fps, True) for k in (start, end)]
    cue = next(c for c in t["cues"] if c["id"] == "first")
    reveal = next(p for p in parts if p[2] == "网关。")
    assert reveal[0] == cue["actions"][0]["actual"]
