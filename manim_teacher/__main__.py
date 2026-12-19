import argparse
import json
import sys

from . import preferences
from .pipeline import build_video

parser = argparse.ArgumentParser(description="Build one local teaching project")
parser.add_argument("command", choices=["build", "manage"])
parser.add_argument("project", nargs="?")
parser.add_argument("--progress", action=argparse.BooleanOptionalAction, default=False)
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
    parser.error("Project required")
opts = preferences.resolve(
    preferences.load(), None, args.burn, args.progress, args.speaker
)
if not args.mode:
    voice = opts["voice"]
    if voice is None:
        voice = sys.stdin.isatty() and input(
            "需要中文配音吗？[y/N] "
        ).lower().strip() in ("y", "yes", "是")
    args.mode = "kokoro" if voice else "silent"
result = build_video(
    args.project,
    args.quality,
    None if not args.mode else args.mode in ("kokoro", "windows"),
    opts["burn"],
    args.mode == "mock",
    args.mode,
    opts["speaker"] if args.mode == "kokoro" else None,
    show_progress=args.progress,
)
print(json.dumps(result, ensure_ascii=False, indent=2))
raise SystemExit(result["state"] != "succeeded")
