"""Tests for MEMOTE configuration, CI workflows, and HTML summary rendering."""

from __future__ import annotations

import configparser
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import yaml

from ci import memote_summary
from scripts.gem_annotate.model_layout import REPO_ROOT


def _write_html(path: Path, payload: dict) -> Path:
    path.write_text(
        f"<html><script>window.data = {json.dumps(payload)};\n</script></html>",
        encoding="utf-8",
    )
    return path


class MemoteConfigAndWorkflowTests(unittest.TestCase):
    def test_memote_ini_points_to_existing_model_without_broken_experimental_stub(self):
        cfg = configparser.ConfigParser()
        cfg.read(REPO_ROOT / "memote.ini", encoding="utf-8")
        section = cfg["memote"]
        self.assertEqual(section["model"], "model/iyali26.xml")
        self.assertTrue((REPO_ROOT / section["model"]).is_file())
        self.assertEqual(section["github_username"], "wheeldon-lab")
        self.assertEqual(section["github_repository"], "iyali26_gem")
        self.assertEqual(section["deployment"], "gh-pages")
        self.assertNotIn("experimental", section)

    def test_workflows_parse_and_align_memote_settings(self):
        diff_wf = yaml.safe_load(
            (REPO_ROOT / ".github/workflows/diff-pr.yml").read_text(encoding="utf-8")
        )
        memote_wf = yaml.safe_load(
            (REPO_ROOT / ".github/workflows/memote.yml").read_text(encoding="utf-8")
        )

        # PyYAML parses bare `on:` as boolean True.
        diff_on = diff_wf[True]
        memote_on = memote_wf[True]
        self.assertEqual(diff_on["pull_request"]["branches"], ["main", "staging"])
        self.assertEqual(memote_on["push"]["branches"], ["main"])

        self.assertEqual(diff_wf["jobs"]["diff"]["timeout-minutes"], 45)
        self.assertEqual(memote_wf["jobs"]["report"]["timeout-minutes"], 45)

        diff_text = (REPO_ROOT / ".github/workflows/diff-pr.yml").read_text(
            encoding="utf-8"
        )
        memote_text = (REPO_ROOT / ".github/workflows/memote.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("memote==0.17.0", diff_text)
        self.assertIn("memote==0.17.0", memote_text)
        self.assertIn("test_inconsistent_min_stoichiometry", diff_text)

    def test_shell_scripts_are_executable_and_valid_bash(self):
        for rel in ("run.sh", "platform/ci/ghactions_deploy.sh"):
            script = REPO_ROOT / rel
            self.assertTrue(os.access(script, os.X_OK), f"{rel} is not executable")
            result = subprocess.run(
                ["bash", "-n", str(script)], capture_output=True, text=True, check=False
            )
            self.assertEqual(
                result.returncode, 0, f"bash -n failed for {rel}: {result.stderr}"
            )


class MemoteSummaryTests(unittest.TestCase):
    def test_diff_summary_formats_scores_and_deltas(self):
        payload = {
            "score": {
                "total_score": {
                    "diff": [
                        {"model": "base_iyli21.xml", "total_score": 0.1296},
                        {"model": "iyali26.xml", "total_score": 0.5524},
                    ]
                },
                "sections": {
                    "diff": [
                        {
                            "section": "consistency",
                            "score": 0.2857,
                            "model": "base_iyli21.xml",
                        },
                        {
                            "section": "annotation_met",
                            "score": 0.0,
                            "model": "base_iyli21.xml",
                        },
                        {
                            "section": "annotation_rxn",
                            "score": 0.25,
                            "model": "base_iyli21.xml",
                        },
                        {
                            "section": "annotation_gene",
                            "score": 0.0,
                            "model": "base_iyli21.xml",
                        },
                        {
                            "section": "annotation_sbo",
                            "score": 0.0,
                            "model": "base_iyli21.xml",
                        },
                        {
                            "section": "consistency",
                            "score": 0.3608,
                            "model": "iyali26.xml",
                        },
                        {
                            "section": "annotation_met",
                            "score": 0.5710,
                            "model": "iyali26.xml",
                        },
                        {
                            "section": "annotation_rxn",
                            "score": 0.7438,
                            "model": "iyali26.xml",
                        },
                        {
                            "section": "annotation_gene",
                            "score": 0.5653,
                            "model": "iyali26.xml",
                        },
                        {
                            "section": "annotation_sbo",
                            "score": 0.6952,
                            "model": "iyali26.xml",
                        },
                    ]
                },
            }
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            html_path = _write_html(Path(tmpdir) / "diff.html", payload)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = memote_summary.main(
                    [
                        str(html_path),
                        "--base-model",
                        "base_iyli21.xml",
                        "--head-model",
                        "iyali26.xml",
                        "--base-label",
                        "iYli21",
                        "--head-label",
                        "iYali26",
                    ]
                )
            self.assertEqual(rc, 0)
            out = buf.getvalue()
            self.assertIn("| Section | iYli21 | iYali26 | Delta |", out)
            self.assertIn(
                "| **Total Score** | **13.0%** | **55.2%** | **+42.3 pp** |", out
            )
            self.assertIn("| Consistency | 28.6% | 36.1% | +7.5 pp |", out)
            self.assertIn("| Annotation - SBO Terms | 0.0% | 69.5% | +69.5 pp |", out)

    def test_snapshot_summary_formats_scores(self):
        payload = {
            "score": {
                "total_score": 0.55235,
                "sections": [
                    {"section": "consistency", "score": 0.3608},
                    {"section": "annotation_met", "score": 0.5710},
                    {"section": "annotation_rxn", "score": 0.7438},
                    {"section": "annotation_gene", "score": 0.5653},
                    {"section": "annotation_sbo", "score": 0.6952},
                ],
            }
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            html_path = _write_html(Path(tmpdir) / "snap.html", payload)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = memote_summary.main(
                    [str(html_path), "--label", "model/iyali26.xml"]
                )
            self.assertEqual(rc, 0)
            out = buf.getvalue()
            self.assertIn("## MEMOTE Snapshot Summary (model/iyali26.xml)", out)
            self.assertIn("| **Total Score** | **55.2%** |", out)
            self.assertIn("| Annotation - Reactions | 74.4% |", out)

    def test_missing_window_data_raises(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            html_path = Path(tmpdir) / "bad.html"
            html_path.write_text("<html>no payload</html>", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "window.data"):
                memote_summary.extract_report_data(html_path)


if __name__ == "__main__":
    unittest.main()
