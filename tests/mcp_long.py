"""Isolated real 480p15 smoke test. Only inspect job records and text artifacts."""

import asyncio
import json
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path
from tempfile import TemporaryDirectory

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]

SCENE = """from manim import *
from manim_teacher.scene import TeachingScene

class Demo(TeachingScene):
    def construct(self):
        dot = Dot()
        self.add(dot)
        with self.narrate("a") as cue:
            self.play(dot.animate.shift(RIGHT), run_time=cue.remaining("m", pad=0.1))
            cue.wait_until("m")
            self.check_layout(dot=dot, other=dot.copy())
            self.play(dot.animate.shift(UP), run_time=cue.remaining())
        with self.narrate("b"):
            self.hold(15)
"""


def setup(root):
    shutil.copytree(ROOT / "manim_teacher", root / "manim_teacher",
                    ignore=shutil.ignore_patterns("__pycache__"))
    lesson = root / "examples/demo"
    lesson.mkdir(parents=True)
    shutil.copyfile(ROOT / "examples/config.json", root / "examples/config.json")
    (root / "preferences.local.json").write_text('{"progress":false}', encoding="utf8")
    (lesson / "scene.py").write_text(SCENE, encoding="utf8")
    data = dict(schema_version=2, scene="Demo", title="演示", cues=[
        dict(id="a", text="先向右。再向上。", markers=[dict(id="m", spoken="再")],
             captions=[{"from": "$start", "text": "先向右。"}, {"from": "m", "text": "再向上。"}]),
        dict(id="b", text="结束", duration=0.4)
    ])
    (lesson / "narration.json").write_text(json.dumps(data), encoding="utf8")


async def exercise(root):
    params = StdioServerParameters(command=sys.executable, args=["-m", "manim_teacher.server"],
                                   cwd=str(root))
    async with stdio_client(params) as (rx, tx), ClientSession(rx, tx) as submitter:
        await submitter.initialize()
        response = await submitter.call_tool("build_video", dict(
            project="demo", voice=False, wait=False, subtitles=False
        ))
        queued = json.loads(response.content[0].text)
        assert queued["state"] == "queued"
        async with asyncio.timeout(30):
            while True:
                response = await submitter.call_tool("get_status", {"job_id": queued["job_id"]})
                state = json.loads(response.content[0].text)
                assert state["state"] != "failed", state
                if "rendering" in state["stages"]:
                    break
                await asyncio.sleep(0.1)

    # Drop the original stdio server before the render finishes.
    async with stdio_client(params) as (rx, tx), ClientSession(rx, tx) as client:
        await client.initialize()
        print([s.name for s in (await client.list_tools()).tools])

        async def call(name, **args):
            async with asyncio.timeout(45):
                response = await client.call_tool(name, args)
            assert not response.isError, response.content
            return json.loads(response.content[0].text)

        async def poll(queued):
            assert queued["state"] == "queued", queued
            async with asyncio.timeout(120):
                while True:
                    data = await call("get_status", job_id=queued["job_id"])
                    assert data["state"] != "failed", data
                    if data["state"] == "succeeded":
                        print(data["job_id"], data["stages"], data["total_frames"], data["warnings"])
                        return data
                    await asyncio.sleep(0.25)

        plan = await call("validate_project", project="demo")
        assert plan["state"] == "validated" and not plan["warnings"], plan
        assert (await call("build_video", project="demo"))["state"] == "needs_input"
        # Some Windows clients terminate the whole process tree on disconnect.
        state = await call("get_status", job_id=queued["job_id"])
        if state["state"] == "failed":
            assert state["error_code"] == "WORKER_EXIT", state
            assert not (root / "output/demo/preview/.busy").exists()
            print("Detected interrupted worker, released lock, retrying")
            queued = await call("build_video", project="demo", voice=False,
                                wait=False, subtitles=False)
        first = await poll(queued)
        assert not first["burn_in"] and not first["voice_used"]
        assert any("ACTION_EXTENDED b" in s for s in first["warnings"])
        assert any("LAYOUT_OVERLAP" in s for s in first["warnings"])
        timeline = json.loads(Path(first["artifacts"]["timeline"]).read_text(encoding="utf8"))
        action, = timeline["cues"][0]["actions"]
        assert action["target"] == action["actual"] == plan["cues"][0]["marker_frames"]["m"]
        assert timeline["cues"][0]["overrun_frames"] == 0
        result = await call("export_video", job_id=first["job_id"],
                            destination=str(root / "交付"), include_source=True)
        assert (Path(result["directory"]) / "current-source/scene.py").exists()
        (root / "examples/demo/scene.py").write_text("invalid syntax!", encoding="utf8")
        assert (await call("validate_project", project="demo"))["state"] == "failed"
        second = await poll(await call("recompose_video", job_id=first["job_id"],
                                       burn_subtitles=True, wait=False))
        assert second["stages"] == ["validating", "reusing", "subtitling", "composing", "publishing"]
        assert second["burn_in"] and second["total_frames"] == first["total_frames"]
        assert all(Path(f).is_file() for f in second["artifacts"].values())
        assert (await call("get_status", job_id=first["job_id"])) == first

    def cli(*args):
        result = subprocess.run([sys.executable, "-X", "utf8", "-m", "manim_teacher", *args],
                                cwd=root, timeout=120, stdout=subprocess.PIPE)
        assert result.returncode == 0, result.stdout.decode("utf8")
        return json.loads(result.stdout)

    (root / "examples/demo/scene.py").write_text(SCENE, encoding="utf8")
    mock = cli("build", "demo", "--mode", "mock", "--burn")
    external = cli("recompose", mock["job_id"], "--no-burn")
    assert "audio" in external["artifacts"] and external["mode"] == "mock"
    assert "mixing" not in external["stages"] and external["total_frames"] == mock["total_frames"]
    assert cli("status", external["job_id"]) == external
    print("CLI mock audio reuse:", external["total_frames"], "frames")

    # Run the exact scene fragment taught by the Skill.
    guide = ROOT / "skills/manim-teacher/references/continuous-animation.md"
    fragment = guide.read_text(encoding="utf8").split("```python\n")[1].split("```")[0]
    source = SCENE.split("        dot =")[0] + textwrap.indent(fragment, "        ")
    lesson = root / "examples/demo"
    (lesson / "scene.py").write_text(source, encoding="utf8")
    data = dict(schema_version=2, scene="Demo", cues=[
        dict(id="sweep", text="看点的位置变化，函数值先变小，再变大。")
    ])
    (lesson / "narration.json").write_text(json.dumps(data), encoding="utf8")
    if (ROOT / "examples/config.local.json").exists():
        local = json.loads((ROOT / "examples/config.local.json").read_text(encoding="utf-8-sig"))
        (root / "examples/config.local.json").write_text(
            json.dumps({"tex_bin": local.get("tex_bin")}), encoding="utf8")
    demo = cli("build", "demo", "--mode", "silent")
    assert not demo["warnings"]
    print("Continuous animation guide:", demo["total_frames"], "frames")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        setup(directory)
        asyncio.run(exercise(directory))
