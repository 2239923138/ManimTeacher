"""Deliver a named published version. Never use arbitrary paths from a manifest."""

import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from . import pipeline


def recompose(job_id, burn, show_progress=False, *, wait=True, timeouts=None):
    from . import worker

    _, data = pipeline.published(job_id)
    build = pipeline.build_video if wait else worker.submit
    return build(data["project"], data["quality"], None, burn, reuse_job=job_id,
                 show_progress=show_progress, timeouts=timeouts)


def export(job_id, destination, include_source=False):
    folder, data = pipeline.published(job_id)
    base = Path(destination).expanduser()
    if not base.is_absolute() or str(base).startswith(("//", "\\\\")):
        raise ValueError("Choose an absolute local directory")
    base = base.resolve()
    project = data["project"]
    target = base / f"{project}-{data['quality']}-{job_id}"
    source = pipeline.project_path(pipeline.config(), project, data["quality"])
    if base.is_relative_to(source) or base.is_relative_to(folder.parent):
        raise ValueError("Export outside the project source and video library")
    if target.exists():
        raise FileExistsError(target)
    names = ["final.mp4", "compatibility/final.srt",
             "subtitles.ass" if data["burn_in"] else "final.ass"]
    files = {}
    for name in names:
        path = folder / name
        if path.resolve() != path or not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing or redirected output {name}")
        files[name] = path
    if include_source:
        for name in ("scene.py", "narration.json"):
            if not (source / name).is_file():
                raise FileNotFoundError(name)
        for path in source.rglob("*"):
            rel = path.relative_to(source)
            if path.is_symlink() or path.is_junction():
                raise ValueError(f"Redirected source {rel}")
            if (any(part.startswith(".") or part == "__pycache__" for part in rel.parts)
                    or path.name.endswith(".local.json") or not path.is_file()):
                continue
            if path.suffix.lower() in {".py", ".json", ".svg", ".png", ".jpg", ".jpeg", ".csv", ".npy"}:
                files["current-source/" + rel.as_posix()] = path
    base.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=base) as tmp:
        package = Path(tmp) / "package"
        for name, src in files.items():
            out = package / name
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, out)
        package.rename(target)
    return dict(state="exported", directory=str(target), files=list(files),
                source="current" if include_source else None)
