"""Prepare merge dates for changelog entries added by a pull request."""

import json
import os
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path


UNRELEASED_HEADER = "## [Unreleased]"
DATE_PREFIX = re.compile(r"^- \[\d{4}-\d{2}-\d{2}\] ")
HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
INDIA_TIME = timezone(timedelta(hours=5, minutes=30))


def unreleased_line_numbers(text):
    lines = text.splitlines()
    headers = [i for i, line in enumerate(lines) if line == UNRELEASED_HEADER]
    if len(headers) != 1:
        raise ValueError("Changelog must contain exactly one [Unreleased] section.")
    start = headers[0] + 1
    end = next(
        (i for i in range(start, len(lines)) if lines[i].startswith("## ")),
        len(lines),
    )
    return {i + 1 for i in range(start, end)}


def added_line_numbers(patch, expected_additions, expected_deletions):
    added = []
    additions = deletions = 0
    new_line = None
    for line in patch.splitlines():
        match = HUNK_HEADER.match(line)
        if match:
            new_line = int(match.group(1))
        elif new_line is not None and line.startswith("+"):
            added.append((new_line, line[1:]))
            additions += 1
            new_line += 1
        elif new_line is not None and line.startswith("-"):
            deletions += 1
        elif new_line is not None and line.startswith(" "):
            new_line += 1
        elif new_line is not None and not line.startswith("\\"):
            raise ValueError("Unrecognized line in changelog diff.")
    if additions != expected_additions or deletions != expected_deletions:
        raise ValueError("Changelog diff is incomplete; refusing to guess which entries changed.")
    return added


def date_entries(current, head, patch, additions, deletions, merged_at):
    head_lines = head.splitlines()
    head_unreleased = unreleased_line_numbers(head)
    added = added_line_numbers(patch, additions, deletions)
    if any(
        number > len(head_lines) or head_lines[number - 1] != line
        for number, line in added
    ):
        raise ValueError("Changelog diff does not match the pull request head.")
    entries = [
        line
        for number, line in added
        if number in head_unreleased
        and line.startswith("- ")
        and not DATE_PREFIX.match(line)
    ]
    if not entries:
        return current
    if len(entries) != len(set(entries)):
        raise ValueError("The pull request added duplicate changelog entries.")

    timestamp = datetime.fromisoformat(merged_at.replace("Z", "+00:00"))
    if timestamp.tzinfo is None:
        raise ValueError("Merge timestamp must include a timezone.")
    merge_date = timestamp.astimezone(INDIA_TIME).date().isoformat()
    current_lines = current.splitlines(keepends=True)
    current_unreleased = unreleased_line_numbers(current)
    for entry in entries:
        dated_entry = f"- [{merge_date}] {entry[2:]}"
        positions = [
            i for i in current_unreleased
            if current_lines[i - 1].rstrip("\r\n") == entry
        ]
        already_dated = [
            i for i in current_unreleased
            if current_lines[i - 1].rstrip("\r\n") == dated_entry
        ]
        if not positions and len(already_dated) == 1:
            continue
        if len(positions) != 1 or already_dated:
            raise ValueError(f"Cannot uniquely match changelog entry: {entry}")
        index = positions[0] - 1
        line_ending = current_lines[index][len(entry):]
        current_lines[index] = dated_entry + line_ending
    return "".join(current_lines)


def main():
    number = int(os.environ["PR_NUMBER"])
    merged_at = os.environ["PR_MERGED_AT"]
    head_sha = os.environ["PR_HEAD_SHA"]
    pull_request = subprocess.run(
        ["gh", "api", f"repos/{{owner}}/{{repo}}/pulls/{number}"],
        check=True,
        capture_output=True,
        text=True,
    )
    pull_request_data = json.loads(pull_request.stdout)
    if pull_request_data["head"]["sha"] != head_sha:
        raise ValueError("The pull request head changed after the merge event.")
    if pull_request_data["changed_files"] > 3000:
        raise ValueError("The pull request exceeds the GitHub API's 3000-file limit.")
    result = subprocess.run(
        [
            "gh", "api", "--paginate", "--slurp",
            f"repos/{{owner}}/{{repo}}/pulls/{number}/files?per_page=100",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    pages = json.loads(result.stdout)
    files = [item for page in pages for item in page]
    matches = [item for item in files if item["filename"] == "CHANGELOG.md"]
    if not matches:
        print("No changelog changes in the merged PR; nothing to date.")
        return
    if len(matches) != 1 or "patch" not in matches[0]:
        raise ValueError("Changelog diff is unavailable; cannot safely date entries.")

    head = subprocess.run(
        ["git", "show", f"{head_sha}:CHANGELOG.md"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout
    path = Path("CHANGELOG.md")
    current = path.read_text(encoding="utf-8")
    change = matches[0]
    updated = date_entries(
        current, head, change["patch"], change["additions"], change["deletions"], merged_at
    )
    if updated != current:
        path.write_text(updated, encoding="utf-8", newline="")
        print(f"Prepared merge dates for PR #{number}.")
    else:
        print("No new undated changelog entries to date.")


if __name__ == "__main__":
    main()
