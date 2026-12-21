from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path

try:
    from .config import ROOT, Settings
except ImportError:
    from config import ROOT, Settings

_LOCK = threading.Lock()


def _log_limit(kind: str) -> None:
    log_file = ROOT / "logs" / "queries.jsonl"
    log_file.parent.mkdir(parents=True, exist_ok=True)
    record = {"timestamp": datetime.now().astimezone().isoformat(), "event": "limit_hit", "limit": kind}
    with log_file.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")


def check_query(query: str, session_count: int, settings: Settings) -> tuple[bool, str]:
    if len(query.strip()) < 3:
        return False, "Please enter a longer question."
    if len(query) > settings.max_query_chars:
        _log_limit("input_length")
        return False, f"Questions are limited to {settings.max_query_chars} characters."
    if session_count >= settings.session_query_limit:
        _log_limit("session")
        return False, "This session has reached its query limit. Please start a new session later."

    usage_file = ROOT / "logs" / "daily_usage.json"
    today = datetime.now().astimezone().date().isoformat()
    with _LOCK:
        usage_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            usage = json.loads(usage_file.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            usage = {"date": today, "count": 0}
        if usage.get("date") != today:
            usage = {"date": today, "count": 0}
        if int(usage.get("count", 0)) >= settings.daily_query_limit:
            _log_limit("daily")
            return False, "The public demo has reached today's query limit. Please try again tomorrow."
        usage["count"] = int(usage.get("count", 0)) + 1
        temporary = usage_file.with_suffix(".tmp")
        temporary.write_text(json.dumps(usage), encoding="utf-8")
        temporary.replace(usage_file)
    return True, ""

