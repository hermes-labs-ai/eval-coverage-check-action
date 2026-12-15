"""Exercise the release that the action actually installs."""

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote

from eval_coverage_check import check_inspect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from summary import REPO, render

from replay import STATES, fixtures


def audit(plan, log):
    with tempfile.TemporaryDirectory() as tmp:
        roster, export = Path(tmp, "plan.json"), Path(tmp, "run.json")
        roster.write_text(json.dumps(plan))
        export.write_text(json.dumps(log))
        return check_inspect(export, roster, "grade")["summary"]


class ReplayTests(unittest.TestCase):
    def test_round_trip(self):
        for counts in [
            {"pass": 1, "fail": 1},
            {"missing_record": 1},
            {"pass": 2, "run_status": "cancelled"},
            {"pass": 1, "unknown_records": 2},
            {
                "pass": 2,
                "unknown_records": 5,
                "duplicate_identities": 1,
                "duplicate_extra_records": 3,
            },
            {
                **dict.fromkeys(STATES, 1),
                "duplicate_identities": 2,
                "duplicate_extra_records": 5,
                "unknown_records": 3,
            },
            {
                "pass": 9995,
                "ambiguous_record": 1,
                "unknown_records": 3,
                "duplicate_identities": 2,
                "duplicate_extra_records": 3,
            },
        ]:
            with self.subTest(counts=counts):
                receipt = audit(*fixtures(counts))
                report = render(receipt, {})
                extracted = json.loads(re.search(r"counts: '(.+)'", report)[1])
                self.assertEqual(extracted, counts)
                fragment = re.search(r"#counts=([^)]+)", report)[1]
                self.assertEqual(json.loads(unquote(fragment)), counts)
                second = audit(*fixtures(extracted))
                self.assertEqual(second, receipt)
                self.assertIn(
                    "Synthetic replay", render(second, {"COVERAGE_SYNTHETIC": "true"})
                )

    def test_public_example_matches_generated_summary(self):
        counts = {"fail": 1, "error_without_score": 1, "missing_record": 1}
        report = render(audit(*fixtures(counts)), {})
        excerpt, divider, _ = report.partition("<details>")
        self.assertTrue(divider)
        self.assertIn("[Replay these counts in your browser]", excerpt)
        readme = Path(__file__).resolve().parents[1] / "README.md"
        self.assertIn(excerpt, readme.read_text(encoding="utf-8"))

    def test_private_data_stays_out(self):
        plan, log = fixtures({"pass": 1, "missing_record": 1})
        plan[0]["id"] = log["samples"][0]["id"] = "private-case"
        log["eval"]["run_id"] = "private-run"
        log["samples"][0]["input"] = "private-prompt"
        receipt = audit(plan, log)
        env = {"COVERAGE_REPO": REPO, "COVERAGE_REF": "private\nrun: echo bad"}
        report = render(receipt, env)
        self.assertNotIn("private", report)
        self.assertNotIn(receipt["source_log_sha256"], report)
        self.assertNotIn(receipt["roster_sha256"], report)
        self.assertIn("1 of 2", report)
        self.assertIn("fail the coverage check", report)
        env["COVERAGE_REF"] = "a" * 40
        self.assertIn(f"{REPO}/replay@" + "a" * 40, render(receipt, env))

    def test_reject_impossible_or_untrusted_counts(self):
        for counts in [
            {},
            None,
            {"pass": True},
            {"pass": 0.5},
            {"pass": -1},
            {"pass": 10001},
            {"pass": 10000, "unknown_records": 1},
            {"pass": 1, "id": 2},
            {"ambiguous_record": 1},
            {"pass": 1, "run_status": "anything"},
            {"pass": 1, "duplicate_extra_records": 1},
            {
                "pass": 1,
                "duplicate_identities": 1,
                "duplicate_extra_records": 1,
                "unknown_records": 1,
            },
        ]:
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                fixtures(counts)
