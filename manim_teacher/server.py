"""stdio entry point. Use only with trusted local lesson sources."""

import asyncio

from mcp.server.fastmcp import FastMCP

from . import pipeline

app = FastMCP("ManimTeacher")


@app.tool()
async def build_video(
    project: str,
    quality: str = "preview",
    voice: bool | None = None,
    subtitles: bool | None = None,
    speaker: str | None = None,
) -> dict:
    """Build a trusted project. Select zf_001 or zm_010. True burns subtitles, default uses external ASS."""
    return await asyncio.to_thread(
        pipeline.build_video, project, quality, voice, subtitles, speaker=speaker
    )


@app.tool()
def get_status(job_id: str) -> dict:
    """Read an existing job without building it again."""
    return pipeline.get_status(job_id)


if __name__ == "__main__":
    app.run(transport="stdio")
