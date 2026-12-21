"""Local GPT-SoVITS packs. Discovery never imports torch or unpickles weights."""

import os
import shutil
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
ROOT = APP / "voice_models/GPT-SoVITS"
RUNTIME = Path(os.environ.get("MT_GSV_HOME", APP / "cache/gsv")).resolve()
PYTHON = RUNTIME / "env/Scripts/python.exe"
SOURCE = RUNTIME / "GPT-SoVITS-main"
DEFAULT_SPEAKER = "派蒙"
DEFAULT_TONE = "说话"
ENGINE = "gpt-sovits"


def installed():
    return PYTHON.is_file() and all((SOURCE / "GPT_SoVITS" / file).is_file() for file in (
        "TTS_infer_pack/TTS.py", "pretrained_models/chinese-roberta-wwm-ext-large/pytorch_model.bin",
        "pretrained_models/chinese-hubert-base/pytorch_model.bin", "text/G2PWModel/g2pW.onnx",
        "pretrained_models/fast_langdetect/lid.176.bin",
    ))


def local(path):
    return not path.is_symlink() and not path.is_junction()


def version(path):
    # Match upstream process_ckpt for exported two-stage models, including old ZIPs.
    with path.open("rb") as f:
        header = f.read(2)
    if header == b"PK":
        size = path.stat().st_size
        if size < 700 * 1024**2:
            return "v1" if size < 82978 * 1024 else "v2"
    versions = {b"00": "v1", b"01": "v2", b"05": "v2Pro", b"06": "v2ProPlus"}
    if header not in versions:
        raise ValueError("当前只支持 GPT-SoVITS V1、V2、V2Pro 和 V2ProPlus 双权重包")
    return versions[header]


@dataclass
class Pack:
    name: str
    gpt: Path
    sovits: Path
    version: str
    refs: dict[str, Path]

    def info(self):
        return dict(name=self.name, version=self.version, tones=list(self.refs))


def inspect(folder):
    if not local(folder) or not folder.is_dir() or folder.name.startswith("."):
        raise ValueError("请选择本地语音包目录")

    def weight(ext):
        files = [p for p in folder.glob("*." + ext) if local(p) and p.is_file()]
        if len(files) != 1 or not files[0].stat().st_size:
            raise ValueError(f"语音包需要一份 .{ext} 权重")
        return files[0]

    gpt, sovits = weight("ckpt"), weight("pth")
    refs = {}
    for base in (folder, folder / "参考音频"):
        if not local(base):
            continue
        for file in sorted(base.glob("*.wav")):
            if not local(file) or not file.is_file() or not file.stat().st_size:
                continue
            label, _, text = file.stem.partition("-")
            if label.strip() and text.strip():
                try:
                    with wave.open(str(file)) as recording:
                        rate = recording.getframerate()
                        if not 3 * rate <= recording.getnframes() <= 10 * rate:
                            raise ValueError(f"参考音频应为 3 到 10 秒：{file.name}")
                except (wave.Error, EOFError) as exc:
                    raise ValueError(f"需要 PCM WAV 参考音频：{file.name}") from exc
                if label in refs:
                    raise ValueError(f"参考语气重名，请区分文件名前缀：{label}")
                refs[label] = file
    if not refs:
        raise ValueError("请提供参考录音，文件名格式为 语气-台词.wav")
    refs = dict(sorted(refs.items(), key=lambda pair: (pair[0] != DEFAULT_TONE, pair[0])))
    return Pack(folder.name, gpt, sovits, version(sovits), refs)


def catalog():
    packs = []
    for folder in sorted(ROOT.glob("*")):
        if folder.name.startswith(".") or not folder.is_dir():
            continue
        try:
            packs.append(inspect(folder).info())
        except (ValueError, OSError) as exc:
            packs.append(dict(name=folder.name, version="", tones=[], error=str(exc)))
    return packs


def select(name, tone=None):
    if not name or name.startswith(".") or Path(name).name != name or ":" in name:
        raise ValueError("无效语音包名称")
    if not (ROOT / name).is_dir():
        raise ValueError(f"未安装 GPT-SoVITS 语音包：{name}")
    pack = inspect(ROOT / name)
    tone = tone or next(iter(pack.refs))
    if tone not in pack.refs:
        raise ValueError(f"{name} 没有参考语气：{tone}")
    return pack, tone


def import_folder(folder):
    pack = inspect(folder)
    ROOT.mkdir(parents=True, exist_ok=True)
    dest = ROOT / pack.name
    if dest.exists():
        raise FileExistsError("已有同名语音包，未覆盖")
    # Only bring in the weights and matching references, never scripts or logs.
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        staged = Path(tmp) / pack.name
        refs = staged / "参考音频"
        refs.mkdir(parents=True)
        for file in (pack.gpt, pack.sovits):
            shutil.copyfile(file, staged / file.name)
        for file in pack.refs.values():
            shutil.copyfile(file, refs / file.name)
        inspect(staged)
        staged.rename(dest)
    return pack.name


if __name__ == "__main__":
    if not installed():
        raise SystemExit("GPT-SoVITS 环境未就绪，请按 README 配置 MT_GSV_HOME")
    print("GPT-SoVITS:", SOURCE)
    print(catalog())
