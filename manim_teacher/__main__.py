import argparse
import json
import sys

from . import delivery, pipeline, preferences, worker

parser = argparse.ArgumentParser(description="Build one local teaching project")
parser.add_argument("command", choices=["build", "manage", "validate", "recompose", "status", "export"])
parser.add_argument("project", nargs="?")
parser.add_argument("--progress", action=argparse.BooleanOptionalAction)
parser.add_argument("--wait", action=argparse.BooleanOptionalAction, default=True)
parser.add_argument("--preview-job")
parser.add_argument("--destination")
parser.add_argument("--include-source", action="store_true")
for stage in ("rendering", "voicing", "composing"):
    parser.add_argument(f"--{stage}-timeout", type=int)
parser.add_argument("--quality", choices=["preview", "final"], default="preview")
parser.add_argument("--mode", choices=["silent", "mock", "windows", "kokoro"])
parser.add_argument("--speaker", choices=["zf_001", "zm_010"])
parser.add_argument("--burn", action=argparse.BooleanOptionalAction, default=None)
args = parser.parse_args()
if args.command == "manage":
    from .ui import main

    main()
    raise SystemExit()
if not args.project:
    parser.error("Project or job ID required")


def finish(result):
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(result["state"] == "failed")


if args.command == "validate":
    finish(pipeline.validate_project(args.project, args.quality))
if args.command == "status":
    finish(pipeline.get_status(args.project))
if args.command == "export":
    if not args.destination:
        parser.error("export requires --destination")
    finish(delivery.export(args.project, args.destination, args.include_source))

timeouts = {s: v for s in ("rendering", "voicing", "composing")
            if (v := getattr(args, s + "_timeout")) is not None}
opts = preferences.resolve(
    preferences.load(), None, args.burn, args.progress, args.speaker
)
if args.command == "recompose":
    if args.burn is None:
        parser.error("recompose requires --burn or --no-burn")
    finish(delivery.recompose(args.project, args.burn, opts["progress"],
                              wait=args.wait, timeouts=timeouts))
if not args.mode:
    voice = opts["voice"]
    if voice is None:
        voice = sys.stdin.isatty() and input(
            "需要中文配音吗？[y/N] "
        ).lower().strip() in ("y", "yes", "是")
    args.mode = "kokoro" if voice else "silent"
build = pipeline.build_video if args.wait else worker.submit
finish(build(
    args.project,
    args.quality,
    args.mode in ("kokoro", "windows"),
    opts["burn"],
    mock=args.mode == "mock",
    engine=args.mode,
    speaker=opts["speaker"] if args.mode == "kokoro" else None,
    show_progress=opts["progress"],
    preview_job=args.preview_job,
    timeouts=timeouts,
))
