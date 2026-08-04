from pathlib import Path

from pypdf import PdfReader

from . import Tool, register

SUPPORTED_EXTENSIONS = {".txt", ".pdf"}


def read_file(path: str) -> str:
    """Read a local .txt or .pdf file and return its text content."""
    file_path = Path(path)

    if not file_path.exists():
        return f"Error: file not found: {path}"

    suffix = file_path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        return (
            f"Error: unsupported file type '{suffix}'. "
            "Only .txt and .pdf are supported."
        )

    if suffix == ".pdf":
        reader = PdfReader(str(file_path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    return file_path.read_text(encoding="utf-8", errors="replace")


register(
    Tool(
        name="read_file",
        description="Read the text content of a local .txt or .pdf file by path.",
        input_schema={
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the .txt or .pdf file",
                },
            },
            "required": ["path"],
        },
        run=read_file,
    )
)
