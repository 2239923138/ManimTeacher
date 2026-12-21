import asyncio
import json
from unittest.mock import Mock

import pytest

from manim_teacher import audio, gsv, models, preferences, server, timing


@pytest.fixture
def pack(monkeypatch, tmp_path):
    monkeypatch.setattr(models, "ROOT", tmp_path / "models")
    monkeypatch.setattr(gsv, "CACHE", tmp_path / "voice")
    folder = tmp_path / "外部"
    folder.mkdir()
    (folder / "voice.ckpt").write_bytes(b"data")
    (folder / "voice.pth").write_bytes(b"01data")
    (folder / "train.log").write_bytes(b"ignore")
    for label in ("平静", "说话"):
        audio.save(folder / f"{label}-这是参考文本。.wav", b"\x01\0" * timing.RATE * 4)
    return folder


def test_import(pack):
    assert models.import_folder(pack) == "外部"
    assert models.catalog() == [{"name": "外部", "version": "v2", "tones": ["说话", "平静"]}]
    current, tone = models.select("外部")
    assert tone == "说话" and current.refs[tone].parent.name == "参考音频"
    assert not (current.gpt.parent / "train.log").exists()
    with pytest.raises(FileExistsError):
        models.import_folder(pack)
    for name, tone in (("../外部", None), ("外部", "未安装"), ("不存在", None)):
        with pytest.raises(ValueError):
            models.select(name, tone)


@pytest.mark.parametrize("file", ["more.pth", "more.ckpt", "说话-重复.wav"])
def test_ambiguous_import(pack, file):
    (pack / file).write_bytes(next(pack.glob("*.wav")).read_bytes())
    with pytest.raises(ValueError):
        models.import_folder(pack)
    assert not models.catalog()


def test_bad_pack(pack):
    (pack / "voice.pth").write_bytes(b"03data")
    with pytest.raises(ValueError):
        models.import_folder(pack)
    (pack / "voice.pth").write_bytes(b"05data")
    models.import_folder(pack)
    assert models.catalog()[0]["version"] == "v2Pro"
    (models.ROOT / pack.name / "voice.pth").unlink()
    assert models.catalog()[0]["error"]


def test_gsv_cache_and_timing(pack, tmp_path, monkeypatch):
    models.import_folder(pack)
    load = Mock()
    render = Mock(return_value=b"\x10\0" * timing.RATE * 2)
    monkeypatch.setattr(gsv, "load_engine", load)
    monkeypatch.setattr(gsv, "render", render)
    plan = timing.prepare(dict(schema_version=2, scene="Test", cues=[
        dict(id="a", text="你好世界", markers=[dict(id="m", spoken="世界")]),
        dict(id="b", text="测试")
    ]), dict(chars_per_second=5, sentence_pause=0.3))
    opts = dict(speaker=pack.name, tone="说话")
    assert gsv.synthesize(plan, opts, tmp_path)["hits"] == []
    assert load.call_count == 1 and render.call_count == 2
    assert plan["a"]["source"] == "estimated" and plan["a"]["anchors"]["m"] == timing.RATE
    assert plan["b"]["source"] == "pcm" and plan["b"]["samples"] == timing.RATE * 2
    assert gsv.synthesize(plan, opts, tmp_path)["hits"] == ["a", "b"]
    assert load.call_count == 1
    next(gsv.CACHE.glob("*.wav")).write_bytes(b"broken")
    assert len(gsv.synthesize(plan, opts, tmp_path)["hits"]) == 1
    opts["tone"] = "平静"
    assert gsv.synthesize(plan, opts, tmp_path)["hits"] == []
    (models.ROOT / pack.name / "voice.ckpt").write_bytes(b"replaced")
    assert gsv.synthesize(plan, opts, tmp_path)["hits"] == []


def test_migration_and_override(pack, tmp_path, monkeypatch):
    models.import_folder(pack)
    old = dict(speaker="zf_001", voice="off", progress=False, keep_preview=False)
    file = tmp_path / "prefs.json"
    file.write_text(json.dumps(old))
    monkeypatch.setattr(preferences, "FILE", file)
    prefs = server.get_preferences()
    assert prefs["speaker"] == "派蒙" and prefs["tone"] == "说话"
    assert prefs["engine"] == "gpt-sovits" and prefs["voice_packs"] == models.catalog()
    assert prefs["voice"] == "off" and not prefs["progress"] and not prefs["keep_preview"]
    monkeypatch.setattr(server.worker, "submit", lambda *args, **kwargs: kwargs)
    job = asyncio.run(server.build_video("demo", voice=True, speaker="外部", tone="平静", wait=False))
    assert (job["speaker"], job["tone"]) == ("外部", "平静")
    assert json.loads(file.read_text()) == old
