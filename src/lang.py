from __future__ import annotations

import re

BANGLA_RE = re.compile(r"[\u0980-\u09ff]")
LETTER_RE = re.compile(r"[^\W\d_]", re.UNICODE)


def bangla_ratio(text: str) -> float:
    letters = LETTER_RE.findall(text)
    if not letters:
        return 0.0
    return sum(bool(BANGLA_RE.match(char)) for char in letters) / len(letters)


def detect_language(text: str) -> str:
    return "bn" if bangla_ratio(text) >= 0.15 else "en"


def looks_garbled_bangla(text: str) -> bool:
    """Flag likely legacy-font/mojibake extraction while avoiding English PDFs."""
    if not text.strip():
        return True
    mojibake = sum(text.count(token) for token in ("à¦", "à§", "Ã", "Â", "�"))
    expected_bangla_hint = any(x in text.lower() for x in ("bangla", "bangladesh", "ব্রি", "ধান"))
    return mojibake >= 3 or (expected_bangla_hint and mojibake > 0 and bangla_ratio(text) < 0.02)


def infer_crop(query: str) -> str | None:
    q = query.lower()
    terms = {
        "rice": ("rice", "paddy", "ধান", "চাল", "বোরো", "আমন", "আউশ"),
        "potato": ("potato", "tuber", "আলু"),
        "soil": ("soil", "salinity", "fertilizer", "organic matter", "মাটি", "লবণাক্ত", "সার"),
    }
    scores = {crop: sum(term in q for term in words) for crop, words in terms.items()}
    crop, score = max(scores.items(), key=lambda item: item[1])
    return crop if score else None


def is_agricultural_query(query: str) -> bool:
    """Conservative lexical scope gate used alongside semantic similarity."""
    if infer_crop(query):
        return True
    q = query.lower()
    general_terms = (
        "agriculture", "farmer", "farming", "crop", "planting", "harvest",
        "seed", "irrigation", "pest", "disease", "blast", "blight", "wilt",
        "storage", "cultivation", "yield", "field", "কৃষি", "কৃষক", "ফসল",
        "বীজ", "সেচ", "রোগ", "বালাই", "পোকা", "চাষ", "ফলন", "জমি",
    )
    return any(term in q for term in general_terms)

