"""End-to-end unit tests for typeless-distill."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from tests.fixtures import create_mock_typeless_db
from typeless_distill.analyzer import analyze_records
from typeless_distill.cli import main as cli_main
from typeless_distill.extractor import extract_history
from typeless_distill.locator import discover_typeless_dbs
from typeless_distill.packager import build_all_artifacts, validate_style_pack_zip
from typeless_distill.redactor import PrivacyRedactor


class TypelessDistillPipelineTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="typeless_distill_test_")
        self.root = Path(self._tmp.name)
        self.db_path = create_mock_typeless_db(
            self.root / "custom_backup" / "MyTypelessFolder" / "typeless.db"
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_locator_discovers_non_default_directory_and_ignores_unrelated_db(self) -> None:
        # Place a non-Typeless SQLite DB alongside to make sure schema verification rejects it.
        fake_db = self.root / "custom_backup" / "typeless.db"
        conn = sqlite3.connect(fake_db)
        conn.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT)")
        conn.commit()
        conn.close()

        cands = discover_typeless_dbs(search_roots=[self.root], scan=True)
        self.assertEqual(len(cands), 1)
        self.assertEqual(Path(cands[0].path).resolve(), self.db_path.resolve())
        self.assertEqual(cands[0].valid_text_rows, 6)  # 5 v2 + 1 v1
        self.assertEqual(cands[0].recordings_count, 5)
        self.assertIn("history_v2", cands[0].tables)
        self.assertIn("history", cands[0].tables)

    def test_locator_accepts_directory_argument(self) -> None:
        cands = discover_typeless_dbs(explicit_path=self.db_path.parent)
        self.assertEqual(len(cands), 1)
        self.assertEqual(Path(cands[0].path).resolve(), self.db_path.resolve())

    def test_extract_redact_and_analyze(self) -> None:
        records, meta = extract_history(self.db_path)
        # dismissed & empty rows must be excluded by default
        self.assertEqual(len(records), 6)
        self.assertEqual(meta["audio_files_available"], 5)

        redactor = PrivacyRedactor(enabled=True, extra_words=["测试机"])
        for rec in records:
            rec.refined_text = redactor.redact(rec.refined_text)

        joined = "\n".join(r.refined_text for r in records)
        self.assertNotIn("test.user@example.com", joined)
        self.assertNotIn("13800138000", joined)
        self.assertNotIn("sk-proj-1234567890abcdef123456", joined)
        self.assertNotIn("192.168.1.50", joined)
        self.assertNotIn("测试机", joined)
        self.assertIn("[EMAIL]", joined)
        self.assertIn("[PHONE]", joined)
        self.assertIn("[API_KEY]", joined)
        self.assertIn("[IP_ADDR]", joined)
        self.assertIn("[CUSTOM_REDACTED]", joined)

        bundle = analyze_records(records, meta, redactor.summary(), max_samples=10)
        self.assertEqual(bundle["overview"]["valid_records"], 6)
        punct = bundle["stats"]["punctuation"]
        self.assertGreaterEqual(punct["statement_no_trailing_period_ratio"], 0.9)
        self.assertGreaterEqual(punct["pangu_spacing_ratio"], 0.8)

        terms = {h["term"] for h in bundle["hotword_candidates"]}
        self.assertIn("SQLite", terms)
        self.assertIn("Docker", terms)
        self.assertIn("API", terms)
        self.assertGreaterEqual(len(bundle["samples"]), 4)

    def test_build_artifacts_and_zip_validation(self) -> None:
        records, meta = extract_history(self.db_path)
        redactor = PrivacyRedactor(enabled=True)
        for rec in records:
            rec.refined_text = redactor.redact(rec.refined_text)
        bundle = analyze_records(records, meta, redactor.summary())

        agent_distilled = {
            "pack_name": "Test Custom Typeless",
            "description": "Synthetic test pack",
            "base_mode": "light",
            "persona_summary": "Direct technical communicator who prefers structured lists.",
            "style_rules": ["No trailing period", "Use Pangu spacing"],
            "voice_polish_prompt": "# Role\nClean speech.\n\n{{HOTWORDS}}\n",
            "agent_context_prompt": "# Personal Context\nBe concise and structured.\n",
            "hotwords": [
                {"phrase": "SQLite", "category": "db"},
                {"phrase": "Docker", "category": "infra"},
            ],
            "correction_rules": [
                {"pattern": "多客", "replacement": "Docker"},
            ],
            "examples": [
                {
                    "title": "List formatting",
                    "input": "呃帮我做两件事第一跑测试第二改文档",
                    "output": "帮我做两件事：\n\n1. 跑测试\n2. 改文档",
                }
            ],
        }

        out_dir = self.root / "out"
        artifacts = build_all_artifacts(
            bundle=bundle,
            output_dir=out_dir,
            agent_distilled=agent_distilled,
        )

        zip_info = validate_style_pack_zip(artifacts["style_pack_zip"])
        self.assertTrue(zip_info["valid"])
        self.assertEqual(zip_info["manifest"]["schemaVersion"], 1)
        self.assertEqual(zip_info["manifest"]["name"], "Test Custom Typeless")
        self.assertEqual(zip_info["examples_count"], 1)

        html_content = Path(artifacts["report_html"]).read_text(encoding="utf-8")
        self.assertIn("Test Custom Typeless", html_content)
        self.assertIn("Direct technical communicator", html_content)
        self.assertNotIn("http://", html_content)
        self.assertNotIn("https://", html_content)

        dictionary = json.loads(Path(artifacts["dictionary_json"]).read_text(encoding="utf-8"))
        self.assertEqual([d["phrase"] for d in dictionary], ["SQLite", "Docker"])

        corrections = json.loads(
            Path(artifacts["correction_rules_json"]).read_text(encoding="utf-8")
        )
        self.assertEqual(len(corrections), 1)
        self.assertEqual(corrections[0]["replacement"], "Docker")

    def test_cli_end_to_end(self) -> None:
        bundle_file = self.root / "bundle.json"
        out_dir = self.root / "cli_out"

        rc1 = cli_main(["locate", "--search-root", str(self.root), "--scan", "--json"])
        self.assertEqual(rc1, 0)

        rc2 = cli_main(
            ["extract", "--db", str(self.db_path), "-o", str(bundle_file), "--json"]
        )
        self.assertEqual(rc2, 0)
        self.assertTrue(bundle_file.is_file())

        rc3 = cli_main(
            ["build", "--bundle", str(bundle_file), "-o", str(out_dir), "--name", "CLI Style"]
        )
        self.assertEqual(rc3, 0)
        self.assertTrue((out_dir / "style-pack.zip").is_file())
        self.assertTrue((out_dir / "report.html").is_file())

        rc4 = cli_main(["verify-zip", str(out_dir / "style-pack.zip")])
        self.assertEqual(rc4, 0)


if __name__ == "__main__":
    unittest.main()
