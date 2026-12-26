"""Safe read-only extraction of Typeless history records (history_v2 + legacy history)."""

from __future__ import annotations

import json
import shutil
import sqlite3
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class HistoryRecord:
    """Normalized Typeless dictation record."""

    id: str
    source_table: str  # history_v2 | history
    status: str
    mode: str
    refined_text: str
    edited_text: str | None
    duration: float | None
    created_at: str | None
    updated_at: str | None
    app_version: str | None
    focused_app_name: str | None
    focused_app_bundle_id: str | None
    detected_language: str | None
    audio_local_path: str | None
    has_audio_file: bool
    has_reverted_ai: bool | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _decode_json_blob(value: Any) -> dict[str, Any]:
    if not value:
        return {}
    if isinstance(value, (bytes, bytearray)):
        try:
            value = value.decode("utf-8", errors="ignore")
        except Exception:
            return {}
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}
    return {}


def _check_audio_exists(audio_local_path: str | None, db_dir: Path) -> tuple[str | None, bool]:
    if not audio_local_path:
        return None, False
    p = Path(audio_local_path)
    if p.is_file():
        return str(p), True
    # Also check sibling Recordings/<filename> in case the DB was copied/moved.
    alt = db_dir / "Recordings" / p.name
    if alt.is_file():
        return str(alt), True
    return audio_local_path, False


def _query_table(
    conn: sqlite3.Connection,
    table: str,
    db_dir: Path,
    include_non_completed: bool = False,
) -> list[HistoryRecord]:
    cur = conn.cursor()
    cols = {row[1] for row in cur.execute(f'PRAGMA table_info("{table}")').fetchall()}
    if "refined_text" not in cols:
        return []

    wanted = [
        "id",
        "status",
        "mode",
        "refined_text",
        "edited_text",
        "duration",
        "created_at",
        "updated_at",
        "app_version",
        "focused_app_name",
        "focused_app_bundle_id",
        "detected_language",
        "audio_local_path",
        "mode_meta",
        "hasRevertedAI",
    ]
    select_cols = [c for c in wanted if c in cols]
    sql = f'SELECT {", ".join(f"""\"{c}\"""" for c in select_cols)} FROM "{table}"'
    if "created_at" in cols:
        sql += " ORDER BY created_at ASC"

    records: list[HistoryRecord] = []
    for row in cur.execute(sql).fetchall():
        data = dict(zip(select_cols, row))
        status = (data.get("status") or "").strip().lower()
        if not include_non_completed and status and status != "completed":
            continue

        refined = data.get("refined_text")
        mode_meta = _decode_json_blob(data.get("mode_meta"))
        if (not refined or not str(refined).strip()) and isinstance(
            mode_meta.get("ai_result"), dict
        ):
            refined = mode_meta["ai_result"].get("refined_text")

        if not refined or not str(refined).strip():
            continue

        refined_clean = str(refined).strip()
        edited = data.get("edited_text")
        edited_clean = str(edited).strip() if edited and str(edited).strip() else None

        duration_raw = data.get("duration")
        try:
            duration = float(duration_raw) if duration_raw is not None else None
        except (TypeError, ValueError):
            duration = None

        audio_path, has_audio = _check_audio_exists(data.get("audio_local_path"), db_dir)

        reverted_raw = data.get("hasRevertedAI")
        has_reverted = bool(reverted_raw) if reverted_raw is not None else None

        records.append(
            HistoryRecord(
                id=str(data.get("id") or ""),
                source_table=table,
                status=status or "completed",
                mode=str(data.get("mode") or "voice_transcript"),
                refined_text=refined_clean,
                edited_text=edited_clean,
                duration=duration,
                created_at=data.get("created_at"),
                updated_at=data.get("updated_at"),
                app_version=data.get("app_version"),
                focused_app_name=data.get("focused_app_name"),
                focused_app_bundle_id=data.get("focused_app_bundle_id"),
                detected_language=data.get("detected_language")
                or mode_meta.get("output_language"),
                audio_local_path=audio_path,
                has_audio_file=has_audio,
                has_reverted_ai=has_reverted,
            )
        )
    return records


def extract_history(
    db_path: str | Path,
    include_non_completed: bool = False,
    min_chars: int = 1,
) -> tuple[list[HistoryRecord], dict[str, Any]]:
    """Extract normalized Typeless history records from a local SQLite database.

    Always copies the database (+ WAL/SHM sidecars if present) to an isolated
    temporary directory and opens it read-only so the running Typeless app is
    never locked or modified.
    """
    src = Path(db_path).expanduser().resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Typeless database not found: {src}")

    with tempfile.TemporaryDirectory(prefix="typeless_extract_") as tmpdir:
        snap = Path(tmpdir) / src.name
        shutil.copy2(src, snap)
        for suffix in ("-wal", "-shm"):
            sidecar = Path(f"{src}{suffix}")
            if sidecar.is_file():
                shutil.copy2(sidecar, Path(f"{snap}{suffix}"))

        conn = sqlite3.connect(f"file:{snap}?mode=ro", uri=True, timeout=5.0)
        try:
            cur = conn.cursor()
            tables = {
                row[0]
                for row in cur.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            seen_ids: set[str] = set()
            merged: list[HistoryRecord] = []
            table_counts: dict[str, int] = {}
            status_breakdown: dict[str, int] = {}

            for tbl in ("history_v2", "history"):
                if tbl not in tables:
                    continue
                total_rows = cur.execute(f'SELECT COUNT(*) FROM "{tbl}"').fetchone()[0]
                table_counts[tbl] = total_rows
                cols = {row[1] for row in cur.execute(f'PRAGMA table_info("{tbl}")').fetchall()}
                if "status" in cols:
                    for st, cnt in cur.execute(
                        f'SELECT COALESCE(status, "unknown"), COUNT(*) FROM "{tbl}" GROUP BY status'
                    ).fetchall():
                        status_breakdown[str(st)] = status_breakdown.get(str(st), 0) + cnt

                for rec in _query_table(
                    conn,
                    tbl,
                    db_dir=src.parent,
                    include_non_completed=include_non_completed,
                ):
                    if len(rec.refined_text) < min_chars:
                        continue
                    if rec.id and rec.id in seen_ids:
                        continue
                    if rec.id:
                        seen_ids.add(rec.id)
                    merged.append(rec)
        finally:
            conn.close()

    merged.sort(key=lambda r: r.created_at or "")
    meta = {
        "db_path": str(src),
        "tables_present": sorted(table_counts.keys()),
        "raw_table_rows": table_counts,
        "status_breakdown": status_breakdown,
        "extracted_count": len(merged),
        "audio_files_available": sum(1 for r in merged if r.has_audio_file),
    }
    return merged, meta
