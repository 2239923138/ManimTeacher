import pytest

from manim_teacher.kokoro import encode, english, events_for
from manim_teacher.timing import set_events


def test_ip_token_offsets():
    text = "甲 IP 给乙"
    phon = "ㄐ压3 ˈaɪ pˈiː ㄍㄟ3ㄧ3"
    c = {"id": "intro", "spoken_text": text, "offsets": {"end": text.index("乙")}}
    ids, idx = encode(c, lambda t: (phon, None), {p: i + 1 for i, p in enumerate(phon)})
    assert idx["end"] == 1 + phon.index("ㄧ")
    times = events_for(ids, idx, [2] * len(ids), len(ids) * 1200)
    set_events(c, len(ids) * 2400, times)
    assert c["anchors"]["end"] == 2400 * idx["end"]


def test_duration_rejects_other_decoders():
    with pytest.raises(ValueError):
        events_for([0, 5, 0], {}, [1, 2, 3], 3601)


def test_no_guess_when_pronunciation_ambiguous():
    with pytest.raises(ValueError):
        encode(
            {"id": "a", "spoken_text": "你好", "offsets": {"b": 1}},
            lambda text: ("ㄏㄠ3", None),
            {},
        )
    with pytest.raises(ValueError):
        english("unknown")
