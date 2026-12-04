#!/usr/bin/env python3
"""CI guard: every ADR owns exactly one number, and that number agrees everywhere.

Rules: core ADR-003, ADR Numbering and Registry (default path
docs/adr/dev-process/003-adr-numbering-and-registry.md; if your install remapped the
core ADRs, docs/adr/REGISTRY.md gives the real folder).

Why this exists: an ADR-creation command that picks "the next number" by listing
the local branch's docs/adr/ folder cannot see numbers claimed on other branches.
On parallel branches, developers each see the same highest number and each take
the next one, and nothing catches it until the colliding ADRs are widely cited.
This script is the backstop.

Wire it into CI as its OWN job, not gated behind a "skip docs-only changes"
filter: a PR that adds only a colliding ADR changes nothing else, so a
docs-gated check would never fire on the exact case it exists to catch.
See scripts/ci-adr-numbering.yml.

Checks:
  1. Every .md file under the ADR dir (except README.md and REGISTRY.md) is
     named NNN-slug.md
  2. Every ADR has YAML frontmatter with an `id:` key, and a `status:` of
     Proposed, Accepted, Deprecated, or Superseded (optionally "Superseded (by NNN)").
     `Starter` is a kit-only status and fails with its own message.
  3. The id declared in the doc matches the filename prefix, written with
     three digits (`id: 042`, never `id: 42`)
  4. No two ADRs claim the same number
  5. Registry <-> disk, both directions (when docs/adr/REGISTRY.md exists):
     - every ADR on disk has a registry row
     - every registry row not marked RESERVED has a file on disk
     - no ADR takes a number the registry marks RESERVED
     - the registry's folder column matches the file's folder
     - no number has more than one registry row

Registry rows are Markdown table lines of exactly four columns whose first cell
is a three-digit number:  | 042 | data-pipeline | Title | Accepted |
A status starting with RESERVED marks a reservation.

Exit codes:
  0  every ADR is uniquely and consistently numbered
  1  one or more violations (each printed with its file path)

Usage:
  python3 scripts/check_adr_numbering.py
  python3 scripts/check_adr_numbering.py --adr-dir path/to/adr

Dependency-free: Python 3.8+ standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ADR_DIR = REPO_ROOT / "docs" / "adr"

# Files in the ADR dir that are not ADRs.
NON_ADR_FILENAMES = {"README.md", "REGISTRY.md"}

# `042-appointment-reminders.md` -> ("042", "appointment-reminders")
FILENAME_RE = re.compile(r"^(\d{3})-(.+)\.md$")

# YAML frontmatter `id: 042`. Three digits are REQUIRED: tooling that keys on the
# id (for example a docs-generation metadata file mapping id -> content hash)
# does raw string lookups, so "42" and "042" are different keys even though they
# compare equal as numbers. A trailing `# comment` is tolerated so the check
# reports the real problem instead of "no id".
FRONTMATTER_ID_RE = re.compile(
    r"^id:\s*['\"]?(\d+)['\"]?\s*(?:#.*)?$", re.MULTILINE
)

# YAML frontmatter `status: Accepted`. Allowed values are core ADR-003's list.
# The registry may also mark a row RESERVED; that is a registry status only.
FRONTMATTER_STATUS_RE = re.compile(
    r"^status:[ \t]*['\"]?([^'\"#\n]*?)['\"]?[ \t]*(?:#.*)?$", re.MULTILINE
)
ALLOWED_STATUSES = ("Proposed", "Accepted", "Deprecated", "Superseded")


def _status_error(status: Optional[str]) -> Optional[str]:
    """Return an error message for a bad frontmatter status, or None if valid."""
    if status is None or not status.strip():
        return (
            "frontmatter has no `status:`. Use one of "
            + ", ".join(ALLOWED_STATUSES) + "."
        )
    first = status.strip().split()[0].split("(")[0].strip().lower()
    if first == "starter":
        return (
            "`status: Starter` found: starter ADRs must be customized and set "
            "to Proposed before landing in docs/adr/."
        )
    if first not in {s.lower() for s in ALLOWED_STATUSES}:
        return (
            f"`status: {status.strip()}` is not allowed. Use one of "
            + ", ".join(ALLOWED_STATUSES)
            + " (RESERVED is a registry status, not an ADR status)."
        )
    return None


# Fallback identity for ADRs written without frontmatter: `# ADR-042: Title`.
# Used only to give a better error message; frontmatter is still required.
H1_ID_RE = re.compile(r"^#\s+ADR-(\d{1,3})\b", re.MULTILINE)

# Registry table rows: `| 042 | data-pipeline | Title | Status |`
REGISTRY_ROW_RE = re.compile(
    r"^\|\s*(\d{3})\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|\s*$",
    re.MULTILINE,
)

# Folder cells meaning "no folder yet" (typical for a reservation).
EMPTY_FOLDER_CELLS = {"", "-", "--", "—", "n/a", "N/A"}


def _display(path: Path) -> str:
    """Repo-relative path when possible, absolute otherwise.

    --adr-dir may point outside the repo (a temp copy, another worktree), and
    Path.relative_to raises rather than falling back, so guard it here.
    """
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def _frontmatter(text: str) -> Optional[str]:
    """Return the YAML frontmatter block, or None if the file has none.

    Bounded to the opening fence: a file that starts with `---` and has a
    Markdown horizontal rule 200 lines down is NOT frontmatter.
    """
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return "\n".join(lines[1:i])
    return None  # unterminated fence


def _declared_id(text: str) -> Tuple[Optional[str], str, Optional[str]]:
    """Return (id zero-padded to 3, source, raw digits as written).

    The id is read ONLY from inside the frontmatter fence when one exists, so a
    YAML example in the body (`id: 007` inside a code block) cannot override
    the document's real identity.
    """
    block = _frontmatter(text)
    if block is not None:
        match = FRONTMATTER_ID_RE.search(block)
        if match:
            return match.group(1).zfill(3), "frontmatter", match.group(1)
    match = H1_ID_RE.search(text)
    if match:
        return match.group(1).zfill(3), "h1", match.group(1)
    return None, "none", None


def _registry_rows(adr_dir: Path) -> Dict[str, Tuple[str, str, str]]:
    """Parse REGISTRY.md into {number: (folder, title, status)}.

    An absent registry is not an error; the other checks still run.
    """
    registry = adr_dir / "REGISTRY.md"
    if not registry.is_file():
        return {}
    text = registry.read_text(encoding="utf-8")
    return {
        m.group(1): (m.group(2), m.group(3), m.group(4))
        for m in REGISTRY_ROW_RE.finditer(text)
    }


def _registry_duplicates(adr_dir: Path) -> Dict[str, int]:
    """Return {number: row count} for numbers with more than one registry row.

    _registry_rows keeps only the last row per number, so a duplicate would
    otherwise vanish silently.
    """
    registry = adr_dir / "REGISTRY.md"
    if not registry.is_file():
        return {}
    counts: Dict[str, int] = defaultdict(int)
    for m in REGISTRY_ROW_RE.finditer(registry.read_text(encoding="utf-8")):
        counts[m.group(1)] += 1
    return {number: n for number, n in counts.items() if n > 1}


def _is_reserved(status: str) -> bool:
    return status.strip().upper().startswith("RESERVED")


def check_numbering(adr_dir: Path) -> List[str]:
    """Return a list of human-readable violations. Empty list means clean."""
    errors: List[str] = []
    claimed: Dict[str, List[Path]] = defaultdict(list)

    if not adr_dir.is_dir():
        return [f"ADR directory {adr_dir} does not exist. Is --adr-dir correct?"]

    all_md = sorted(adr_dir.rglob("*.md"))
    adr_files = [p for p in all_md if FILENAME_RE.match(p.name)]
    if not adr_files:
        return [f"No ADR files (NNN-slug.md) found under {adr_dir}. Is the path correct?"]

    # 1. Surface non-conforming filenames rather than silently ignoring them.
    for path in all_md:
        if path.name in NON_ADR_FILENAMES:
            continue
        if not FILENAME_RE.match(path.name):
            errors.append(
                f"{_display(path)}: filename does not match NNN-slug.md. "
                f"Every ADR must be numbered (claim a number in REGISTRY.md)."
            )

    for path in adr_files:
        rel = _display(path)
        file_id = FILENAME_RE.match(path.name).group(1)
        text = path.read_text(encoding="utf-8")
        doc_id, source, raw = _declared_id(text)

        # 2. Frontmatter must exist AND carry `id:`.
        block = _frontmatter(text)
        if block is None or not FRONTMATTER_ID_RE.search(block):
            detail = (
                "no YAML frontmatter (or an unterminated `---` fence)"
                if block is None
                else "a `---` block with no `id:` key in it"
            )
            errors.append(
                f"{rel}: {detail}. Tooling that keys on `id:` skips this file "
                f"silently. Add a `---` block with at least `id: {file_id}`, "
                f"`title:`, `status:`, `date:`."
            )

        # 2b. Frontmatter status must be one of the allowed values.
        if block is not None:
            status_match = FRONTMATTER_STATUS_RE.search(block)
            problem = _status_error(status_match.group(1) if status_match else None)
            if problem:
                errors.append(f"{rel}: {problem}")

        # 3. Declared id must match the filename, with three digits.
        if doc_id is None:
            errors.append(
                f"{rel}: declares no ADR number. Add `id: {file_id}` to the "
                f"frontmatter."
            )
        elif doc_id != file_id:
            errors.append(
                f"{rel}: filename says {file_id} but the document declares "
                f"{doc_id} (via {source}). These must agree."
            )
        elif source == "frontmatter" and raw != file_id:
            errors.append(
                f"{rel}: `id: {raw}` must be written with three digits as "
                f"`id: {file_id}`. Tooling looks the id up as a string, so "
                f"'{raw}' and '{file_id}' are different keys."
            )

        claimed[file_id].append(path)

    # 4. No duplicates.
    for number, paths in sorted(claimed.items()):
        if len(paths) > 1:
            listed = "\n      ".join(_display(p) for p in sorted(paths))
            errors.append(
                f"ADR-{number} is claimed by {len(paths)} documents:\n"
                f"      {listed}\n"
                f"      The document with more inbound references keeps the number;\n"
                f"      renumber the others and record it (core ADR-003)."
            )

    # 5. Registry <-> disk, both directions. Without this block "a number is
    # claimed when the registry row lands" is convention only: a new ADR with no
    # registry edit would pass, and a stale row left by a rename would keep the
    # registry lying while CI printed OK.
    for number, count in sorted(_registry_duplicates(adr_dir).items()):
        errors.append(
            f"ADR-{number} has {count} rows in REGISTRY.md. Each number owns "
            f"exactly one row;\n"
            f"      delete the extra rows, or renumber the ADR they describe "
            f"(core ADR-003)."
        )

    rows = _registry_rows(adr_dir)
    if rows:
        for number in sorted(claimed):
            if number not in rows:
                errors.append(
                    f"ADR-{number} exists on disk but has NO row in "
                    f"REGISTRY.md ({_display(claimed[number][0])}).\n"
                    f"      A number is claimed when the registry row lands. "
                    f"Add the row in the same commit as the ADR."
                )
                continue
            folder, _title, status = rows[number]
            if _is_reserved(status):
                taken = ", ".join(_display(p) for p in claimed[number])
                errors.append(
                    f"ADR-{number} is RESERVED in REGISTRY.md but is claimed "
                    f"on disk by {taken}.\n"
                    f"      Take a different number, or replace the reservation "
                    f"row with this ADR's row if the reservation is yours."
                )
            actual = claimed[number][0].parent.name
            if folder not in EMPTY_FOLDER_CELLS and folder != actual:
                errors.append(
                    f"ADR-{number}: registry says folder `{folder}`, but the "
                    f"file is in `{actual}` ({_display(claimed[number][0])})."
                )

        for number in sorted(rows):
            _folder, title, status = rows[number]
            if number not in claimed and not _is_reserved(status):
                errors.append(
                    f"ADR-{number} has a row in REGISTRY.md (`{title}`) but NO "
                    f"file on disk.\n"
                    f"      Either the ADR was renamed or deleted and the row is "
                    f"stale, or the number should be marked RESERVED."
                )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check that every ADR is uniquely and consistently numbered."
    )
    parser.add_argument(
        "--adr-dir",
        type=Path,
        default=DEFAULT_ADR_DIR,
        help="Directory containing the ADR library and REGISTRY.md (default: docs/adr)",
    )
    args = parser.parse_args()
    adr_dir = args.adr_dir.resolve()

    errors = check_numbering(adr_dir)
    if errors:
        print("ADR numbering check FAILED:\n", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        print(
            f"\n{len(errors)} violation(s). See docs/adr/REGISTRY.md for the "
            f"number registry and reservation process (core ADR-003).",
            file=sys.stderr,
        )
        return 1

    count = sum(1 for p in adr_dir.rglob("*.md") if FILENAME_RE.match(p.name))
    print(f"ADR numbering OK: {count} ADRs, all uniquely and consistently numbered.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
