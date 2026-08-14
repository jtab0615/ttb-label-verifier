from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.synthetic_cases import synthetic_cases  # noqa: E402
from scripts.run_error_matrix import error_scenarios  # noqa: E402

README_CLAIM_PATTERN = re.compile(
    r"(?P<tests>\d+) automated tests, "
    r"(?P<cases>\d+) deterministic cases, "
    r"(?P<errors>\d+) handled-error scenarios"
)
PYTEST_COLLECTION_PATTERN = re.compile(r"(?P<count>\d+) tests? collected")
DEMO_INSTALL_COMMAND = "python -m pip install -e '.[dev]'"
FULL_GATE_INSTALL_COMMAND = "python -m pip install -e '.[azure,dev]'"


@dataclass(frozen=True, slots=True)
class EvidenceCounts:
    automated_tests: int
    deterministic_cases: int
    handled_error_scenarios: int


def parse_readme_claims(readme_text: str) -> EvidenceCounts:
    match = README_CLAIM_PATTERN.search(readme_text)
    if match is None:
        raise ValueError(
            "README evidence summary must state '<n> automated tests, "
            "<n> deterministic cases, <n> handled-error scenarios'."
        )
    return EvidenceCounts(
        automated_tests=int(match.group("tests")),
        deterministic_cases=int(match.group("cases")),
        handled_error_scenarios=int(match.group("errors")),
    )


def collect_test_count() -> int:
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    collection_output = f"{completed.stdout}\n{completed.stderr}"
    if completed.returncode != 0:
        raise RuntimeError(
            "Pytest collection failed while checking the evaluator-facing evidence claim.\n"
            f"{collection_output.strip()}"
        )
    matches = tuple(PYTEST_COLLECTION_PATTERN.finditer(collection_output))
    if not matches:
        raise RuntimeError("Could not determine the automated test count from pytest collection.")
    return int(matches[-1].group("count"))


def executable_evidence_counts() -> EvidenceCounts:
    return EvidenceCounts(
        automated_tests=collect_test_count(),
        deterministic_cases=len(synthetic_cases()),
        handled_error_scenarios=len(error_scenarios()),
    )


def compare_evidence_counts(
    claimed: EvidenceCounts,
    actual: EvidenceCounts,
) -> tuple[str, ...]:
    differences: list[str] = []
    labels = {
        "automated_tests": "automated tests",
        "deterministic_cases": "deterministic cases",
        "handled_error_scenarios": "handled-error scenarios",
    }
    for field_name, label in labels.items():
        claimed_value = getattr(claimed, field_name)
        actual_value = getattr(actual, field_name)
        if claimed_value != actual_value:
            differences.append(f"{label}: README={claimed_value}, executable={actual_value}")
    return tuple(differences)


def compare_readme_repro_commands(readme_text: str) -> tuple[str, ...]:
    differences: list[str] = []
    if DEMO_INSTALL_COMMAND not in readme_text:
        differences.append(
            f"README is missing the demo-mode install command `{DEMO_INSTALL_COMMAND}`."
        )
    if FULL_GATE_INSTALL_COMMAND not in readme_text:
        differences.append(
            f"README is missing the full validation install command `{FULL_GATE_INSTALL_COMMAND}`."
        )
    return tuple(differences)


def main() -> int:
    try:
        readme_text = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
        claimed = parse_readme_claims(readme_text)
        actual = executable_evidence_counts()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"[FAIL] Evidence-claim check could not run: {exc}", file=sys.stderr)
        return 1

    differences = compare_evidence_counts(claimed, actual) + compare_readme_repro_commands(
        readme_text
    )
    if differences:
        print("[FAIL] README evidence claims or reproducibility instructions drifted:")
        for difference in differences:
            print(f"- {difference}")
        return 1

    print(
        "[PASS] README evidence claims and reproducibility instructions match "
        "the executable project: "
        f"tests={actual.automated_tests}, "
        f"deterministic_cases={actual.deterministic_cases}, "
        f"handled_error_scenarios={actual.handled_error_scenarios}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
