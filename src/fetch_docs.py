from __future__ import annotations

import csv
import hashlib
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import requests

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

try:
    from .config import ROOT
except ImportError:  # allows `python src/fetch_docs.py`
    from config import ROOT


@dataclass(frozen=True)
class Source:
    url: str
    title: str
    publisher: str
    language: str
    crop: str
    license_note: str
    filename: str


SOURCES = [
    Source(
        "https://www.knowledgebank-brri.org/Rice_Production_Training_Manual/Day_3/Module_10/Factsheet4%20-%20Blast%20rog.pdf",
        "ব্লাস্ট রোগ দমন করুন, অধিক ফলন ঘরে তুলুন",
        "Bangladesh Rice Research Institute (BRRI)", "bn", "rice",
        "Public BRRI extension fact sheet; publisher copyright; attribution retained.",
        "brri_rice_blast_bn.pdf",
    ),
    Source(
        "https://knowledgebank-brri.org/Publications/Rice-Flip-Charts.pdf",
        "Rice production and pest management flip charts",
        "Bangladesh Rice Research Institute (BRRI)", "bn", "rice",
        "Public BRRI extension publication; publisher copyright; attribution retained.",
        "brri_rice_flip_charts_bn.pdf",
    ),
    Source(
        "https://www.bamis.gov.bd/en/diseases/1/all/52/",
        "Potato diseases information",
        "Bangladesh Agro-Meteorological Information Service, DAE", "en", "potato",
        "Public Bangladesh government advisory page; attribution retained.",
        "bamis_potato_diseases_en.html",
    ),
    Source(
        "https://www.bamis.gov.bd/en/bulletin/view/32788/",
        "Potato maturity, harvest and storage advisory",
        "Bangladesh Agro-Meteorological Information Service, DAE", "en", "potato",
        "Public Bangladesh government bulletin; attribution retained.",
        "bamis_potato_storage_en.html",
    ),
    Source(
        "https://factsheetadmin.plantwise.org/Uploads/PDFs/20157800231.pdf",
        "Potato late blight factsheet for Bangladesh",
        "Plantwise Knowledge Bank (CABI)", "en", "potato",
        "Publicly downloadable extension factsheet; CABI copyright; attribution retained.",
        "plantwise_potato_late_blight_en.pdf",
    ),
    Source(
        "https://www.fao.org/fileadmin/user_upload/GSP/GSAS21/day1/010_Akhi_Bangladesh.pdf",
        "Soil salinity status in Bangladesh",
        "Soil Resource Development Institute / FAO", "en", "soil",
        "Public FAO-hosted presentation; attribution retained.",
        "fao_srdi_soil_salinity_en.pdf",
    ),
    Source(
        "https://www.fao.org/4/ar834e/ar834e.pdf",
        "Soil-crop suitability classification for Bangladesh",
        "Food and Agriculture Organization of the United Nations", "en", "soil",
        "Public FAO technical report; attribution retained.",
        "fao_soil_crop_suitability_en.pdf",
    ),
    Source(
        "https://webapps.irri.org/bd/nmr/index.html",
        "Nutrient Manager for Rice in Bangladesh",
        "International Rice Research Institute (IRRI)", "en", "rice",
        "Public IRRI information page; attribution retained.",
        "irri_nutrient_manager_rice_en.html",
    ),
]


def download(source: Source, destination: Path) -> tuple[int, str]:
    headers = {"User-Agent": "AgriRAG-BD/1.0 (educational document indexer)"}
    with requests.get(source.url, headers=headers, timeout=60, stream=True) as response:
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        hasher = hashlib.sha256()
        size = 0
        with destination.open("wb") as handle:
            for block in response.iter_content(1024 * 128):
                if block:
                    handle.write(block)
                    hasher.update(block)
                    size += len(block)
    if size < 200:
        destination.unlink(missing_ok=True)
        raise ValueError("response was unexpectedly small")
    if destination.suffix == ".pdf" and b"pdf" not in content_type.lower().encode():
        signature = destination.read_bytes()[:5]
        if signature != b"%PDF-":
            destination.unlink(missing_ok=True)
            raise ValueError(f"expected PDF, received {content_type}")
    return size, hasher.hexdigest()


def fetch_all() -> int:
    raw_dir = ROOT / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, str]] = []
    failures: list[str] = []
    retrieved_at = datetime.now(timezone.utc).date().isoformat()

    for source in SOURCES:
        target = raw_dir / source.filename
        try:
            if target.exists() and target.stat().st_size >= 200:
                size = target.stat().st_size
                digest = hashlib.sha256(target.read_bytes()).hexdigest()
                status = "cached"
            else:
                size, digest = download(source, target)
                status = "downloaded"
            row = asdict(source)
            row.update(
                retrieved_at=retrieved_at,
                sha256=digest,
                bytes=str(size),
            )
            rows.append(row)
            print(f"{status:10} {source.title} ({size:,} bytes)")
        except Exception as exc:  # continue to alternate sources as required
            failures.append(f"{source.url}: {exc}")
            print(f"skipped    {source.title}: {exc}", file=sys.stderr)

    fields = [
        "url", "title", "publisher", "language", "crop", "license_note",
        "filename", "retrieved_at", "sha256", "bytes",
    ]
    with (ROOT / "data" / "sources.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    if failures:
        (ROOT / "data" / "fetch_failures.log").write_text("\n".join(failures), encoding="utf-8")
    else:
        (ROOT / "data" / "fetch_failures.log").unlink(missing_ok=True)
    if len(rows) < 4:
        raise RuntimeError(f"Only {len(rows)} documents were fetched; at least 4 are required")
    print(f"\nFetched {len(rows)} of {len(SOURCES)} sources; metadata written to data/sources.csv")
    return len(rows)


if __name__ == "__main__":
    fetch_all()

