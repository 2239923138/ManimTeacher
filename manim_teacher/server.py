"""stdio entry point. Use only with trusted local lesson sources."""

import asyncio

from mcp.server.fastmcp import FastMCP

from . import pipeline, preferences

app = FastMCP("ManimTeacher")


@app.tool()
def list_resources() -> dict:
    """List local teaching SVGs available for a trusted project."""
    from .assets import packages

    return {"assets": packages()}


@app.tool()
def get_preferences() -> dict:
    """Read before authoring. Explicit conversation choices override these defaults. Ask about voice when set to ask."""
    return preferences.load()


@app.tool()
def open_settings() -> dict:
    """Open the local settings window only when requested. Re-read preferences after saving."""
    return {"pid": preferences.launch().pid}


@app.tool()
async def build_video(
    project: str,
    quality: str = "preview",
    voice: bool | None = None,
    subtitles: bool | None = None,
    speaker: str | None = None,
    show_progress: bool | None = None,
) -> dict:
    """Build after reading get_preferences. True burns subtitles. Pass voice explicitly when ask. Overrides are per task."""
    opts = preferences.resolve(
        preferences.load(), voice, subtitles, show_progress, speaker
    )
    if opts["voice"] is None:
        return {
            "state": "needs_input",
            "field": "voice",
            "question": "这次需要语音讲解吗？",
        }
    return await asyncio.to_thread(
        pipeline.build_video,
        project,
        quality,
        opts["voice"],
        opts["burn"],
        speaker=opts["speaker"],
        show_progress=opts["progress"],
    )


@app.tool()
def get_status(job_id: str) -> dict:
    """Read an existing job without building it again."""
    return pipeline.get_status(job_id)


if __name__ == "__main__":
    app.run(transport="stdio")
