from __future__ import annotations

import csv
import json
import re
import shutil
import tempfile
import unicodedata
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import fitz
import numpy as np
from bs4 import BeautifulSoup
from langchain_text_splitters import RecursiveCharacterTextSplitter

try:
    from .config import ROOT, Settings, get_settings
    from .embeddings import get_embeddings
    from .lang import bangla_ratio, looks_garbled_bangla
except ImportError:
    from config import ROOT, Settings, get_settings
    from embeddings import get_embeddings
    from lang import bangla_ratio, looks_garbled_bangla

PAGE_CAP = 60
RELEVANT_PAGE_RANGES = {
    # The report is broad; this chapter contains the crop/salinity suitability
    # guidance relevant to the assistant and avoids swamping the small corpus.
    "fao_soil_crop_suitability_en": (32, 44),
}

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text.replace("\u00ad", ""))
    text = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", text)
    text = re.sub(r"(?m)^\s*(?:page|পৃষ্ঠা)?\s*\d+\s*$", "", text, flags=re.I)
    text = re.sub(r"[\t\r ]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _remove_repeated_margins(pages: list[str]) -> list[str]:
    candidates: Counter[str] = Counter()
    for page in pages:
        lines = [x.strip() for x in page.splitlines() if x.strip()]
        candidates.update(lines[:2] + lines[-2:])
    repeated = {line for line, count in candidates.items() if count >= max(3, len(pages) // 2)}
    return ["\n".join(line for line in page.splitlines() if line.strip() not in repeated) for page in pages]


def _ocr_page(page: fitz.Page) -> str:
    if not shutil.which("tesseract"):
        return ""
    import pytesseract

    with tempfile.TemporaryDirectory() as temp:
        image = Path(temp) / "page.png"
        page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False).save(image)
        try:
            return pytesseract.image_to_string(str(image), lang="ben+eng", config="--psm 6")
        except pytesseract.TesseractError:
            return ""


def parse_pdf(path: Path, language: str) -> list[tuple[int, str]]:
    document = fitz.open(path)
    pages = [page.get_text("text") for page in list(document)[:PAGE_CAP]]
    if language == "bn":
        combined = "\n".join(pages)
        poor_unicode = len(combined) > 300 and bangla_ratio(combined) < 0.04
        if poor_unicode or looks_garbled_bangla(combined):
            ocr_pages = [_ocr_page(page) for page in list(document)[:PAGE_CAP]]
            if sum(map(len, ocr_pages)) > sum(map(len, pages)) * 0.25:
                pages = ocr_pages
    pages = _remove_repeated_margins(pages)
    parsed = [(number, clean_text(text)) for number, text in enumerate(pages, 1) if clean_text(text)]
    if not parsed:
        fallback = ROOT / "data" / "accessible_text" / f"{path.stem}.json"
        if fallback.exists():
            records = json.loads(fallback.read_text(encoding="utf-8"))
            parsed = [(int(item["page"]), clean_text(item["text"])) for item in records]
            print(f"Used verified accessible-text fallback for {path.name}")
    return parsed


def parse_html(path: Path) -> list[tuple[int, str]]:
    soup = BeautifulSoup(path.read_bytes(), "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "form", "svg", "noscript"]):
        tag.decompose()
    root = soup.find("main") or soup.find("article") or soup.body or soup
    return [(1, clean_text(root.get_text("\n", strip=True)))]


def make_chunks(settings: Settings) -> list[dict[str, Any]]:
    sources_file = ROOT / "data" / "sources.csv"
    if not sources_file.exists():
        raise FileNotFoundError("data/sources.csv is missing; run python -m src.fetch_docs first")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", "।", ". ", "? ", "! ", "; ", ", ", " ", ""],
    )
    chunks: list[dict[str, Any]] = []
    with sources_file.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    processed_dir = ROOT / "data" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    for row in rows:
        path = ROOT / "data" / "raw" / row["filename"]
        pages = parse_pdf(path, row["language"]) if path.suffix == ".pdf" else parse_html(path)
        if path.stem in RELEVANT_PAGE_RANGES:
            first, last = RELEVANT_PAGE_RANGES[path.stem]
            pages = [(page, text) for page, text in pages if first <= page <= last]
        if not pages:
            print(f"Dropped {row['title']}: no usable text")
            continue
        all_text = "\n\n".join(text for _, text in pages)
        (processed_dir / f"{path.stem}.txt").write_text(all_text, encoding="utf-8")
        document_id = path.stem
        count = 0
        for page, text in pages:
            for piece in splitter.split_text(text):
                if len(piece.strip()) < 80:
                    continue
                chunks.append({
                    "text": piece.strip(),
                    "source_title": row["title"],
                    "source_url": row["url"],
                    "page": page,
                    "language": row["language"],
                    "crop": row["crop"],
                    "document_id": document_id,
                    "chunk_id": f"{document_id}:{page}:{count}",
                })
                count += 1
        print(f"{row['title']}: {count} chunks")
    return chunks


def build_index(settings: Settings | None = None) -> dict[str, Any]:
    import faiss

    settings = settings or get_settings()
    chunks = make_chunks(settings)
    if not chunks:
        raise RuntimeError("No chunks were produced")
    vectors = get_embeddings(settings.embedding_model).embed_documents(x["text"] for x in chunks)
    faiss.normalize_L2(vectors)
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(np.ascontiguousarray(vectors, dtype="float32"))
    output = settings.index_dir
    output.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(output / "index.faiss"))
    (output / "chunks.json").write_text(
        json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    crop_counts = Counter(x["crop"] for x in chunks)
    language_counts = Counter(x["language"] for x in chunks)
    manifest = {
        "embedding_model": settings.embedding_model,
        "dimension": int(vectors.shape[1]),
        "documents": len({x["document_id"] for x in chunks}),
        "chunks": len(chunks),
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
        "crops": dict(crop_counts),
        "languages": dict(language_counts),
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return manifest


if __name__ == "__main__":
    build_index()

