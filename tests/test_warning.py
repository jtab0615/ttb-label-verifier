from dataclasses import replace

from app.domain.models import CheckStatus, WarningEvidence
from app.domain.warning import CANONICAL_GOVERNMENT_WARNING, evaluate_warning


def compliant_warning() -> WarningEvidence:
    return WarningEvidence(
        text=CANONICAL_GOVERNMENT_WARNING,
        header_text="GOVERNMENT WARNING",
        header_bold=True,
        body_bold=False,
        continuous_paragraph=True,
        separate_from_other_text=True,
        confidence=0.99,
    )


def result_by_key(evidence: WarningEvidence, key: str):
    return next(result for result in evaluate_warning(evidence) if result.key == key)


def test_exact_warning_text_and_format_match() -> None:
    evidence = compliant_warning()
    assert result_by_key(evidence, "warning_text").status is CheckStatus.MATCH
    assert result_by_key(evidence, "warning_format").status is CheckStatus.MATCH
    assert result_by_key(evidence, "warning_type_size").status is CheckStatus.NOT_ASSESSED


def test_layout_line_breaks_do_not_change_exact_text_result() -> None:
    evidence = replace(compliant_warning(), text=CANONICAL_GOVERNMENT_WARNING.replace(" ", "\n"))
    assert result_by_key(evidence, "warning_text").status is CheckStatus.MATCH


def test_title_case_heading_is_a_format_mismatch() -> None:
    evidence = replace(compliant_warning(), header_text="Government Warning")
    assert result_by_key(evidence, "warning_format").status is CheckStatus.MISMATCH


def test_punctuation_mutation_is_a_text_mismatch() -> None:
    evidence = replace(
        compliant_warning(),
        text=CANONICAL_GOVERNMENT_WARNING.replace("machinery,", "machinery"),
    )
    assert result_by_key(evidence, "warning_text").status is CheckStatus.MISMATCH


def test_unknown_bold_evidence_requires_review() -> None:
    evidence = replace(compliant_warning(), header_bold=None)
    assert result_by_key(evidence, "warning_format").status is CheckStatus.REVIEW


def test_body_bold_is_a_format_mismatch() -> None:
    evidence = replace(compliant_warning(), body_bold=True)
    assert result_by_key(evidence, "warning_format").status is CheckStatus.MISMATCH
