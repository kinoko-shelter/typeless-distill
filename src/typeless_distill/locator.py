"""Cross-platform discovery and verification of local Typeless SQLite databases."""

from __future__ import annotations

import os
import platform
import shutil
import sqlite3
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

SKIP_DIR_NAMES = {
    ".git",
    ".svn",
    ".hg",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "Cache",
    "Caches",
    "Code Cache",
    "GPUCache",
    "Crashpad",
    "blob_storage",
    "Shared Dictionary",
    "Recordings",
    "Logs",
    "Trash",
    ".Trash",
    "Library/Caches",
    "System",
    "Applications",
}

KNOWN_DB_FILENAMES = {"typeless.db", "typeless.sqlite", "typeless.sqlite3"}


@dataclass
class DatabaseCandidate:
    """A discovered and verified Typeless SQLite database candidate."""

    path: str
    source: str  # explicit | env | default | scan
    tables: list[str]
    history_v2_rows: int
    history_v1_rows: int
    valid_text_rows: int
    size_bytes: int
    modified_at: float
    recordings_dir: str | None = None
    recordings_count: int = 0

    def to_dict(self) -> dict:
        return asdict(self)


def _platform_default_paths() -> list[Path]:
    home = Path.home()
    system = platform.system().lower()
    candidates: list[Path] = []

    if system == "darwin":
        app_support = home / "Library" / "Application Support"
        candidates.extend(
            [
                app_support / "Typeless" / "typeless.db",
                app_support / "typeless" / "typeless.db",
                app_support / "now.typeless.desktop" / "typeless.db",
            ]
        )
    elif system == "windows":
        appdata = Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))
        localappdata = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
        candidates.extend(
            [
                appdata / "Typeless" / "typeless.db",
                appdata / "typeless" / "typeless.db",
                appdata / "now.typeless.desktop" / "typeless.db",
                localappdata / "Typeless" / "typeless.db",
                localappdata / "now.typeless.desktop" / "typeless.db",
            ]
        )
    else:
        xdg_config = Path(os.environ.get("XDG_CONFIG_HOME", home / ".config"))
        xdg_data = Path(os.environ.get("XDG_DATA_HOME", home / ".local" / "share"))
        candidates.extend(
            [
                xdg_config / "Typeless" / "typeless.db",
                xdg_config / "typeless" / "typeless.db",
                xdg_data / "Typeless" / "typeless.db",
                xdg_data / "typeless" / "typeless.db",
            ]
        )
        # WSL convenience: check mounted Windows user profiles if present.
        mnt_users = Path("/mnt/c/Users")
        if mnt_users.is_dir():
            for user_dir in mnt_users.iterdir():
                if not user_dir.is_dir():
                    continue
                for rel in (
                    "AppData/Roaming/Typeless/typeless.db",
                    "AppData/Local/Typeless/typeless.db",
                ):
                    candidates.append(user_dir / rel)

    return candidates


def _default_scan_roots() -> list[Path]:
    home = Path.home()
    system = platform.system().lower()
    roots: list[Path] = []

    if system == "darwin":
        roots.extend(
            [
                home / "Library" / "Application Support",
                home / "Library" / "Containers",
                home / "Documents",
                home / "Downloads",
                home / "Desktop",
            ]
        )
    elif system == "windows":
        for env_key in ("APPDATA", "LOCALAPPDATA"):
            val = os.environ.get(env_key)
            if val:
                roots.append(Path(val))
        roots.extend([home / "Documents", home / "Downloads", home / "Desktop"])
    else:
        roots.extend(
            [
                Path(os.environ.get("XDG_CONFIG_HOME", home / ".config")),
                Path(os.environ.get("XDG_DATA_HOME", home / ".local" / "share")),
                home / "Documents",
                home / "Downloads",
            ]
        )
    return [r for r in roots if r.exists() and r.is_dir()]


def _inspect_sqlite_readonly(db_path: Path) -> tuple[list[str], int, int, int] | None:
    """Safely verify whether a file is a valid Typeless SQLite database.

    Returns (typeless_tables, v2_rows, v1_rows, valid_text_rows) or None.
    """
    if not db_path.is_file():
        return None
    try:
        with db_path.open("rb") as fh:
            header = fh.read(16)
        if not header.startswith(b"SQLite format 3\x00"):
            return None
    except OSError:
        return None

    def _query(target: Path) -> tuple[list[str], int, int, int] | None:
        conn = sqlite3.connect(f"file:{target}?mode=ro", uri=True, timeout=2.0)
        try:
            cur = conn.cursor()
            tables = {
                row[0]
                for row in cur.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            matched = sorted(t for t in ("history_v2", "history") if t in tables)
            if not matched:
                return None

            # Verify expected Typeless column `refined_text` exists in at least one matched table.
            verified_tables: list[str] = []
            v2_rows = 0
            v1_rows = 0
            valid_text_rows = 0

            for tbl in matched:
                cols = {
                    row[1]
                    for row in cur.execute(f'PRAGMA table_info("{tbl}")').fetchall()
                }
                if "refined_text" not in cols:
                    continue
                verified_tables.append(tbl)
                total = cur.execute(f'SELECT COUNT(*) FROM "{tbl}"').fetchone()[0]
                if "status" in cols:
                    non_empty = cur.execute(
                        f'SELECT COUNT(*) FROM "{tbl}" '
                        "WHERE refined_text IS NOT NULL AND trim(refined_text) != '' "
                        "AND (status IS NULL OR trim(status) = '' OR lower(trim(status)) = 'completed')"
                    ).fetchone()[0]
                else:
                    non_empty = cur.execute(
                        f'SELECT COUNT(*) FROM "{tbl}" '
                        "WHERE refined_text IS NOT NULL AND trim(refined_text) != ''"
                    ).fetchone()[0]
                if tbl == "history_v2":
                    v2_rows = total
                else:
                    v1_rows = total
                valid_text_rows += non_empty

            if not verified_tables:
                return None
            return verified_tables, v2_rows, v1_rows, valid_text_rows
        finally:
            conn.close()

    try:
        return _query(db_path)
    except sqlite3.OperationalError:
        # Fallback to a temporary snapshot copy in case Typeless holds a write lock.
        with tempfile.TemporaryDirectory(prefix="typeless_probe_") as tmpdir:
            copy_path = Path(tmpdir) / db_path.name
            try:
                shutil.copy2(db_path, copy_path)
                for suffix in ("-wal", "-shm"):
                    sidecar = Path(f"{db_path}{suffix}")
                    if sidecar.is_file():
                        shutil.copy2(sidecar, Path(f"{copy_path}{suffix}"))
                return _query(copy_path)
            except Exception:
                return None
    except sqlite3.DatabaseError:
        return None


def _build_candidate(db_path: Path, source: str) -> DatabaseCandidate | None:
    res = _inspect_sqlite_readonly(db_path)
    if res is None:
        return None
    tables, v2_rows, v1_rows, valid_text_rows = res
    try:
        stat = db_path.stat()
    except OSError:
        return None

    recordings_dir: str | None = None
    recordings_count = 0
    rec_candidate = db_path.parent / "Recordings"
    if rec_candidate.is_dir():
        recordings_dir = str(rec_candidate.resolve())
        try:
            recordings_count = sum(
                1
                for entry in rec_candidate.iterdir()
                if entry.is_file() and entry.suffix.lower() in {".ogg", ".wav", ".mp3", ".m4a"}
            )
        except OSError:
            recordings_count = 0

    return DatabaseCandidate(
        path=str(db_path.resolve()),
        source=source,
        tables=tables,
        history_v2_rows=v2_rows,
        history_v1_rows=v1_rows,
        valid_text_rows=valid_text_rows,
        size_bytes=stat.st_size,
        modified_at=stat.st_mtime,
        recordings_dir=recordings_dir,
        recordings_count=recordings_count,
    )


def _expand_explicit_path(raw: str | Path) -> list[Path]:
    p = Path(raw).expanduser()
    if p.is_file():
        return [p]
    if p.is_dir():
        found: list[Path] = []
        for name in KNOWN_DB_FILENAMES:
            cand = p / name
            if cand.is_file():
                found.append(cand)
        if not found:
            for child in p.iterdir():
                if child.is_file() and child.suffix.lower() in {".db", ".sqlite", ".sqlite3"}:
                    found.append(child)
        return found
    return []


def _scan_directory(
    root: Path,
    max_depth: int = 4,
    timeout_sec: float = 6.0,
    deadline: float | None = None,
) -> list[Path]:
    """Bounded recursive search for Typeless database files."""
    if deadline is None:
        deadline = time.monotonic() + timeout_sec

    found: list[Path] = []
    root_depth = len(root.parts)

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        if time.monotonic() > deadline:
            break
        current = Path(dirpath)
        depth = len(current.parts) - root_depth

        # Prune ignored directories and enforce depth limit.
        dirnames[:] = [
            d
            for d in dirnames
            if d not in SKIP_DIR_NAMES
            and not d.startswith(".Trash")
            and (depth < max_depth)
        ]

        # Prioritize folders whose name hints at typeless.
        dirnames.sort(key=lambda d: (0 if "typeless" in d.lower() else 1, d.lower()))

        for fname in filenames:
            lower = fname.lower()
            if lower in KNOWN_DB_FILENAMES or (
                "typeless" in lower and lower.endswith((".db", ".sqlite", ".sqlite3"))
            ):
                found.append(current / fname)
            elif "typeless" in current.name.lower() and lower.endswith(
                (".db", ".sqlite", ".sqlite3")
            ):
                found.append(current / fname)

    return found


def discover_typeless_dbs(
    explicit_path: str | Path | None = None,
    search_roots: Iterable[str | Path] | None = None,
    scan: bool = False,
    max_depth: int = 4,
    timeout_sec: float = 6.0,
    include_defaults: bool | None = None,
) -> list[DatabaseCandidate]:
    """Discover and rank verified Typeless SQLite databases.

    Order of discovery:
      1. Explicit path argument (`--db`), accepting either a file or a directory.
      2. Environment variable `TYPELESS_DB_PATH`.
      3. Known OS default paths (macOS / Windows / Linux / WSL).
      4. Bounded scan across common user directories (automatically triggered when
         earlier methods find nothing, or forced when `scan=True` or `search_roots` is given).
    """
    seen_files: set[tuple[int, int] | str] = set()
    candidates: list[DatabaseCandidate] = []

    def _dedup_key(path: Path) -> tuple[int, int] | str | None:
        try:
            st = path.stat()
            if st.st_ino:
                return (st.st_dev, st.st_ino)
        except OSError:
            return None
        try:
            return os.path.normcase(str(path.resolve()))
        except OSError:
            return None

    def _try_add(path: Path, source: str) -> None:
        expanded = path.expanduser()
        key = _dedup_key(expanded)
        if key is None or key in seen_files:
            return
        seen_files.add(key)
        cand = _build_candidate(expanded, source)
        if cand is not None:
            candidates.append(cand)

    roots_list = list(search_roots) if search_roots else []
    use_defaults = (
        include_defaults
        if include_defaults is not None
        else (not explicit_path and not roots_list)
    )

    if explicit_path:
        for p in _expand_explicit_path(explicit_path):
            _try_add(p, "explicit")
        if candidates and not scan and not roots_list:
            return candidates

    env_path = os.environ.get("TYPELESS_DB_PATH")
    if env_path and (use_defaults or not roots_list):
        for p in _expand_explicit_path(env_path):
            _try_add(p, "env")

    if use_defaults:
        for p in _platform_default_paths():
            if p.exists():
                _try_add(p, "default")

    should_scan = scan or bool(roots_list) or (not candidates and not explicit_path)
    if should_scan:
        roots = (
            [Path(r).expanduser() for r in roots_list if Path(r).expanduser().is_dir()]
            if roots_list
            else _default_scan_roots()
        )
        deadline = time.monotonic() + timeout_sec
        for root in roots:
            if time.monotonic() > deadline:
                break
            for found_path in _scan_directory(
                root, max_depth=max_depth, timeout_sec=timeout_sec, deadline=deadline
            ):
                _try_add(found_path, "scan")

    source_priority = {"explicit": 0, "env": 1, "default": 2, "scan": 3}
    candidates.sort(
        key=lambda c: (
            source_priority.get(c.source, 9),
            -c.valid_text_rows,
            -c.modified_at,
        )
    )
    return candidates


def resolve_typeless_db(
    explicit_path: str | Path | None = None,
    search_roots: Iterable[str | Path] | None = None,
    scan: bool = False,
) -> DatabaseCandidate:
    """Resolve the best Typeless database candidate or raise a helpful FileNotFoundError."""
    candidates = discover_typeless_dbs(
        explicit_path=explicit_path,
        search_roots=search_roots,
        scan=scan,
    )
    if not candidates:
        hint = (
            f"No valid Typeless SQLite database found"
            + (f" at '{explicit_path}'" if explicit_path else "")
            + ". Try running `typeless-distill locate --scan` or pass `--db /path/to/typeless.db` "
            "(or set TYPELESS_DB_PATH)."
        )
        raise FileNotFoundError(hint)
    return candidates[0]
