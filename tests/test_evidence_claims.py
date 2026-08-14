from __future__ import annotations

import pytest

from scripts.check_evidence_claims import (
    DEMO_INSTALL_COMMAND,
    FULL_GATE_INSTALL_COMMAND,
    EvidenceCounts,
    compare_evidence_counts,
    compare_readme_repro_commands,
    parse_readme_claims,
)


def test_parse_readme_claims_reads_evaluator_summary() -> None:
    claims = parse_readme_claims(
        "94 automated tests, 10 deterministic cases, 8 handled-error scenarios."
    )

    assert claims == EvidenceCounts(
        automated_tests=94,
        deterministic_cases=10,
        handled_error_scenarios=8,
    )


def test_parse_readme_claims_requires_machine_checkable_format() -> None:
    with pytest.raises(ValueError, match="README evidence summary"):
        parse_readme_claims("Many automated checks support the project.")


def test_compare_evidence_counts_accepts_matching_values() -> None:
    counts = EvidenceCounts(automated_tests=94, deterministic_cases=10, handled_error_scenarios=8)

    assert compare_evidence_counts(counts, counts) == ()


def test_compare_evidence_counts_reports_each_drifted_value() -> None:
    differences = compare_evidence_counts(
        EvidenceCounts(automated_tests=82, deterministic_cases=8, handled_error_scenarios=7),
        EvidenceCounts(automated_tests=94, deterministic_cases=10, handled_error_scenarios=8),
    )

    assert differences == (
        "automated tests: README=82, executable=94",
        "deterministic cases: README=8, executable=10",
        "handled-error scenarios: README=7, executable=8",
    )


def test_compare_readme_repro_commands_accepts_both_install_paths() -> None:
    readme = (
        f"Install demo mode with `{DEMO_INSTALL_COMMAND}`.\n"
        f"Run the full gate with `{FULL_GATE_INSTALL_COMMAND}`."
    )

    assert compare_readme_repro_commands(readme) == ()


def test_compare_readme_repro_commands_reports_missing_paths() -> None:
    differences = compare_readme_repro_commands("Install with python -m pip install -e '.[dev]'.")

    assert differences == (
        f"README is missing the full validation install command `{FULL_GATE_INSTALL_COMMAND}`.",
    )
