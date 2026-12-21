"""stdio entry point. Use only with trusted local lesson sources."""

import asyncio

from mcp.server.fastmcp import FastMCP

from . import delivery, models, pipeline, preferences, worker

app = FastMCP("ManimTeacher")


@app.tool()
def list_resources() -> dict:
    """List local teaching SVGs available for a trusted project."""
    from .assets import packages

    return {"assets": packages()}


@app.tool()
def get_preferences() -> dict:
    """Read before authoring. Explicit conversation choices override these defaults. Ask about voice when set to ask."""
    return dict(preferences.load(), engine=models.ENGINE, voice_packs=models.catalog(),
                voice_runtime=models.installed())


@app.tool()
def open_settings() -> dict:
    """Open the local settings window only when requested. Re-read preferences after saving."""
    return {"pid": preferences.launch().pid}


@app.tool()
async def validate_project(project: str, quality: str = "preview") -> dict:
    """Check syntax, narration, static cue references and caption lengths without executing a lesson.
    Returns silent reading estimates in frames relative to each cue. Review warnings before building.
    """
    return await asyncio.to_thread(pipeline.validate_project, project, quality)


@app.tool()
async def build_video(
    project: str,
    quality: str = "preview",
    voice: bool | None = None,
    subtitles: bool | None = None,
    speaker: str | None = None,
    show_progress: bool | None = None,
    wait: bool = True,
    preview_job: str | None = None,
    timeouts: dict[str, int] | None = None,
    tone: str | None = None,
) -> dict:
    """Build trusted source after get_preferences. Pass voice explicitly when ask.
    speaker and tone select a local GPT-SoVITS pack and reference from get_preferences.
    Intra-cue timing is estimated, not word-aligned.
    subtitles=true burns into MP4, false exports ASS, omitted inherits preferences.
    For long jobs set wait=false and poll get_status(job_id). Only explicit HD uses final.
    preview_job links a final to a preview of this project without deleting it.
    timeouts optionally overrides voicing/rendering/composing in positive seconds.
    """
    opts = preferences.resolve(
        preferences.load(), voice, subtitles, show_progress, speaker, tone
    )
    if opts["voice"] is None:
        return {
            "state": "needs_input",
            "field": "voice",
            "question": "这次需要语音讲解吗？",
        }
    return await asyncio.to_thread(
        pipeline.build_video if wait else worker.submit,
        project,
        quality,
        opts["voice"],
        opts["burn"],
        speaker=opts["speaker"], tone=opts["tone"],
        show_progress=opts["progress"],
        preview_job=preview_job,
        timeouts=timeouts,
    )


@app.tool()
async def recompose_video(job_id: str, burn_subtitles: bool, wait: bool = True,
                          show_progress: bool | None = None,
                          timeouts: dict[str, int] | None = None) -> dict:
    """Publish a new version from an existing master, timing and audio. Ignores source edits.
    True burns subtitles, false exports ASS. With wait=false poll the NEW job_id.
    """
    if show_progress is None:
        show_progress = preferences.load()["progress"]
    return await asyncio.to_thread(delivery.recompose, job_id, burn_subtitles, show_progress,
                                   wait=wait, timeouts=timeouts)


@app.tool()
async def export_video(job_id: str, destination: str, include_source: bool = False) -> dict:
    """Copy MP4, ASS and SRT into a new folder under the requested absolute local directory.
    Opt in to current project source and common assets only when requested. No historical snapshot.
    """
    return await asyncio.to_thread(delivery.export, job_id, destination, include_source)


@app.tool()
def get_status(job_id: str) -> dict:
    """Read an existing job without building it again."""
    return pipeline.get_status(job_id)


if __name__ == "__main__":
    app.run(transport="stdio")
