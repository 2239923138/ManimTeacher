"""GPT-SoVITS batch inference in its own interpreter, one model load per job."""

import hashlib
import json
import os
import sys
import uuid
import wave
from pathlib import Path

from . import audio, models, progress, timing

CACHE = models.APP / "cache/voice"


def command(folder):
    if not models.installed():
        raise FileNotFoundError("GPT-SoVITS 环境未就绪，请检查 MT_GSV_HOME")
    return [models.PYTHON, "-m", "manim_teacher.gsv", folder]


def environment():
    return dict(os.environ, PYTHONPATH=str(models.APP), PYTHONUTF8="1",
                NLTK_DATA=str(models.RUNTIME / "nltk_data"), HF_HUB_OFFLINE="1", TORCH_FORCE_WEIGHTS_ONLY_LOAD="1")


def load_engine(pack, folder):
    os.chdir(models.SOURCE)
    os.environ["PATH"] = str(models.SOURCE) + os.pathsep + os.environ["PATH"]
    sys.path[:0] = [str(models.SOURCE), str(models.SOURCE / "GPT_SoVITS")]
    import jieba.posseg
    import torch

    sys.modules.setdefault("jieba_fast", jieba)
    sys.modules.setdefault("jieba_fast.posseg", jieba.posseg)
    from TTS_infer_pack.TTS import TTS, TTS_Config
    from utils import HParams

    cuda = torch.cuda.is_available()
    cfg = TTS_Config({"custom": dict(
        TTS_Config.default_configs[pack.version], device="cuda" if cuda else "cpu",
        is_half=cuda, t2s_weights_path=str(pack.gpt), vits_weights_path=str(pack.sovits)
    )})
    cfg.configs_path = str(folder / "gsv.yaml")
    with torch.serialization.safe_globals([(HParams, "utils.HParams")]):
        engine = TTS(cfg)
    if cfg.version != pack.version:
        raise ValueError(f"模型版本不匹配：{pack.version} / {cfg.version}")
    return engine


def render(engine, ref, text):
    import numpy as np
    from scipy.signal import resample_poly

    [(rate, samples)] = list(engine.run(dict(
        text=text, text_lang="zh", ref_audio_path=str(ref),
        prompt_text=ref.stem.split("-", 1)[1], prompt_lang="all_zh",
        seed=8, text_split_method="cut0", batch_size=4, parallel_infer=True,
        fragment_interval=0.25,
    )))
    if samples.dtype != np.int16 or samples.ndim != 1 or not samples.any():
        raise ValueError("GPT-SoVITS 未返回有效的单声道音频")
    pcm = resample_poly(samples.astype(np.float32), timing.RATE, rate)
    return np.clip(np.rint(pcm), -32768, 32767).astype("<i2").tobytes()


def fingerprint(pack, ref):
    h = hashlib.sha256()
    for path in (Path(__file__), pack.gpt, pack.sovits, ref):
        with path.open("rb") as f:
            h.update(hashlib.file_digest(f, "sha256").digest())
    h.update(json.dumps([pack.version, ref.name, timing.RATE]).encode())
    return h


def cached(path):
    try:
        data = audio.pcm(path)
        if hashlib.sha256(data).hexdigest() == json.loads(path.with_suffix(".json").read_text())["digest"]:
            return data
    except (OSError, ValueError, KeyError, TypeError, EOFError, wave.Error):
        pass


def store(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_name(uuid.uuid4().hex + ".tmp")
    audio.save(tmp, data)
    tmp.replace(path)
    tmp.write_text(json.dumps(dict(digest=hashlib.sha256(data).hexdigest())))
    tmp.replace(path.with_suffix(".json"))


def synthesize(plan, options, folder):
    pack, tone = models.select(options["speaker"], options.get("tone"))
    ref = pack.refs[tone]
    base = fingerprint(pack, ref)
    engine = None
    hits = []
    for i, cue in enumerate(plan.values()):
        text = cue["spoken_text"]
        key = base.copy()
        key.update(text.encode())
        path = CACHE / (key.hexdigest() + ".wav")
        use_cache = options.get("cache", True)
        data = cached(path) if use_cache else None
        if data:
            hits.append(cue["id"])
        else:
            if engine is None:
                engine = load_engine(pack, folder)
            data = render(engine, ref, text)
            if use_cache:
                store(path, data)
        cue.update(audio=f"{i}.wav", samples=len(data) // 2)
        audio.save(folder / cue["audio"], data)
        if cue["offsets"]:
            timing.estimate(cue, samples=cue["samples"])
        else:
            cue["source"] = "pcm"
        progress.report(folder, "voicing", i + 1, len(plan))
    return dict(plan=plan, hits=hits, version=pack.version, tone=tone)


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    request = json.loads((folder / "voice_request.json").read_text(encoding="utf8"))
    result = synthesize(folder=folder, **request)
    (folder / "voice_response.json").write_text(json.dumps(result), encoding="utf8")
