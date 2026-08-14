from __future__ import annotations

import argparse
import subprocess
import tarfile
import zipfile
from collections.abc import Iterable
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parents[1]
PROJECT_TREE = "projects/ttb-label-verifier"
ARCHIVE_PREFIX = "ttb-label-verifier/"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "build" / "publication"
REQUIRED_ARCHIVE_MEMBERS = (
    ".github/workflows/quality.yml",
    "README.md",
    "app/main.py",
    "pyproject.toml",
)
FORBIDDEN_ARCHIVE_MEMBERS = (
    "AGENTS.md",
    "workspace.project.json",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Build a project-only publication bundle from exact tracked Git content. "
            "The archive keeps standalone CI and excludes internal workspace metadata "
            "via export-ignore rules."
        )
    )
    parser.add_argument(
        "--format",
        choices=("zip", "tar.gz"),
        default="zip",
        help="Archive format to emit. Default: zip.",
    )
    parser.add_argument(
        "--ref",
        default="HEAD",
        help="Git ref or commit to archive. Default: HEAD.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Exact output path. Default: build/publication/ttb-label-verifier-<sha>.<ext>.",
    )
    return parser.parse_args()


def archive_extension(archive_format: str) -> str:
    return ".zip" if archive_format == "zip" else ".tar.gz"


def git_output(*args: str) -> str:
    completed = subprocess.run(
        ["git", *args],
        cwd=WORKSPACE_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "Git command failed.")
    return completed.stdout.strip()


def short_ref(ref: str) -> str:
    return git_output("rev-parse", "--short", ref)


def default_output_path(ref: str, archive_format: str) -> Path:
    return DEFAULT_OUTPUT_DIR / (
        f"ttb-label-verifier-{short_ref(ref)}{archive_extension(archive_format)}"
    )


def archive_members(output_path: Path, archive_format: str) -> tuple[str, ...]:
    if archive_format == "zip":
        with zipfile.ZipFile(output_path) as archive:
            return tuple(archive.namelist())
    with tarfile.open(output_path, "r:gz") as archive:
        return tuple(member.name for member in archive.getmembers())


def validate_archive_members(
    members: Iterable[str],
    prefix: str = ARCHIVE_PREFIX,
) -> tuple[str, ...]:
    member_set = set(members)
    differences: list[str] = []

    for relative_path in REQUIRED_ARCHIVE_MEMBERS:
        required_member = f"{prefix}{relative_path}"
        if required_member not in member_set:
            differences.append(f"missing required archive member `{required_member}`")

    for relative_path in FORBIDDEN_ARCHIVE_MEMBERS:
        forbidden_member = f"{prefix}{relative_path}"
        if forbidden_member in member_set:
            differences.append(f"forbidden archive member present: `{forbidden_member}`")

    return tuple(differences)


def build_archive(output_path: Path, ref: str, archive_format: str) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tree_ref = f"{ref}:{PROJECT_TREE}"
    completed = subprocess.run(
        [
            "git",
            "archive",
            f"--format={archive_format}",
            f"--prefix={ARCHIVE_PREFIX}",
            f"--output={output_path}",
            tree_ref,
        ],
        cwd=WORKSPACE_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "git archive failed.")


def main() -> int:
    args = parse_args()
    output_path = args.output or default_output_path(args.ref, args.format)

    try:
        build_archive(output_path, ref=args.ref, archive_format=args.format)
        members = archive_members(output_path, archive_format=args.format)
        differences = validate_archive_members(members)
    except (OSError, RuntimeError, tarfile.TarError, zipfile.BadZipFile) as exc:
        print(f"[FAIL] Could not build publication bundle: {exc}")
        return 1

    if differences:
        print("[FAIL] Publication bundle content drifted:")
        for difference in differences:
            print(f"- {difference}")
        return 1

    print(f"[PASS] Publication bundle ready: {output_path}")
    print(f"        Git ref: {args.ref}")
    print(f"        Archive members checked: {len(members)}")
    print("        Includes standalone CI and excludes AGENTS/workspace metadata.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
