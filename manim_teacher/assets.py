"""Installed teaching assets and the pinned, data-only GitHub catalogue."""

import hashlib
import json
import os
import stat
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
        if rel.startswith("cache/kokoro"):
            group = "语音模型"
        if rel.startswith("cache/python"):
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


if __name__ == "__main__":
    print(json.dumps(usage()))
