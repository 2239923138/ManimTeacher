"""Index published versions only. Never use manifest paths as deletion targets."""

import re
from datetime import datetime

from . import models, pipeline, preferences

CLEANUP_FAILED = 3


def root():
    base = pipeline.ROOT / "examples"
    return (base / pipeline.read(base / "config.json")["output_root"]).resolve()


def redirected(path):
    return path.is_symlink() or path.is_junction()


def inspect(folder):
    job = folder.name
    quality = folder.parent.name
    project = folder.parent.parent.name
    if not (re.fullmatch("[0-9a-f]{32}", job)
            and quality in ("preview", "final")
            and re.fullmatch(r"[\w][\w -]*", project)):
        raise ValueError("无效版本")
    manifest = folder / "manifest.json"
    movie = folder / "final.mp4"
    if any(redirected(p) for p in (folder.parent.parent, folder.parent, folder, manifest, movie)):
        raise ValueError("跳过重定向路径")
    data = pipeline.read(manifest)
    if (not isinstance(data, dict) or data.get("state") != "succeeded"
            or (data.get("job_id"), data.get("project"), data.get("quality"))
            != (job, project, quality) or not movie.is_file()):
        raise ValueError("成片清单不完整")
    return data


def versions(destination):
    for folder in destination.iterdir():
        try:
            data = inspect(folder)
            stamp = (folder / "manifest.json").stat().st_mtime_ns
            yield stamp, folder, data
        except (ValueError, OSError):
            continue


def project_title(projects, name):
    source = projects / name
    script = source / "narration.json"
    try:
        if not redirected(source) and not redirected(script) and script.is_file():
            return pipeline.lesson_title(pipeline.read(script))
    except (OSError, ValueError):
        # The lesson may be missing or mid-edit. Published versions still work.
        pass
    return ""


def catalog():
    rows = []
    base = pipeline.ROOT / "examples"
    projects = base / pipeline.read(base / "config.json")["projects_root"]
    for project in root().glob("*"):
        if redirected(project) or not project.is_dir():
            continue
        title = project_title(projects, project.name)
        for quality in ("preview", "final"):
            dest = project / quality
            if redirected(dest) or not dest.is_dir():
                continue
            for stamp, folder, data in versions(dest):
                files = list(folder.iterdir())
                compat = folder / "compatibility"
                if not redirected(compat) and compat.is_dir():
                    files.extend(compat.iterdir())
                size = sum(f.stat().st_size for f in files if not redirected(f) and f.is_file())
                rows.append((stamp, dict(
                    title=title or pipeline.lesson_title(data) or project.name,
                    project=project.name, job=folder.name, quality=quality,
                    date=datetime.fromtimestamp(stamp / 1e9).strftime("%Y-%m-%d  %H:%M:%S"),
                    size=f"{size / 1048576:.1f} MB",
                    legacyVoice=data.get("mode") in ("kokoro", "windows"),
                    sound="测试音" if data.get("mode") == "mock" else
                          "有配音" if data.get("voice_used") else "无配音",
                )))
    rows.sort(key=lambda pair: pair[0], reverse=True)
    return [r for _, r in rows]


def locate(row):
    folder = root() / row["project"] / row["quality"] / row["job"]
    inspect(folder)
    return folder


def recycle(path):
    from PySide6.QtCore import QFile

    if not QFile(str(path)).moveToTrash():
        raise OSError("移入回收站失败，请检查文件占用和磁盘设置")


def remove(row):
    folder = locate(row)
    dest = folder.parent
    guard = dest / ".busy"
    try:
        guard.mkdir()
    except FileExistsError:
        raise ValueError("该项目正在制作或整理，请稍后重试") from None
    try:
        inspect(folder)
        allowed = {"manifest.json", "timeline.json", "silent.mp4", "final.mp4",
                   "narration.wav", "final.ass", "subtitles.ass", "subtitles.srt",
                   "compatibility", "compatibility/final.srt"}
        for path in folder.rglob("*"):
            name = path.relative_to(folder).as_posix()
            if redirected(path) or name not in allowed or path.is_dir() != (name == "compatibility"):
                raise ValueError("目录中有额外文件，请先打开目录检查")
        latest = dest / "latest.json"
        if redirected(latest):
            raise ValueError("版本指针异常")
        current = pipeline.read(latest) if latest.exists() else {}
        if not isinstance(current, dict):
            raise ValueError("版本指针异常")
        if current.get("job_id") != folder.name:
            recycle(folder)
            return
        previous = max((v for v in versions(dest) if v[1] != folder),
                       key=lambda v: v[0], default=None)
        if previous:
            pipeline.write(latest, previous[2])
        else:
            latest.unlink()
        try:
            recycle(folder)
        except OSError:
            pipeline.write(latest, current)
            raise
    finally:
        guard.rmdir()


def preview_intermediates(row):
    """Only collect generated media from the matching, completed preview job."""
    folder = pipeline.JOBS / row["job"]
    if not folder.exists():
        return []
    status = folder / "status.json"
    if any(redirected(p) for p in (pipeline.JOBS, folder, status)):
        raise ValueError("预览记录路径异常")
    data = pipeline.read(status)
    if not isinstance(data, dict) or any(data.get(k) != v for k, v in (
        ("job_id", row["job"]), ("project", row["project"]),
        ("quality", "preview"), ("state", "succeeded"),
    )):
        raise ValueError("预览记录不匹配")
    files = []
    media = folder / "media"
    if redirected(media):
        raise ValueError("预览渲染路径异常")
    if media.is_dir():
        for path in media.rglob("*"):
            if redirected(path) or (not path.is_dir() and not re.fullmatch(
                r"(?:Tex|texts)/[0-9a-f]{16}\.(?:tex|svg)|"
                r"videos/scene/480p15/partial_movie_files/[^/]+/"
                r"(?:uncached_\d+\.mp4|partial_movie_file_list\.txt)",
                path.relative_to(media).as_posix(),
            )):
                raise ValueError("预览渲染目录中有额外文件")
        files.append(media)
    mode = data.get("mode")
    if mode in ("windows", "kokoro", models.ENGINE, "mock"):
        plan_path = folder / "plan.json"
        if redirected(plan_path):
            raise ValueError("预览配音路径异常")
        plan = pipeline.read(plan_path)["plan"]
        for i, cue in enumerate(plan.values()):
            if cue.get("audio") != f"{i}.wav":
                continue
            names = [f"{i}.wav"]
            if mode == "kokoro":
                names.append(f"{i}.f32")
            elif mode == "windows":
                names.append(f"native{i}.wav")
            for name in names:
                path = folder / name
                if path.is_file() and not redirected(path):
                    files.append(path)
    return files


def produce(job, *, delete_preview=False):
    row = next((r for r in catalog() if r["job"] == job and r["quality"] == "preview"), None)
    if not row:
        raise ValueError("预览已不存在")
    data = inspect(locate(row))
    mode = data["mode"]
    if mode in ("windows", "kokoro"):
        prefs = preferences.load()
        mode = models.ENGINE
        data.update(speaker=prefs["speaker"], tone=prefs["tone"])
    if mode not in (models.ENGINE, "silent", "mock"):
        raise ValueError("无法识别配音设置")
    result = pipeline.build_video(
        row["project"], quality="final", voice=mode == models.ENGINE, tone=data.get("tone"),
        engine=mode, mock=mode == "mock", speaker=data.get("speaker"),
        burn=data["burn_in"], show_progress=True, preview_job=job,
    )
    if delete_preview and result["state"] == "succeeded":
        try:
            final = root() / row["project"] / "final" / result["job_id"]
            if inspect(final).get("preview_job") != job or not (final / "final.mp4").stat().st_size:
                raise ValueError("成品与预览不匹配")
            files = preview_intermediates(row)
            remove(row)
            for path in files:
                recycle(path)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            # Publishing succeeded even if a file is locked or cannot be recycled.
            result["preview_cleanup_error"] = str(exc)
    return result


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser()
    parser.add_argument("job")
    parser.add_argument("--delete-preview", action="store_true")
    args = parser.parse_args()
    result = produce(args.job, delete_preview=args.delete_preview)
    if result["state"] != "succeeded":
        raise SystemExit(result.get("error", "Render failed"))
    if "preview_cleanup_error" in result:
        print(result["preview_cleanup_error"], file=sys.stderr)
        raise SystemExit(CLEANUP_FAILED)
