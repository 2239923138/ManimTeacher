"""Offline Kokoro 1.1 Mandarin synthesis with native token durations."""

import hashlib
import json
import re
import wave
from pathlib import Path

from .audio import pcm, save
from .models import REV, ROOT, SPEAKERS, prepare
from .timing import RATE, set_events


def english(word):
    phones = {"IP": "ˈaɪ pˈiː", "MAC": "mˈæk", "TCP": "tˈiː sˈiː pˈiː"}
    key = word.upper().replace(" ", "")
    if key not in phones:
        raise ValueError(f"Set spoken_text to Chinese for {word}")
    return phones[key]


def encode(c, zh, vocab):
    text = c["spoken_text"]
    phones = zh(text)[0].replace("ㄇㄨ4ㄉㄧ5", "ㄇㄨ4ㄉㄧ4")
    indices = {}
    if c["offsets"]:
        # Misaki 1.1 ends each Mandarin syllable with its tone number.
        # Never align by raw character proportions, especially across IP / MAC.
        han = [m.start() for m in re.finditer(r"[\u4e00-\u9fff]", text)]
        syllables = [
            m.start()
            for m in re.finditer(r"[\u3100-\u312f\u4e00-\u9fff]+[1-5]", phones)
        ]
        if len(han) != len(syllables):
            raise ValueError(
                f"{c['id']}: ambiguous pronunciation; spell out numbers in spoken_text"
            )
        lookup = dict(zip(han, syllables))
        for name, offset in c["offsets"].items():
            if offset not in lookup:
                raise ValueError(
                    f"{c['id']}: anchor {name} must start on a Chinese character"
                )
            indices[name] = lookup[offset] + 1  # BOS
    if not 1 <= len(phones) <= 510 or set(phones) - vocab.keys():
        raise ValueError(
            f"{c['id']}: unsupported symbols or length. Check spoken_text."
        )
    return [0, *(vocab[p] for p in phones), 0], indices


def events_for(ids, indices, durations, n):
    if len(ids) != len(durations) or min(durations) < 0 or sum(durations) * 600 != n:
        raise ValueError("Unexpected Kokoro duration format")
    # Each decoder step spans 600 samples of 24 kHz PCM.
    return {
        name: int(sum(durations[:index])) * 250000 for name, index in indices.items()
    }


def tighten(c, folder):
    """Remove only quiet edges; keep protective padding and translate every anchor."""
    import numpy as np

    path = folder / c["audio"]
    signal = np.frombuffer(pcm(path), dtype="<i2")
    active = np.flatnonzero(np.abs(signal.astype("i4")) > 90)
    if not len(active):
        raise ValueError("No speech detected")
    marks = c["anchors"]
    start = max(0, min(int(active[0]), min(marks.values(), default=len(signal))) - 4800)
    stop = min(
        len(signal), max(int(active[-1]) + 1, max(marks.values(), default=0) + 1) + 8160
    )
    c.update(
        trim_start=start,
        trim_end=len(signal) - stop,
        samples=stop - start,
        anchors={k: v - start for k, v in marks.items()},
    )
    save(path, signal[start:stop].tobytes())


def synthesize(plan, options, folder, cache, ffmpeg, run):
    import logging

    import jieba
    import numpy as np
    import onnxruntime as ort
    from misaki.zh import ZHG2P

    jieba.setLogLevel(logging.WARNING)
    speaker = options["speaker"]
    speed = options["rate"]
    if speaker not in SPEAKERS or not 0.5 <= speed <= 1.5:
        raise ValueError("Invalid Kokoro voice or speed")
    prepare()
    zh = ZHG2P(version="1.1", en_callable=english)
    vocab = json.loads((ROOT / "tokenizer.json").read_text(encoding="utf8"))["model"][
        "vocab"
    ]
    styles = np.fromfile(ROOT / (speaker + ".bin"), np.float32).reshape(-1, 256)
    session = None
    hits = []
    cache.mkdir(exist_ok=True, parents=True)
    for i, c in enumerate(plan.values()):
        from .progress import report

        report(folder, "voicing", i, len(plan))
        ids, indices = encode(c, zh, vocab)
        key = hashlib.sha256(
            json.dumps(
                [REV, speaker, speed, ids, indices, RATE, ort.__version__]
            ).encode()
        ).hexdigest()
        wav, meta = cache / (key + ".wav"), cache / (key + ".json")
        c.update(audio=f"{i}.wav", source="model_duration")
        dest = folder / c["audio"]
        if options["cache"] and wav.exists() and meta.exists():
            try:
                data = pcm(wav)
                record = json.loads(meta.read_text())
                if hashlib.sha256(data).hexdigest() != record["digest"]:
                    raise ValueError("Invalid voice cache")
                set_events(c, len(data) // 2, record["events"])
                c["source"] = "model_duration"
                save(dest, data)
                hits.append(c["id"])
                continue
            except (KeyError, ValueError, OSError, EOFError, wave.Error):
                pass
        if session is None:
            cfg = ort.SessionOptions()
            cfg.intra_op_num_threads = 4
            session = ort.InferenceSession(
                str(ROOT / "model.onnx"),
                sess_options=cfg,
                providers=["CPUExecutionProvider"],
            )
        wav24, durations = session.run(
            ["waveform", "duration"],
            {
                "input_ids": np.array([ids], np.int64),
                "style": styles[[len(ids) - 3]],
                "speed": np.array([speed], np.float32),
            },
        )
        if not np.isfinite(wav24).all() or np.max(np.abs(wav24)) < 0.001:
            raise ValueError("Invalid waveform")
        events = events_for(ids, indices, durations.tolist(), len(wav24))
        raw = folder / f"{i}.f32"
        (wav24 / max(1, np.max(np.abs(wav24)) / 0.96)).astype("<f4").tofile(raw)
        run(
            [
                ffmpeg,
                "-loglevel",
                "error",
                "-f",
                "f32le",
                "-ar",
                "24000",
                "-ac",
                "1",
                "-i",
                raw,
                "-ar",
                str(RATE),
                dest,
            ]
        )
        data = pcm(dest)
        set_events(c, len(data) // 2, events)
        c["source"] = "model_duration"
        if options["cache"]:
            save(wav, data)
            meta.write_text(
                json.dumps(dict(events=events, digest=hashlib.sha256(data).hexdigest()))
            )
    for c in plan.values():
        tighten(c, folder)
    report(folder, "voicing", len(plan), len(plan))
    return hits


if __name__ == "__main__":
    import subprocess
    import sys

    job = Path(sys.argv[1])
    request = json.loads((job / "voice_request.json").read_text(encoding="utf8"))
    plan = request["plan"]
    hits = synthesize(
        plan,
        request["options"],
        job,
        ROOT.parent / "voice",
        request["ffmpeg"],
        lambda args: subprocess.run(args, check=True, stdin=subprocess.DEVNULL),
    )
    (job / "voice_response.json").write_text(
        json.dumps(dict(plan=plan, hits=hits)), encoding="utf8"
    )
