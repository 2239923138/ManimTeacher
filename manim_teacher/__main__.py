import argparse
import json

from .pipeline import build_video

parser = argparse.ArgumentParser(description="Build one local teaching project")
parser.add_argument("command", choices=["build"])
parser.add_argument("project")
parser.add_argument("--quality", choices=["preview", "final"], default="preview")
parser.add_argument("--mode", choices=["silent", "mock", "windows", "kokoro"])
parser.add_argument("--speaker", choices=["zf_001", "zm_010"])
parser.add_argument("--burn", action=argparse.BooleanOptionalAction, default=None)
args = parser.parse_args()
result = build_video(
    args.project,
    args.quality,
    None if not args.mode else args.mode in ("kokoro", "windows"),
    args.burn,
    args.mode == "mock",
    args.mode,
    args.speaker,
)
print(json.dumps(result, ensure_ascii=False, indent=2))
raise SystemExit(result["state"] != "succeeded")
