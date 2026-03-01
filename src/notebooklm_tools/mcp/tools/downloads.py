"""Download tools - Consolidated download_artifact for all artifact types."""

from pathlib import Path
from typing import Any

from ._utils import get_client, logged_tool
from ...services import downloads as downloads_service, ServiceError


def _validate_output_path(output_path: str) -> str:
    """Validate output_path is safe (no traversal to sensitive locations)."""
    resolved = Path(output_path).resolve()
    # Block absolute paths outside cwd unless they're under a safe home subdir
    cwd = Path.cwd().resolve()
    home = Path.home().resolve()
    # Reject writes to sensitive dotfile dirs
    _sensitive = {".ssh", ".gnupg", ".aws", ".config", ".bashrc", ".zshrc", ".profile"}
    for part in resolved.parts:
        if part in _sensitive:
            raise ValueError(
                f"Refusing to write to sensitive path: {resolved}. "
                f"Use a path within your working directory."
            )
    # Reject if resolved path is outside cwd AND outside home
    if not (str(resolved).startswith(str(cwd)) or str(resolved).startswith(str(home))):
        raise ValueError(
            f"Refusing to write to path outside home/cwd: {resolved}. "
            f"Use a relative path or a path within your home directory."
        )
    return str(resolved)


@logged_tool()
async def download_artifact(
    notebook_id: str,
    artifact_type: str,
    output_path: str,
    artifact_id: str | None = None,
    output_format: str = "json",
    slide_deck_format: str = "pdf",
) -> dict[str, Any]:
    """Download any NotebookLM artifact to a file.

    Unified download tool replacing 9 separate download tools.
    Supports all artifact types: audio, video, report, mind_map, slide_deck,
    infographic, data_table, quiz, flashcards.

    Args:
        notebook_id: Notebook UUID
        artifact_type: Type of artifact to download:
            - audio: Audio Overview (MP4/MP3)
            - video: Video Overview (MP4)
            - report: Report (Markdown)
            - mind_map: Mind Map (JSON)
            - slide_deck: Slide Deck (PDF or PPTX)
            - infographic: Infographic (PNG)
            - data_table: Data Table (CSV)
            - quiz: Quiz (json|markdown|html)
            - flashcards: Flashcards (json|markdown|html)
        output_path: Path to save the file (must be within cwd or home directory)
        artifact_id: Optional specific artifact ID (uses latest if not provided)
        output_format: For quiz/flashcards only: json|markdown|html (default: json)
        slide_deck_format: For slide_deck only: pdf (default) or pptx

    Returns:
        dict with status and saved file path

    Example:
        download_artifact(notebook_id="abc123", artifact_type="audio", output_path="podcast.mp3")
        download_artifact(notebook_id="abc123", artifact_type="quiz", output_path="quiz.html", output_format="html")
        download_artifact(notebook_id="abc123", artifact_type="slide_deck", output_path="slides.pptx", slide_deck_format="pptx")
    """
    try:
        output_path = _validate_output_path(output_path)
        client = get_client()
        result = await downloads_service.download_async(
            client, notebook_id, artifact_type,
            output_path,
            artifact_id=artifact_id,
            output_format=output_format,
            slide_deck_format=slide_deck_format,
        )
        return {"status": "success", **result}
    except ServiceError as e:
        return {"status": "error", "error": e.user_message}
    except Exception as e:
        return {"status": "error", "error": str(e)}
