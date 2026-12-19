"""Manim-only adapter. Count actual Cairo write requests, including held frames."""

import json
import os
from contextlib import contextmanager
from math import ceil
from pathlib import Path

from manim import Scene, config

from manim_teacher.progress import report
from manim_teacher.timing import RATE, duration_frames, frame_for


class Cue:
    def __init__(self, scene, row):
        self.scene, self.row = scene, row

    def wait_until(self, name):
        s = self.scene
        target = self.row["marker_frames"][name]
        if target < s.frames:
            raise ValueError(
                f"ACTION_OVERRUN {self.row['id']}.{name}: {s.frames} > {target}"
            )
        s.hold(target - s.frames)
        self.row["actions"].append(dict(marker=name, target=target, actual=s.frames))


class TeachingScene(Scene):
    def setup(self):
        super().setup()
        spec = json.loads(Path(os.environ["MT_PLAN"]).read_text(encoding="utf8"))
        self.plan, self.fps = spec["plan"], spec["fps"]
        if config.frame_rate != self.fps or not config.disable_caching:
            raise ValueError("Unexpected renderer settings")
        self.frames = 0
        self.rows = []
        self.seen = set()
        self.active = False
        writer = self.renderer.file_writer
        write = writer.write_frame

        def counted(frame, repeat=1, **kwargs):
            write(frame, repeat=repeat, **kwargs)
            self.frames += repeat

        writer.write_frame = counted

    def hold(self, frames):
        if frames > 0:
            before = self.frames
            # Cairo truncates duration / dt. Stay inside the requested frame bucket.
            self.wait((frames + 0.001) / self.fps, frozen_frame=True)
            if self.frames - before != frames:
                raise RuntimeError("Cairo hold mismatch")

    @contextmanager
    def narrate(self, key):
        if self.active or key in self.seen or key not in self.plan:
            raise ValueError(f"Nested, duplicate or missing cue: {key}")
        self.seen.add(key)
        self.active = True
        start = self.frames
        c = self.plan[key]
        row = dict(
            c,
            start_frame=start,
            actions=[],
            marker_frames={
                k: start + frame_for(n, self.fps) for k, n in c["anchors"].items()
            },
        )
        yield Cue(self, row)
        actual = self.frames - start
        needed = duration_frames(c, self.fps, actual)
        if needed == 0:
            raise ValueError(f"{key}: zero length")
        self.hold(needed - actual)
        pause = ceil(c["pause_after"] * self.fps)
        row.update(
            end_frame_exclusive=self.frames, action_frames=actual, pause_frames=pause
        )
        self.hold(pause)
        self.rows.append(row)
        report(Path.cwd(), "rendering", len(self.rows), len(self.plan))
        self.active = False

    def tear_down(self):
        missing = self.plan.keys() - self.seen
        if missing:
            raise ValueError(f"Unused cues: {sorted(missing)}")
        super().tear_down()
        timeline = dict(
            scene=type(self).__name__,
            fps=self.fps,
            total_frames=self.frames,
            sample_rate=RATE,
            cues=self.rows,
        )
        Path("timeline.json").write_text(
            json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf8"
        )
