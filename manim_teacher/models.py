"""Download only explicitly requested, versioned Kokoro assets."""

import hashlib
import shutil
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "cache/kokoro"
REV = "6cc0f0d2ebe369a68b0df87c2b65c1af8c0ac3e3"
URL = f"https://huggingface.co/onnx-community/Kokoro-82M-v1.1-zh-ONNX/resolve/{REV}/"
FILES = {
    "onnx/model.onnx": "94b973941b1852754f979be5d5e20be666d5c81d9bb886b88ae1dc85c9b895ca",
    "tokenizer.json": "5715a60b09d5e4b9074435d68c6ccd5675b9d48b220e109fdea3cda681e23d15",
    "voices/zf_001.bin": "0a89ec12bb93fb9c74077924daf02568baad64e1f869389f5aaee01a386035f8",
    "voices/zm_010.bin": "73b088f7e0dc47adca4d6a642ee68843df90ff56ec2800c29d96609989d6de0a",
}
SPEAKERS = ("zf_001", "zm_010")


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def prepare(download=False):
    ROOT.mkdir(parents=True, exist_ok=True)
    for remote, sha in FILES.items():
        path = ROOT / Path(remote).name
        if path.is_file() and digest(path) == sha:
            continue
        if not download:
            raise RuntimeError(
                f"Missing or damaged {path.name}. Run python -m manim_teacher.models"
            )
        print(f"Downloading {remote}", flush=True)
        with tempfile.NamedTemporaryFile(dir=ROOT, delete=False) as f:
            part = Path(f.name)
            with urllib.request.urlopen(URL + remote, timeout=120) as resp:
                shutil.copyfileobj(resp, f)
        if digest(part) != sha:
            raise ValueError(f"Digest mismatch: {remote}")
        part.replace(path)


def remove():
    """Only remove known, unmodified files belonging to this model."""
    if ROOT.resolve() != ROOT.absolute():
        raise ValueError("Model directory is redirected")
    paths = []
    for remote, sha in FILES.items():
        path = ROOT / Path(remote).name
        if path.is_symlink() or digest(path) != sha:
            raise ValueError(f"Modified model file: {path.name}")
        paths.append(path)
    for path in paths:
        path.unlink()


if __name__ == "__main__":
    import importlib.util
    import subprocess
    import sys

    if sys.argv[1:] == ["--remove"]:
        remove()
        raise SystemExit()

    if "--with-runtime" in sys.argv and any(
        importlib.util.find_spec(m) is None
        for m in ("misaki", "onnxruntime", "pypinyin")
    ):
        subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "--python",
                sys.executable,
                "-r",
                str(ROOT.parents[1] / "requirements-voice.txt"),
            ],
            check=True,
        )
    prepare(True)
    print("Verified Kokoro v1.1-zh, zf_001 and zm_010")
