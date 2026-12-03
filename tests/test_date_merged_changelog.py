import sys
import json
import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import date_merged_changelog
from date_merged_changelog import date_entries


class DateMergedChangelogTests(unittest.TestCase):
    def setUp(self):
        self.head = (
            "# Release history\n\n"
            "## [Unreleased]\n\n"
            "- New feature\n"
            "- Old entry\n\n"
            "## [1.0.0] - 2026-01-01\n\n"
            "- Historical entry\n"
        )
        self.patch = (
            "@@ -2,5 +2,6 @@\n"
            " \n"
            " ## [Unreleased]\n"
            " \n"
            "+- New feature\n"
            " - Old entry\n"
            " \n"
        )

    def test_only_new_entry_uses_india_merge_date_and_is_idempotent(self):
        result = date_entries(
            self.head, self.head, self.patch, 1, 0, "2026-12-03T20:00:00Z"
        )
        self.assertIn("- [2026-12-04] New feature\n", result)
        self.assertIn("- Old entry\n", result)
        self.assertIn("- Historical entry\n", result)
        self.assertEqual(
            date_entries(result, self.head, self.patch, 1, 0, "2026-12-03T20:00:00Z"),
            result,
        )

    def test_changes_outside_unreleased_are_ignored(self):
        patch = (
            "@@ -8,3 +8,4 @@\n"
            " ## [1.0.0] - 2026-01-01\n"
            " \n"
            " - Historical entry\n"
            "+- Another historical entry\n"
        )
        head = self.head + "- Another historical entry\n"
        self.assertEqual(
            date_entries(head, head, patch, 1, 0, "2026-12-03T20:00:00Z"),
            head,
        )

    def test_incomplete_diff_and_ambiguous_entries_fail(self):
        with self.assertRaisesRegex(ValueError, "diff is incomplete"):
            date_entries(self.head, self.head, self.patch, 2, 0, "2026-12-03T20:00:00Z")
        ambiguous = self.head.replace("- New feature\n", "- New feature\n- New feature\n")
        with self.assertRaisesRegex(ValueError, "Cannot uniquely match"):
            date_entries(ambiguous, self.head, self.patch, 1, 0, "2026-12-03T20:00:00Z")

    def test_missing_entry_fails_instead_of_dating_a_different_entry(self):
        current = self.head.replace("- New feature\n", "- Renamed feature\n")
        with self.assertRaisesRegex(ValueError, "Cannot uniquely match"):
            date_entries(current, self.head, self.patch, 1, 0, "2026-12-03T20:00:00Z")

    def test_api_diff_and_head_produce_a_changelog_update(self):
        responses = [
            CompletedProcess(
                [], 0, stdout=json.dumps({"head": {"sha": "abc123"}, "changed_files": 1})
            ),
            CompletedProcess(
                [],
                0,
                stdout=json.dumps([[
                    {
                        "filename": "CHANGELOG.md",
                        "patch": self.patch,
                        "additions": 1,
                        "deletions": 0,
                    }
                ]]),
            ),
            CompletedProcess([], 0, stdout=self.head),
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            changelog = Path(temp_dir) / "CHANGELOG.md"
            changelog.write_text(self.head, encoding="utf-8")
            with (
                patch.dict(
                    "os.environ",
                    {
                        "PR_NUMBER": "42",
                        "PR_MERGED_AT": "2026-12-03T20:00:00Z",
                        "PR_HEAD_SHA": "abc123",
                    },
                ),
                patch.object(date_merged_changelog.subprocess, "run", side_effect=responses),
                patch.object(date_merged_changelog, "Path", return_value=changelog),
            ):
                date_merged_changelog.main()
            self.assertIn("- [2026-12-04] New feature\n", changelog.read_text(encoding="utf-8"))

    def test_diff_must_match_pull_request_head(self):
        with self.assertRaisesRegex(ValueError, "diff does not match"):
            date_entries(
                self.head,
                self.head,
                self.patch.replace("+- New feature", "+- Different entry"),
                1,
                0,
                "2026-12-03T20:00:00Z",
            )


if __name__ == "__main__":
    unittest.main()
