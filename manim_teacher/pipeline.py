import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

from . import audio, preferences, progress, subtitles, timing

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
    return progress.details(folder, read(folder / "status.json"))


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
):
    job = uuid.uuid4().hex
    folder = JOBS / job
    folder.mkdir(parents=True)
    log = folder / "build.log"
    log.touch()
    state = dict(
        job_id=job, project=project, quality=quality, log=str(log), warnings=[], stages=[]
    )
    status = folder / "status.json"

    def stage(name):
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
                timeout=900,
            )

    lock = None
    try:
        stage("validating")
        if show_progress:
            try:
                preferences.launch(job)
            except OSError as error:
                state["warnings"].append(f"Progress window unavailable: {error}")
        base = ROOT / "examples"
        cfg = read(base / "config.json")
        if (base / "config.local.json").exists():
            cfg["render"].update(read(base / "config.local.json"))
        if burn is None:
            burn = cfg["subtitle"]["burn_in"]
        enabled = cfg["voice"]["enabled"] if voice is None else voice
        mode = (
            "mock"
            if mock
            else ((engine or cfg["voice"]["engine"]) if enabled else "silent")
        )
        if mode not in ("windows", "kokoro", "mock", "silent"):
            raise ValueError("Voice engine unavailable")
        state.update(mode=mode, burn_in=burn)
        if not re.fullmatch(r"[\w][\w -]*", project) or quality not in (
            "preview",
            "final",
        ):
            raise ValueError("Invalid project or quality")
        projects = (base / cfg["projects_root"]).resolve()
        source = (projects / project).resolve()
        if source.parent != projects or any(
            (source / f).resolve().parent != source
            for f in ("scene.py", "narration.json")
        ):
            raise ValueError("Invalid project path")
        if not (source / "scene.py").is_file():
            raise FileNotFoundError(source / "scene.py")
        data = read(source / "narration.json")
        if title := lesson_title(data):
            state["title"] = title
        write(status, state)
        plan = timing.prepare(data, cfg["timeline"])
        render = cfg["render"]
        fps = render[quality]["fps"]
        if preview_job:
            if quality != "final" or fps != 60 or render[quality]["height"] != 1080:
                raise ValueError("Expected 1080p60 final preset")
            state["preview_job"] = preview_job
        if fps not in (15, 60):
            raise ValueError("Unsupported FPS")
        output_root = (base / cfg["output_root"]).resolve()
        destination = (output_root / project / quality).resolve()
        if not destination.is_relative_to(output_root):
            raise ValueError("Invalid output path")
        destination.mkdir(parents=True, exist_ok=True)
        guard = destination / ".busy"
        guard.mkdir()
        lock = guard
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
        spoken = mode in ("windows", "kokoro")
        opts = cfg["voice"]
        opts["speaker"] = speaker or (
            "Microsoft Huihui Desktop" if mode == "windows" else opts["speaker"]
        )
        state["cue_count"] = len(plan)
        if mode != "silent":
            progress.report(folder, "voicing", 0, len(plan))
        stage("reading" if mode == "silent" else "voicing")
        if mode == "kokoro":
            write(
                folder / "voice_request.json", dict(plan=plan, options=opts, ffmpeg=ff)
            )
            run(
                [sys.executable, "-m", "manim_teacher.kokoro", folder],
                dict(os.environ, PYTHONPATH=str(ROOT), PYTHONUTF8="1"),
            )
            response = read(folder / "voice_response.json")
            plan, hits = response["plan"], response["hits"]
        else:
            hits = audio.voices(plan, mode, opts, folder, ROOT / "cache/voice", ff, run)
        sync = {"windows": "native_bookmark", "kokoro": "model_duration"}.get(
            mode, "estimated"
        )
        state.update(
            voice_used=spoken,
            cache_hits=hits,
            sync_level="pcm"
            if spoken and not any(c["anchors"] for c in plan.values())
            else sync,
        )
        if mode == "mock":
            state["warnings"].append("No spoken audio. Markers estimated.")
        write(folder / "plan.json", dict(plan=plan, fps=fps))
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
        result = dict(
            state,
            state="succeeded",
            duration_seconds=t["total_frames"] / fps,
            artifacts={k: str(out / v) for k, v in files.items()},
            speaker=opts["speaker"] if spoken else None,
        )
        write(folder / "manifest.json", result)
        out.mkdir()
        (out / "compatibility").mkdir()
        for name in files.values():
            if not (folder / name).stat().st_size:
                raise RuntimeError("Empty output: " + name)
            (folder / name).replace(out / name)
        write(destination / "latest.json", result)
        write(status, result)
        return result
    except Exception as e:
        reason = str(e)
        if isinstance(e, subprocess.CalledProcessError):
            reason += "\n" + log.read_text(encoding="utf8", errors="replace")[-1000:]
        state.update(stage=state["state"], error=reason, error_code=type(e).__name__)
        stage("failed")
        return state
    finally:
        if lock:
            lock.rmdir()
