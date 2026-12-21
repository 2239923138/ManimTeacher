import re
from textwrap import wrap


def stamp(frame, fps, ass=False):
    scale = 100 if ass else 1000
    t = (frame * scale + (0 if ass else fps // 2)) // fps
    s, fraction = divmod(t, scale)
    h, r = divmod(s, 3600)
    m, s = divmod(r, 60)
    return (
        f"{h}:{m:02}:{s:02}.{fraction:02}"
        if ass
        else f"{h:02}:{m:02}:{s:02},{fraction:03}"
    )


def wrapped(part, key):
    lines = [line for item in part["text"].splitlines() for line in wrap(item, 24)]
    if not 1 <= len(lines) <= 2:
        raise ValueError(f"Split long caption: {key}")
    return "\n".join(lines)


def captions(t):
    last = 0
    for c in t["cues"]:
        parts = c["captions"]
        frames = {"$start": c["start_frame"], **c["marker_frames"]}
        points = [frames[p["from"]] for p in parts] + [c["end_frame_exclusive"]]
        for part, start, end in zip(parts, points, points[1:]):
            if not last <= start < end <= t["total_frames"]:
                raise ValueError(f"Caption timing: {c['id']}")
            last = end
            yield start, end, wrapped(part, c["id"]), c.get("emphasis", [])


def styled(text, emphasis):
    text = text.translate(
        str.maketrans({"\\": "＼", "{": "｛", "}": "｝", "\n": r"\N"})
    )
    if emphasis:
        text = re.sub(
            "|".join(map(re.escape, emphasis)),
            lambda m: r"{\b1\c&H77E4FF&}" + m[0] + r"{\r}",
            text,
        )
    return text


def write_subtitles(t, folder, font):
    fps = t["fps"]
    srt = []
    ass = [
        f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},59,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,3,0,2,75,75,68,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""
    ]
    for i, (start, end, text, em) in enumerate(captions(t), 1):
        srt.append(f"{i}\n{stamp(start, fps)} --> {stamp(end, fps)}\n{text}\n")
        ass.append(
            f"Dialogue: 0,{stamp(start, fps, True)},{stamp(end, fps, True)},Default,,0,0,0,,{styled(text, em)}"
        )
    for ext, lines in [("srt", srt), ("ass", ass)]:
        (folder / f"subtitles.{ext}").write_text(
            "\n".join(lines) + "\n", encoding="utf8"
        )
