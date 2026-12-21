"""One process per asynchronous request. Status survives a stdio client reconnect."""

import json
import subprocess
import sys
import time
import uuid

from . import pipeline


def submit(project, quality, voice, burn, **options):
    job = uuid.uuid4().hex
    folder = pipeline.JOBS / job
    folder.mkdir(parents=True)
    log = folder / "build.log"
    queued = dict(job_id=job, project=project, quality=quality, state="queued",
                  stages=[], warnings=[], log=str(log), started_at=time.time())
    pipeline.write(folder / "status.json", queued)
    args = dict(project=project, quality=quality, voice=voice, burn=burn, **options)
    try:
        with log.open("ab") as stream:
            child = subprocess.Popen(
                [sys.executable, "-m", "manim_teacher.worker", job, json.dumps(args)],
                stdin=subprocess.DEVNULL, stdout=stream, stderr=stream, close_fds=True,
                cwd=pipeline.ROOT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                start_new_session=sys.platform != "win32",
            )
    except OSError as exc:
        queued.update(state="failed", stage="queued", error_code=type(exc).__name__, error=str(exc))
        pipeline.write(folder / "status.json", queued)
        return queued
    pipeline.write(folder / "worker.json", dict(pid=child.pid))
    return queued


if __name__ == "__main__":
    job, request = sys.argv[1:]
    if pipeline.get_status(job)["state"] != "queued":
        raise SystemExit("Expected queued job")
    pipeline.build_video(**json.loads(request), _job=job)
