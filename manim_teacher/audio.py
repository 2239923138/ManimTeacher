import hashlib
import json
import math
import platform
import wave
from array import array
from pathlib import Path

from .progress import report
from .timing import RATE, sample_at, set_events, ssml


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


def trim_tail(c, folder):
    # Only strip digital zeros. Leave 80 ms and never shift word onsets.
    path = folder / c["audio"]
    data = pcm(path)
    last = (len(data.rstrip(b"\0")) + 1) // 2
    if not last:
        raise ValueError(f"Empty voice: {c['id']}")
    keep = min(c["samples"], last + RATE * 80 // 1000)
    if keep <= max(c["anchors"].values(), default=-1):
        raise ValueError(f"Marker in silent padding: {c['id']}")
    c["trimmed_samples"] = c["samples"] - keep
    c["samples"] = keep
    save(path, data[: keep * 2])


def voices(plan, mode, options, folder, cache, ffmpeg, run):
    hits, todo = [], []
    script = Path(__file__).with_name("speak.ps1")
    for i, c in enumerate(plan.values()):
        if mode in ("silent", "mock"):
            n = max(1, round(RATE * c["reading"]))
            c.update(
                source="estimated",
                anchors={
                    k: round(n * v / len(c["spoken_text"]))
                    for k, v in c["offsets"].items()
                },
            )
            if mode == "mock":
                c.update(samples=n, audio=f"{i}.wav", source="test")
                save(
                    folder / c["audio"],
                    array(
                        "h",
                        (
                            int(800 * math.sin(2 * math.pi * 440 * j / RATE))
                            for j in range(n)
                        ),
                    ),
                )
                report(folder, "voicing", i + 1, len(plan))
            continue
        request = dict(
            ssml=ssml(c),
            voice=options.get("speaker") or "Microsoft Huihui Desktop",
            speed=options.get("windows_speed", 0),
        )
        # Invalidate local speech when the OS speech runtime or format changes.
        fingerprint = [platform.version(), RATE, request]
        key = hashlib.sha256(
            script.read_bytes() + json.dumps(fingerprint).encode()
        ).hexdigest()
        wav, meta = cache / (key + ".wav"), cache / (key + ".json")
        c["audio"] = f"{i}.wav"
        if options.get("cache", True) and wav.exists() and meta.exists():
            try:
                data = pcm(wav)
                info = json.loads(meta.read_text())
                if hashlib.sha256(data).hexdigest() != info["digest"]:
                    raise ValueError("Bad digest")
                set_events(c, len(data) // 2, info["events"])
                save(folder / c["audio"], data)
                hits.append(c["id"])
                report(folder, "voicing", len(hits), len(plan))
                continue
            except (KeyError, ValueError, EOFError, wave.Error, OSError):
                pass
        todo.append((dict(request, file=str(folder / f"native{i}.wav")), c, wav, meta))
    if todo:
        batch = folder / "speech.json"
        batch.write_text(json.dumps([t[0] for t in todo]), encoding="utf8")
        run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "RemoteSigned",
                "-File",
                script,
                batch,
            ]
        )
    for i, (req, c, wav, meta) in enumerate(todo, start=len(hits) + 1):
        native = req["file"]
        events = json.loads(Path(native + ".json").read_text(encoding="utf-8-sig"))
        run(
            [
                ffmpeg,
                "-loglevel",
                "error",
                "-i",
                native,
                "-ar",
                str(RATE),
                "-ac",
                "1",
                c["audio"],
            ]
        )
        data = pcm(folder / c["audio"])
        set_events(c, len(data) // 2, events)
        report(folder, "voicing", i, len(plan))
        if options.get("cache", True):
            cache.mkdir(exist_ok=True, parents=True)
            save(wav, data)
            meta.write_text(
                json.dumps(dict(events=events, digest=hashlib.sha256(data).hexdigest()))
            )
    if mode == "windows":
        for c in plan.values():
            trim_tail(c, folder)
    return hits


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
