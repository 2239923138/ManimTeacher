"""Integer frame / sample conversions shared by both Python environments."""

import re
from math import ceil, isfinite
from xml.sax.saxutils import escape

RATE = 48000


def frame_for(samples, fps):
    return (samples * fps + RATE - 1) // RATE


def sample_at(frame, fps):
    return frame * RATE // fps


def duration_frames(cue, fps, action):
    voice = (
        frame_for(cue["samples"], fps) if cue["samples"] else ceil(cue["reading"] * fps)
    )
    return max(action, voice, ceil(cue.get("min_duration", 0) * fps))


def reading_units(text, mode):
    """Cumulative positions in tenths of a Chinese character. Only for estimates."""
    if mode not in ("uniform", "mixed"):
        raise ValueError("reading_mode must be uniform or mixed")
    positions = [0]
    for ch in text:
        size = 10
        if mode == "mixed":
            if ch.isspace():
                size = 2
            elif ch in "，、；：,;:":
                size = 6
            elif ch in "。！？!?":
                size = 12
            elif ch.isascii() and ch.isalpha():
                size = 5
            elif ch.isdigit():
                size = 8
        positions.append(positions[-1] + size)
    return positions


def estimate(c, samples=None):
    units = reading_units(c["spoken_text"], c.get("reading_mode", "uniform"))
    n = samples or max(1, round(RATE * c["reading"]))
    c.update(source="estimated", anchors={
        key: round(n * units[offset] / units[-1]) for key, offset in c["offsets"].items()
    })
    return n


def auto_captions(display, spoken, marks):
    """Plan clause boundaries without cutting the waveform. Actual times come from the renderer."""
    one = [{"from": "$start", "text": display}]
    boundaries = r"(?<=[。！？；，])(?=[\u4e00-\u9fff])"
    segments = re.split(boundaries, display)
    words = re.split(boundaries, spoken)
    if len(segments) != len(words) or len(display) <= 16:
        return one
    parts = []
    offset = 0
    key = "$start"
    text = ""
    for i, (chunk, pronunciation) in enumerate(zip(segments, words)):
        if (
            text
            and len(text) >= 5
            and (len(text) + len(chunk) > 23 or text[-1] in "。！？；")
        ):
            parts.append({"from": key, "text": text})
            text = ""
            key = next((k for k, v in marks.items() if v == offset), None)
            if key is None:
                key = f"_subtitle{i}"
                while key in marks:
                    key += "_"
                marks[key] = offset
        text += chunk
        offset += len(pronunciation)
    return [*parts, {"from": key, "text": text}]


def prepare(data, opts):
    if data["schema_version"] not in (1, 2) or not data["scene"].isidentifier():
        raise ValueError("Invalid version or scene")
    plan = {}
    for c in data["cues"]:
        key = c["id"]
        if not re.fullmatch(r"[\w.-]+", key) or key in plan:
            raise ValueError(f"Invalid or duplicate cue: {key}")
        spoken = c.get("spoken_text", c["text"])
        display = c.get("display_text", c["text"])
        if not all(s.strip() for s in (spoken, display, c["text"])):
            raise ValueError(f"{key}: empty text")
        for field in ("duration", "min_duration", "pause_after"):
            t = c.get(field, 0)
            if type(t) not in (int, float) or not isfinite(t) or t < 0:
                raise ValueError(f"{key}: invalid {field}")
        marks = {}
        for m in c.get("markers", []):
            name, word = m["id"], m["spoken"]
            matches = [x.start() for x in re.finditer(re.escape(word), spoken)]
            i = m.get("occurrence", 1)
            if (
                not re.fullmatch("[a-zA-Z][a-zA-Z0-9_]*", name)
                or not word
                or name in marks
                or type(i) != int
                or not 1 <= i <= len(matches)
                or (len(matches) > 1 and "occurrence" not in m)
                or matches[i - 1] <= max(marks.values(), default=-1)
            ):
                raise ValueError(f"{key}: ambiguous or invalid marker {name}")
            marks[name] = matches[i - 1]
        captions = c.get("captions")
        if captions is None:
            captions = auto_captions(display, spoken, marks)
            marks = dict(sorted(marks.items(), key=lambda pair: pair[1]))
        bounds = ["$start", *marks]
        prev = -1
        for part in captions:
            if part["from"] not in bounds:
                raise ValueError(f"{key}: unknown caption marker {part['from']}")
            idx = bounds.index(part["from"])
            if idx <= prev or (prev == -1 and idx != 0) or not part["text"].strip():
                raise ValueError(f"{key}: invalid caption")
            prev = idx
        if "".join(p["text"] for p in captions) != display:
            raise ValueError(f"{key}: captions disagree with display text")
        mode = c.get("reading_mode", data.get("reading_mode", "uniform"))
        units = reading_units(spoken, mode)[-1]
        reading = c.get("duration", max(1.3, units / (10 * opts["chars_per_second"])))
        plan[key] = dict(
            c,
            spoken_text=spoken,
            display_text=display,
            offsets=marks,
            reading=reading,
            reading_mode=mode,
            captions=captions,
            samples=0,
            anchors={},
            pause_after=c.get("pause_after", opts["sentence_pause"]),
        )
    if not plan:
        raise ValueError("Empty narration")
    return plan


def ssml(c):
    text = c["spoken_text"]
    parts = []
    pos = 0
    for name, offset in c["offsets"].items():
        parts.extend([escape(text[pos:offset]), f'<mark name="{name}"/>'])
        pos = offset
    parts.append(escape(text[pos:]))
    return (
        '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
        'xml:lang="zh-CN">' + "".join(parts) + "</speak>"
    )


def set_events(c, samples, events):
    names = c["offsets"]
    if set(events) != set(names):
        raise ValueError(f"{c['id']}: missing or extra bookmarks")
    anchors = {k: round(events[k] * RATE / 10_000_000) for k in names}
    last = -1
    for k, v in anchors.items():
        if not last < v < samples:
            raise ValueError(f"{c['id']}: invalid bookmark {k} at {v}/{samples}")
        last = v
    c.update(
        samples=samples, anchors=anchors, source="native_bookmark" if names else "pcm"
    )
