import math
import wave
from array import array

from .progress import report
from .timing import RATE, estimate, sample_at


def pcm(path):
    with wave.open(str(path)) as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, RATE):
            raise ValueError(f"Bad PCM format: {path}")
        data = w.readframes(w.getnframes())
        if not data or len(data) != w.getnframes() * 2:
            raise ValueError(f"Truncated PCM: {path}")
        return data


def save(path, data):
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        w.writeframes(data)


def unvoiced(plan, mode, folder):
    if mode not in ("silent", "mock"):
        raise ValueError("Unknown test mode")
    for i, cue in enumerate(plan.values()):
        samples = estimate(cue)
        if mode == "mock":
            cue.update(samples=samples, audio=f"{i}.wav", source="test")
            save(folder / cue["audio"], array("h", (
                int(800 * math.sin(2 * math.pi * 440 * j / RATE)) for j in range(samples)
            )))
            report(folder, "voicing", i + 1, len(plan))


def mix(t, folder):
    track = bytearray(sample_at(t["total_frames"], t["fps"]) * 2)
    for c in t["cues"]:
        data = pcm(folder / c["audio"])
        start = 2 * sample_at(c["start_frame"], t["fps"])
        stop = 2 * sample_at(c["end_frame_exclusive"], t["fps"])
        if (
            len(data) != 2 * c["samples"]
            or start + len(data) > stop
            or stop > len(track)
        ):
            raise ValueError(f"Audio overflow: {c['id']}")
        track[start : start + len(data)] = data
    save(folder / "narration.wav", track)
