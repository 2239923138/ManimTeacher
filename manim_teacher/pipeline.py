import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from contextlib import ExitStack
from math import ceil
from pathlib import Path

from . import audio, gsv, models, preferences, progress, subtitles, timing, validation

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT / "jobs"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def lesson_title(data):
    """Optional display text only. Project IDs remain the filesystem keys."""
    title = data.get("title") if isinstance(data, dict) else None
    return " ".join(title.split()) if isinstance(title, str) else ""


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(path)


def get_status(job_id):
    if not re.fullmatch("[0-9a-f]{32}", job_id):
        raise ValueError("Invalid job ID")
    folder = JOBS / job_id
    status = folder / "status.json"
    data = read(status)
    if data["state"] not in ("failed", "succeeded"):
        pid = data.get("worker_pid")
        if not pid and data["state"] == "queued" and (folder / "worker.json").exists():
            pid = read(folder / "worker.json")["pid"]
        if pid and not progress.alive(pid):
            data = read(status)  # May have finished during the check.
            if data["state"] not in ("failed", "succeeded"):
                data.update(stage=data["state"], state="failed", error_code="WORKER_EXIT",
                            error="制作进程已退出，请检查 build.log，确认中断后重新提交")
        if "started_at" in data and data["state"] not in ("failed", "succeeded"):
            data["elapsed_seconds"] = round(max(0, time.time() - data["started_at"]), 2)
    return progress.details(folder, data)


def config():
    base = ROOT / "examples"
    cfg = read(base / "config.json")
    if (base / "config.local.json").exists():
        cfg["render"].update(read(base / "config.local.json"))
    return cfg


def project_path(cfg, project, quality, *, output=False):
    if (not re.fullmatch(r"[\w][\w -]*", project) or project.endswith(" ")
            or quality not in ("preview", "final")):
        raise ValueError("Invalid project or quality")
    key = "output_root" if output else "projects_root"
    base = (ROOT / "examples" / cfg[key]).resolve()
    folder = base / project
    if output:
        folder /= quality
    if folder.resolve() != folder:
        raise ValueError("Invalid project path")
    return folder


def load_lesson(cfg, project, quality, *, lint=False):
    source = project_path(cfg, project, quality)
    for name in ("scene.py", "narration.json"):
        if (source / name).resolve().parent != source:
            raise ValueError("Invalid project file")
    data = read(source / "narration.json")
    plan = timing.prepare(data, cfg["timeline"])
    validation.check_captions(plan)
    warnings = validation.inspect_scene(source / "scene.py", data["scene"], plan, lint=lint)
    return source, data, plan, warnings


def validate_project(project, quality="preview"):
    try:
        cfg = config()
        _, data, plan, warnings = load_lesson(cfg, project, quality, lint=True)
        fps = cfg["render"][quality]["fps"]
        rows, notes = validation.estimate_plan(plan, fps)
        total = sum(r["planned_frames"] + r["pause_frames"] for r in rows)
        return dict(state="validated", title=lesson_title(data), project=project,
                    fps=fps, sync_level="estimated", estimated_frames=total,
                    estimated_seconds=total / fps, cues=rows, warnings=warnings + notes)
    except (ValueError, SyntaxError, OSError, LookupError, TypeError, AttributeError) as exc:
        return dict(state="failed", stage="validating", error_code=type(exc).__name__, error=str(exc))


def published(job, project=None, quality=None):
    from .videos import inspect

    saved = get_status(job)
    if (saved["state"] != "succeeded" or saved["job_id"] != job
            or project is not None and project != saved["project"]
            or quality is not None and quality != saved["quality"]):
        raise ValueError("Expected a successful job with the same project and quality")
    folder = project_path(config(), saved["project"], saved["quality"], output=True) / job
    return folder, inspect(folder)


def timeout_budget(stage, seconds, fps, settings):
    override = settings.get(stage)
    if override is not None:
        if type(override) is not int or override <= 0:
            raise ValueError(f"Invalid timeout for {stage}")
        return override
    factor = {"voicing": 6, "rendering": 6 if fps == 60 else 3, "composing": 3}
    return max(900, ceil(seconds * factor.get(stage, 1)))


def acquire_lock(destination, stack):
    guard = destination / ".busy"
    try:
        if os.name == "nt":
            # Windows removes the lock even if a stdio host closes its whole job object.
            # O_EXCL also respects the legacy directory lock used by the video library.
            fd = os.open(guard, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_TEMPORARY)
            stack.callback(os.close, fd)
        else:
            guard.mkdir()
            stack.callback(guard.rmdir)
    except OSError as exc:
        if not isinstance(exc, FileExistsError) and not guard.exists():
            raise
        raise ValueError(f"Project busy: {guard}. Check the active job before retrying.") from None


def build_video(
    project,
    quality="preview",
    voice=None,
    burn=None,
    mock=False,
    engine=None,
    speaker=None,
    show_progress=False,
    preview_job=None,
    reuse_job=None,
    timeouts=None,
    _job=None,
    tone=None,
):
    job = _job or uuid.uuid4().hex
    folder = JOBS / job
    folder.mkdir(parents=True, exist_ok=bool(_job))
    log = folder / "build.log"
    log.touch()
    state = dict(
        job_id=job, project=project, quality=quality, log=str(log), warnings=[], stages=[],
        started_at=time.time(), worker_pid=os.getpid(), stage_seconds={}
    )
    status = folder / "status.json"

    last = time.monotonic()

    def finish_stage():
        nonlocal last
        now = time.monotonic()
        if "state" in state:
            state["stage_seconds"][state["state"]] = round(now - last, 3)
        last = now
        state["elapsed_seconds"] = round(time.time() - state["started_at"], 3)

    def stage(name):
        finish_stage()
        # Keep the entire sequence even when several stages fit in one UI poll.
        if name != "failed":
            state["stages"].append(name)
        state.update(state=name)
        write(status, state)

    def run(cmd, env=None):
        with log.open("ab") as f:
            subprocess.run(
                cmd,
                cwd=folder,
                env=env,
                check=True,
                stdin=subprocess.DEVNULL,
                stdout=f,
                stderr=f,
                timeout=timeout_budget(state["state"], seconds, fps, limits),
            )

    locks = ExitStack()
    try:
        stage("validating")
        if show_progress:
            try:
                preferences.launch(job)
            except OSError as error:
                state["warnings"].append(f"Progress window unavailable: {error}")
        cfg = config()
        render = cfg["render"]
        limits = {**render.get("timeouts", {}), **(timeouts or {})}
        for key in limits:
            if key not in ("voicing", "rendering", "composing"):
                raise ValueError(f"Unknown timeout stage {key}")
            timeout_budget(key, 0, 15, limits)
        destination = project_path(cfg, project, quality, output=True)
        fps = render[quality]["fps"]
        if fps not in (15, 60):
            raise ValueError("Unsupported FPS")
        if burn is None:
            burn = cfg["subtitle"]["burn_in"]
        enabled = cfg["voice"]["enabled"] if voice is None else voice
        mode = (
            "mock"
            if mock
            else ((engine or cfg["voice"]["engine"]) if enabled else "silent")
        )
        if mode not in (models.ENGINE, "mock", "silent"):
            raise ValueError("Voice engine unavailable")
        state.update(mode=mode, burn_in=burn)
        if reuse_job:
            state["reuse_job"] = reuse_job
            state["cache_hits"] = []
        else:
            source, data, plan, notes = load_lesson(cfg, project, quality)
            state["warnings"].extend(notes)
            if title := lesson_title(data):
                state["title"] = title
            seconds = sum(max(c["reading"], c.get("min_duration", 0)) + c["pause_after"]
                          for c in plan.values())
        if preview_job is not None:
            if reuse_job or quality != "final" or fps != 60 or render[quality]["height"] != 1080:
                raise ValueError("Expected 1080p60 final preset")
            published(preview_job, project, "preview")
            state["preview_job"] = preview_job
        write(status, state)
        destination.mkdir(parents=True, exist_ok=True)
        acquire_lock(destination, locks)
        if (ROOT / "cache/.cleaning").exists():
            raise ValueError("Cache cleanup in progress")
        py = render["python"] or sys.executable
        ff = subprocess.check_output(
            [py, "-c", "import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())"],
            cwd=folder,
            stdin=subprocess.DEVNULL,
            text=True,
            timeout=30,
        ).strip()
        if reuse_job:
            previous, old = published(reuse_job, project, quality)
            mode = old["mode"]
            for key in ("mode", "voice_used", "speaker", "tone", "model_version", "title", "cue_count",
                        "sync_level", "preview_job", "warnings"):
                if key in old:
                    if key == "warnings":
                        state[key].extend(old[key])
                    else:
                        state[key] = old[key]
            stage("reusing")
            names = ["silent.mp4", "timeline.json"]
            if mode != "silent":
                names.append("narration.wav")
            for name in names:
                src = previous / name
                if src.is_symlink() or not src.is_file() or not src.stat().st_size:
                    raise ValueError(f"Missing or invalid master: {name}")
                shutil.copyfile(src, folder / name)
            t = read(folder / "timeline.json")
            if t["fps"] != fps or t["total_frames"] != old["total_frames"]:
                raise ValueError("Source timeline does not match manifest")
        else:
            spoken = mode == models.ENGINE
            opts = dict(cfg["voice"])
            if spoken:
                opts["speaker"] = speaker or opts["speaker"]
                opts["tone"] = tone or (None if speaker else opts.get("tone"))
            state["cue_count"] = len(plan)
            if mode != "silent":
                progress.report(folder, "voicing", 0, len(plan))
            stage("reading" if mode == "silent" else "voicing")
            if spoken:
                models.select(opts["speaker"], opts["tone"])
                write(folder / "voice_request.json", dict(plan=plan, options=opts))
                run(gsv.command(folder), gsv.environment())
                response = read(folder / "voice_response.json")
                plan, hits = response["plan"], response["hits"]
                state.update(speaker=opts["speaker"], tone=response["tone"],
                             model_version=response["version"])
                if any(c["anchors"] for c in plan.values()):
                    state["warnings"].append("GPT-SoVITS 使用实测音频时长，句内书签和字幕切换时间为估算值。")
            else:
                audio.unvoiced(plan, mode, folder)
                hits = []
            state.update(
                voice_used=spoken,
                cache_hits=hits,
                sync_level="pcm"
                if spoken and not any(c["anchors"] for c in plan.values())
                else "estimated",
            )
            if mode == "mock":
                state["warnings"].append("No spoken audio. Markers estimated.")
            write(folder / "plan.json", dict(plan=plan, fps=fps))
            seconds = sum(timing.duration_frames(c, fps, 0) + ceil(c["pause_after"] * fps)
                          for c in plan.values()) / fps
            progress.report(folder, "rendering", 0, len(plan))
            stage("rendering")
            env = os.environ.copy()
            env.update(
                PYTHONPATH=os.pathsep.join([str(ROOT), str(source)]),
                MT_PLAN=str(folder / "plan.json"),
                PYTHONUTF8="1",
                PYTHONIOENCODING="utf8",
            )
            if render["tex_bin"]:
                env["PATH"] = render["tex_bin"] + os.pathsep + env["PATH"]
            run(
                [
                    py,
                    "-m",
                    "manim",
                    "-ql" if quality == "preview" else "-qh",
                    "--fps",
                    str(fps),
                    "--renderer",
                    "cairo",
                    "--disable_caching",
                    "--progress_bar",
                    "none",
                    "--media_dir",
                    "media",
                    "-o",
                    "silent",
                    source / "scene.py",
                    data["scene"],
                ],
                env,
            )
            stage("timing")
            t = read(folder / "timeline.json")
            movies = list((folder / "media").rglob("silent.mp4"))
            if len(movies) != 1 or t["fps"] != fps or t["total_frames"] <= 0:
                raise RuntimeError("Invalid render outputs")
            shutil.move(movies[0], folder / "silent.mp4")
            state.setdefault("speaker", None)
            state["warnings"].extend(t.get("layout_warnings", []))
            for row in t["cues"]:
                extra = row.get("overrun_frames", 0)
                if extra >= fps * 0.5:
                    state["warnings"].append(
                        f"ACTION_EXTENDED {row['id']} +{extra} frames ({extra / fps:.2f}s)"
                    )
        seconds = t["total_frames"] / fps
        files = dict(
            silent="silent.mp4",
            timeline="timeline.json",
            srt="compatibility/final.srt",
            ass="final.ass" if not burn else "subtitles.ass",
            final="final.mp4",
            manifest="manifest.json",
        )
        stage("subtitling")
        subtitles.write_subtitles(t, folder, cfg["subtitle"]["font"])
        cmd = [
            ff, "-hide_banner", "-nostdin", "-stats_period", "0.2",
            "-progress", "composing.progress", "-i", "silent.mp4",
        ]
        if mode != "silent":
            if not reuse_job:
                stage("mixing")
                audio.mix(t, folder)
                for c in t["cues"]:
                    c["audio"] = str(folder / c["audio"])
                write(folder / "timeline.json", t)
            files["audio"] = "narration.wav"
            cmd += ["-i", "narration.wav", "-c:a", "aac", "-b:a", "128k"]
        state["total_frames"] = t["total_frames"]
        stage("composing")
        if burn:
            cmd += [
                "-vf",
                "ass=subtitles.ass",
                "-c:v",
                "libx264",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
            ]
        else:
            cmd += ["-c:v", "copy"]
        run(cmd + ["-movflags", "+faststart", "final.mp4"])
        (folder / "compatibility").mkdir()
        (folder / "subtitles.srt").replace(folder / files["srt"])
        if not burn:
            (folder / "subtitles.ass").replace(folder / files["ass"])
        stage("publishing")
        out = destination / job
        out.mkdir()
        (out / "compatibility").mkdir()
        for key, name in files.items():
            if key == "manifest":
                continue
            if not (folder / name).stat().st_size:
                raise RuntimeError("Empty output: " + name)
            (folder / name).replace(out / name)
        finish_stage()
        result = dict(
            state,
            state="succeeded",
            duration_seconds=seconds,
            artifacts={k: str(out / v) for k, v in files.items()},
        )
        write(out / "manifest.json", result)
        write(destination / "latest.json", result)
        write(status, result)
        return result
    except Exception as e:
        reason = str(e)
        if isinstance(e, subprocess.TimeoutExpired):
            state["timeout_seconds"] = e.timeout
            info = progress.details(folder, state).get("progress", {})
            state["last_progress"] = info
            reason = (f"{state['state']} timed out after {e.timeout}s "
                      f"({info.get('done')}/{info.get('total')}). Check build.log or increase timeouts.")
        if isinstance(e, subprocess.CalledProcessError):
            reason += "\n" + log.read_text(encoding="utf8", errors="replace")[-1000:]
        state.update(stage=state["state"], error=reason, error_code=type(e).__name__)
        stage("failed")
        return state
    finally:
        locks.close()
