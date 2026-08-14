from __future__ import annotations

from scripts.build_publication_bundle import (
    ARCHIVE_PREFIX,
    archive_extension,
    validate_archive_members,
)


def test_publication_bundle_rules_keep_expected_project_only_content() -> None:
    members = (
        f"{ARCHIVE_PREFIX}.github/workflows/quality.yml",
        f"{ARCHIVE_PREFIX}README.md",
        f"{ARCHIVE_PREFIX}app/main.py",
        f"{ARCHIVE_PREFIX}pyproject.toml",
    )

    assert archive_extension("zip") == ".zip"
    assert archive_extension("tar.gz") == ".tar.gz"
    assert validate_archive_members(members) == ()
    assert validate_archive_members((*members, f"{ARCHIVE_PREFIX}AGENTS.md")) == (
        f"forbidden archive member present: `{ARCHIVE_PREFIX}AGENTS.md`",
    )
