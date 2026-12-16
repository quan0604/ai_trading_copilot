"""Retrospective calendar loader (CAL-RETRO) with explicit NON_PIT labeling and coverage tracking."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from .contracts import CALENDAR_NON_PIT_FLAG, CalendarEvent, EvaluabilityStatus


@dataclass(frozen=True)
class CalendarManifest:
    source_id: str
    source_url: str
    version: str
    retrieved_utc: str
    sha256: str
    taxonomy: str
    timezone_name: str
    covered_dates: tuple[str, ...]
    missing_dates: tuple[str, ...]
    event_count: int
    non_pit_flag: str = CALENDAR_NON_PIT_FLAG
    status: EvaluabilityStatus = EvaluabilityStatus.EVALUABLE


def _parse_utc(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"scheduled_utc must be ISO string, got {value!r}")
    text = value.replace("Z", "+00:00")
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        raise ValueError(f"scheduled_utc must be timezone-aware: {value!r}")
    return dt.astimezone(timezone.utc)


def build_calendar_manifest(
    events: Sequence[CalendarEvent],
    *,
    source_id: str,
    source_url: str = "",
    version: str = "unknown",
    retrieved_utc: str = "",
    sha256: str = "",
    taxonomy: str = "USD_HIGH_IMPACT",
    timezone_name: str = "UTC",
    covered_dates: Sequence[str] = (),
    missing_dates: Sequence[str] = (),
) -> CalendarManifest:
    """Create a CalendarManifest; marks CALENDAR_INPUT_MISSING if no covered dates exist."""
    status = EvaluabilityStatus.EVALUABLE if covered_dates else EvaluabilityStatus.CALENDAR_INPUT_MISSING
    return CalendarManifest(
        source_id=source_id,
        source_url=source_url,
        version=version,
        retrieved_utc=retrieved_utc,
        sha256=sha256,
        taxonomy=taxonomy,
        timezone_name=timezone_name,
        covered_dates=tuple(covered_dates),
        missing_dates=tuple(missing_dates),
        event_count=len(events),
        non_pit_flag=CALENDAR_NON_PIT_FLAG,
        status=status,
    )


def load_retro_calendar(path: str | Path) -> tuple[tuple[CalendarEvent, ...], CalendarManifest]:
    """Load retrospective economic calendar JSON and enforce RETROSPECTIVE_NON_PIT labeling."""
    p = Path(path)
    raw_bytes = p.read_bytes()
    file_sha = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    source_id = str(payload.get("source_id", "")).strip()
    if not source_id:
        raise ValueError("calendar manifest missing source_id")

    events: list[CalendarEvent] = []
    for row in payload.get("events", []):
        currency = str(row.get("currency", "")).upper()
        impact = str(row.get("impact", "")).upper()
        if not currency or not impact:
            continue
        events.append(
            CalendarEvent(
                event_id=str(row["event_id"]),
                currency=currency,
                impact=impact,
                scheduled_utc=_parse_utc(row["scheduled_utc"]),
                title=str(row.get("title", "")),
                source_id=source_id,
                non_pit_flag=CALENDAR_NON_PIT_FLAG,
            )
        )

    manifest = build_calendar_manifest(
        events,
        source_id=source_id,
        source_url=str(payload.get("source_url", "")),
        version=str(payload.get("version", "unknown")),
        retrieved_utc=str(payload.get("retrieved_utc", "")),
        sha256=file_sha,
        taxonomy=str(payload.get("taxonomy", "USD_HIGH_IMPACT")),
        timezone_name=str(payload.get("timezone", "UTC")),
        covered_dates=tuple(payload.get("covered_dates", ())),
        missing_dates=tuple(payload.get("missing_dates", ())),
    )
    return tuple(events), manifest
