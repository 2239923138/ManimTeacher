"""Installed teaching assets and the pinned, data-only GitHub catalogue."""

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

from .preferences import ROOT

BASE = ROOT / "examples/ip"
INSTALLED = ROOT / "resources/installed"
REVISION = "d8d16b472ba00a211b49d3f486d0e1b6634dc149"
REMOTE = f"https://raw.githubusercontent.com/2239923138/ManimTeacher/{REVISION}/"
CATALOG = json.loads((ROOT / "resources/catalog/index.json").read_text(encoding="utf8"))
PACKS = {item["key"]: item for item in CATALOG["packages"]}


def base_size():
    return sum(
        (BASE / name).stat().st_size
        for name in ("scene.py", "narration.json")
        if (BASE / name).is_file()
    )


def packages():
    """Never request network data to list installed resources."""
    result = []
    if INSTALLED.resolve() != INSTALLED.absolute():
        return result
    for key, item in PACKS.items():
        path = INSTALLED / (key + ".svg")
        if path.is_file() and not path.is_symlink():
            result.append(
                {
                    "key": key,
                    "title": item["title"],
                    "description": item["description"],
                    "installed": True,
                    "path": str(path),
                    "size": path.stat().st_size,
                }
            )
    return result


def fetch(name, limit):
    with urlopen(REMOTE + name, timeout=15) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("下载的资源超过了预期大小。")
    return data


def available():
    """Only offer entries that agree with the catalogue shipped with the app."""
    if json.loads(fetch("index.json", 65536)) != CATALOG:
        raise ValueError("远程资源索引与当前版本不匹配。")
    installed = {p["key"] for p in packages()}
    return [item for key, item in PACKS.items() if key not in installed]


def change_pack(key, install):
    if key not in PACKS:
        raise ValueError("未知资源")
    item = PACKS[key]
    dest = INSTALLED / (key + ".svg")
    if INSTALLED.resolve() != INSTALLED.absolute() or dest.is_symlink():
        raise ValueError("资源目录不可重定向")
    if install:
        data = fetch(dest.name, item["size"])
        if (
            len(data) != item["size"]
            or hashlib.sha256(data).hexdigest() != item["sha256"]
        ):
            raise ValueError("资源校验失败，未安装。")
        INSTALLED.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as handle:
            handle.write(data)
    else:
        if (
            dest.stat().st_size != item["size"]
            or hashlib.sha256(dest.read_bytes()).hexdigest() != item["sha256"]
        ):
            raise ValueError("文件已被修改，请先手动备份。")
        dest.unlink()


def usage(root=ROOT):
    """Logical bytes under the app directory. Never follow junctions or links."""
    sizes = dict.fromkeys(
        ["运行环境", "语音模型", "资源包", "制作记录", "视频成品", "缓存", "其他文件"],
        0,
    )
    pending = [root]
    while pending:
        here = pending.pop()
        rel = here.relative_to(root).as_posix()
        key = rel.split("/")[0]
        group = {
            ".venv": "运行环境",
            ".runtime": "运行环境",
            "jobs": "制作记录",
            "output": "视频成品",
            "cache": "缓存",
            "resources": "资源包",
            "examples": "资源包",
        }.get(key, "其他文件")
        if key == "voice_models" or rel.startswith(("cache/kokoro", "cache/gsv/weights", "cache/gsv/GPT-SoVITS-main/GPT_SoVITS/pretrained_models")):
            group = "语音模型"
        elif rel.startswith(("cache/python", "cache/gsv/env", "cache/gsv/GPT-SoVITS-main", "cache/gsv/nltk_data")):
            group = "运行环境"
        try:
            with os.scandir(here) as entries:
                for item in entries:
                    try:
                        info = item.stat(follow_symlinks=False)
                        if (
                            getattr(info, "st_file_attributes", 0)
                            & stat.FILE_ATTRIBUTE_REPARSE_POINT
                        ):
                            continue
                        if stat.S_ISDIR(info.st_mode):
                            pending.append(Path(item.path))
                        elif stat.S_ISREG(info.st_mode):
                            sizes[group] += info.st_size
                    except OSError:
                        continue
        except OSError:
            continue
    return sizes


def clean_cache(root=ROOT):
    cache = root / "cache"
    if not cache.exists():
        return
    uv_cache = cache / "uv"
    voice = cache / "voice"
    tag = uv_cache / "CACHEDIR.TAG"
    for path in (cache, uv_cache, voice, tag):
        if path.is_symlink() or path.is_junction():
            raise ValueError("缓存路径异常")
    guard = cache / ".cleaning"
    guard.mkdir()
    try:
        base = root / "examples"
        config = json.loads((base / "config.json").read_text(encoding="utf-8-sig"))
        if any((base / config["output_root"]).glob("*/*/.busy")):
            raise ValueError("有任务正在制作")
        if uv_cache.exists() and any(uv_cache.iterdir()):
            if not tag.read_bytes().startswith(b"Signature: 8a477f597d28d172789f06886806bc55"):
                raise ValueError("无法确认 uv 缓存目录")
            local = root / ".venv/Scripts/uv.exe"
            uv = str(local) if local.is_file() else shutil.which("uv")
            if not uv:
                raise FileNotFoundError("uv")
            subprocess.run([uv, "cache", "clean", "--cache-dir", str(uv_cache)],
                           check=True, timeout=180)
        if voice.is_dir():
            for path in voice.iterdir():
                if (re.fullmatch(r"[0-9a-f]{64}\.(wav|json)", path.name)
                        and not path.is_symlink() and path.is_file()):
                    path.unlink()
    finally:
        guard.rmdir()


if __name__ == "__main__":
    if sys.argv[1:] == ["--clean"]:
        clean_cache()
    else:
        print(json.dumps(usage()))
