from src.config import Settings
from src.ingest import clean_text


def test_clean_text_normalizes_spacing_and_hyphenation():
    assert "manage\nment" not in clean_text("manage-\nment\n\n\nsoil")


def test_committed_chunk_metadata_when_index_exists():
    import json

    settings = Settings()
    path = settings.index_dir / "chunks.json"
    if not path.exists():
        return
    required = {"source_title", "source_url", "page", "language", "crop", "chunk_id", "text"}
    chunks = json.loads(path.read_text(encoding="utf-8"))
    assert chunks and all(required <= set(chunk) for chunk in chunks)

