"""Manim-only adapter. Count actual Cairo write requests, including held frames."""

import json
import os
from contextlib import contextmanager
from math import ceil, isfinite
from pathlib import Path

from manim import Scene, Text, config

from manim_teacher.typography import text_options

from manim_teacher.progress import report
from manim_teacher.timing import RATE, duration_frames, frame_for


def lesson_text(text, **kwargs):
    """Create a Manim Text label using the lesson's Chinese and English fonts."""
    return Text(text, **{**text_options(text), **kwargs})


class Cue:
    def __init__(self, scene, row):
        self.scene, self.row = scene, row

    def target_frame(self, name=None):
        """Absolute frame. With no marker, return the planned end before the pause."""
        if name is None:
            return self.row["start_frame"] + duration_frames(self.row, self.scene.fps, 0)
        try:
            return self.row["marker_frames"][name]
        except KeyError:
            raise ValueError(f"Unknown marker {self.row['id']}.{name}") from None

    def remaining_frames(self, name=None, *, pad=0):
        if not isfinite(pad) or pad < 0:
            raise ValueError("pad must be finite and nonnegative")
        return max(0, self.target_frame(name) - self.scene.frames - ceil(pad * self.scene.fps))

    def remaining(self, name=None, *, pad=0):
        """Available seconds, reserving at least pad seconds. Zero means skip or replan."""
        return self.remaining_frames(name, pad=pad) / self.scene.fps

    def wait_until(self, name):
        s = self.scene
        target = self.target_frame(name)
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
        self.layout_warnings = []
        self.seen = set()
        self.active = False
        writer = self.renderer.file_writer
        write = writer.write_frame

        def counted(frame, repeat=1, **kwargs):
            write(frame, repeat=repeat, **kwargs)
            self.frames += repeat

        writer.write_frame = counted

    def check_layout(self, *, bottom=-2.4, check_overlap=True, **objects):
        """Check selected independent labels at this instant, without reading any frames."""
        bounds = {}
        for name, obj in objects.items():
            left, right = obj.get_left()[0], obj.get_right()[0]
            low, high = obj.get_bottom()[1], obj.get_top()[1]
            if (left < -config.frame_width / 2 or right > config.frame_width / 2
                    or high > config.frame_height / 2 or low < bottom):
                self.layout_warnings.append(f"LAYOUT_BOUNDS frame={self.frames} {name}")
            if check_overlap:
                for other, (x0, x1, y0, y1) in bounds.items():
                    if max(left, x0) < min(right, x1) and max(low, y0) < min(high, y1):
                        self.layout_warnings.append(
                            f"LAYOUT_OVERLAP frame={self.frames} {other} / {name}"
                        )
            bounds[name] = left, right, low, high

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
        cue = Cue(self, row)
        row["planned_frames"] = cue.target_frame() - start
        yield cue
        actual = self.frames - start
        needed = duration_frames(c, self.fps, actual)
        if needed == 0:
            raise ValueError(f"{key}: zero length")
        self.hold(needed - actual)
        pause = ceil(c["pause_after"] * self.fps)
        row.update(
            end_frame_exclusive=self.frames, action_frames=actual, pause_frames=pause,
            overrun_frames=max(0, actual - row["planned_frames"]),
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
            layout_warnings=self.layout_warnings,
        )
        Path("timeline.json").write_text(
            json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf8"
        )
