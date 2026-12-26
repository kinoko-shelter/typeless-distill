"""Synthetic, privacy-free Typeless SQLite fixtures for unit & integration tests."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path


def create_mock_typeless_db(
    db_path: Path,
    include_v1_rows: bool = True,
    create_recordings: bool = True,
) -> Path:
    """Create a synthetic Typeless SQLite database matching real v1/v2 schemas."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE history (
            id TEXT PRIMARY KEY NOT NULL,
            refined_text TEXT,
            edited_text TEXT,
            status TEXT,
            duration REAL,
            app_version TEXT DEFAULT '0.0.0' NOT NULL,
            focused_app_name TEXT,
            focused_app_bundle_id TEXT,
            detected_language TEXT,
            hasRevertedAI INTEGER,
            audio_local_path TEXT,
            created_at TEXT,
            updated_at TEXT,
            mode TEXT DEFAULT 'voice_transcript'
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE history_v2 (
            id TEXT PRIMARY KEY NOT NULL,
            user_id TEXT,
            status TEXT,
            mode TEXT DEFAULT 'voice_transcript',
            refined_text TEXT,
            duration REAL,
            created_at TEXT,
            updated_at TEXT,
            audio_local_path TEXT,
            app_version TEXT DEFAULT '0.0.0' NOT NULL,
            mode_meta BLOB,
            audio_context TEXT
        )
        """
    )

    rec_dir = db_path.parent / "Recordings"
    if create_recordings:
        rec_dir.mkdir(parents=True, exist_ok=True)

    v2_samples = [
        (
            "v2-001",
            "completed",
            "voice_transcript",
            "帮我看一下这个 Docker 容器为什么一直重启，日志里一直报 OOM",
            12.4,
            "2026-11-22T02:15:00Z",
        ),
        (
            "v2-002",
            "completed",
            "voice_transcript",
            "我们这次重构有 3 个目标：\n\n1. 把 API 响应延迟压到 200ms 以内\n2. 补齐 SQLite 只读快照，防止锁表\n3. 清理旧的 Redis 缓存逻辑\n\n另外联系方式发你邮箱 test.user@example.com，或者打 13800138000，测试密钥 sk-proj-1234567890abcdef123456",
            45.2,
            "2026-11-22T07:30:00Z",
        ),
        (
            "v2-003",
            "completed",
            "voice_transcript",
            "其实这个方案我觉得还可以，但有两个细节要注意：\n• 先在 192.168.1.50 这台测试机上跑通\n• 输出 JSON 字段保持 camelCase，别改协议\n\n跑完记得把结果贴出来",
            31.0,
            "2026-11-23T11:20:00Z",
        ),
        (
            "v2-004",
            "completed",
            "voice_transcript",
            "你帮我把 Python 和 Rust 这两套接口的差异整理一下（特别是错误处理和超时策略），直接列成表格就行？",
            22.8,
            "2026-11-24T14:05:00Z",
        ),
        (
            "v2-005",
            "completed",
            "voice_transcript",
            "先不用改前端样式，先把 Docker 和 SQLite 的单测都跑绿再说",
            10.5,
            "2026-11-24T15:10:00Z",
        ),
        (
            "v2-006",
            "dismissed",
            "voice_transcript",
            "这是一条被取消的录音，默认不应该被提取",
            3.0,
            "2026-11-24T16:00:00Z",
        ),
        (
            "v2-007",
            "completed",
            "voice_transcript",
            "",
            2.1,
            "2026-11-24T16:05:00Z",
        ),
    ]

    for rid, status, mode, text, dur, ts in v2_samples:
        audio_path = str(rec_dir / f"{rid}.ogg")
        if create_recordings and status == "completed" and text:
            (rec_dir / f"{rid}.ogg").write_bytes(b"OggS-mock-audio")
        mode_meta = json.dumps({"ai_result": {"refined_text": text}}, ensure_ascii=False).encode("utf-8")
        cur.execute(
            """
            INSERT INTO history_v2
            (id, user_id, status, mode, refined_text, duration, created_at, updated_at, audio_local_path, app_version, mode_meta, audio_context)
            VALUES (?, 'u-test', ?, ?, ?, ?, ?, ?, ?, 'mac_2.10.0', ?, '{"_encrypted":true}')
            """,
            (rid, status, mode, text, dur, ts, ts, audio_path, mode_meta),
        )

    if include_v1_rows:
        cur.execute(
            """
            INSERT INTO history
            (id, refined_text, edited_text, status, duration, app_version, focused_app_name, focused_app_bundle_id, detected_language, hasRevertedAI, audio_local_path, created_at, updated_at, mode)
            VALUES (?, ?, ?, 'completed', 18.0, 'mac_1.9.0', 'Cursor', 'com.todesktop.cursor', 'zh', 0, NULL, '2026-11-20T09:00:00Z', '2026-11-20T09:00:20Z', 'voice_transcript')
            """,
            (
                "v1-001",
                "把 API 文档里过时的参数删掉，顺便加上 SQLite 示例",
                "把 API 文档里过时的参数删掉，顺便加上 SQLite 使用示例",
            ),
        )

    conn.commit()
    conn.close()
    return db_path
