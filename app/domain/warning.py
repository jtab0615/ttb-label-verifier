from __future__ import annotations

from .models import CheckStatus, FieldResult, WarningEvidence
from .normalization import collapse_whitespace

CANONICAL_GOVERNMENT_WARNING = (
    "GOVERNMENT WARNING: (1) According to the Surgeon General, women should not drink "
    "alcoholic beverages during pregnancy because of the risk of birth defects. "
    "(2) Consumption of alcoholic beverages impairs your ability to drive a car or "
    "operate machinery, and may cause health problems."
)


def evaluate_warning(evidence: WarningEvidence | None) -> tuple[FieldResult, ...]:
    if evidence is not None and not evidence.analysis_available:
        return (
            FieldResult(
                key="warning_text",
                label="Government warning text",
                status=CheckStatus.REVIEW,
                expected=CANONICAL_GOVERNMENT_WARNING,
                found="Extraction service unavailable",
                explanation="The warning could not be read; inspect the label manually.",
            ),
            FieldResult(
                key="warning_format",
                label="Government warning format",
                status=CheckStatus.REVIEW,
                expected="Uppercase bold heading; non-bold body; continuous and separate paragraph",
                found="Formatting analysis unavailable",
                explanation=(
                    "Formatting evidence could not be produced; inspect the label manually."
                ),
            ),
            _type_size_result(),
        )
    if evidence is None or not evidence.text:
        return (
            FieldResult(
                key="warning_text",
                label="Government warning text",
                status=CheckStatus.MISMATCH,
                expected=CANONICAL_GOVERNMENT_WARNING,
                found="Not found",
                explanation="The mandatory government warning was not found in the label evidence.",
            ),
            _type_size_result(),
        )

    candidate = collapse_whitespace(evidence.text)
    text_matches = candidate == CANONICAL_GOVERNMENT_WARNING
    text_result = FieldResult(
        key="warning_text",
        label="Government warning text",
        status=CheckStatus.MATCH if text_matches else CheckStatus.MISMATCH,
        expected=CANONICAL_GOVERNMENT_WARNING,
        found=candidate,
        explanation=(
            "The wording, capitalization, numbering, and punctuation match 27 CFR 16.21."
            if text_matches
            else "The wording, capitalization, numbering, or punctuation differs from 27 CFR 16.21."
        ),
    )

    format_checks = {
        "The heading must read GOVERNMENT WARNING in uppercase": (
            evidence.header_text == "GOVERNMENT WARNING"
            if evidence.header_text is not None
            else None
        ),
        "The heading must be bold": evidence.header_bold,
        "The remainder must not be bold": (
            not evidence.body_bold if evidence.body_bold is not None else None
        ),
        "The warning must be a continuous paragraph": evidence.continuous_paragraph,
        "The warning must be separate from other information": evidence.separate_from_other_text,
    }
    failed = [message for message, outcome in format_checks.items() if outcome is False]
    unknown = [message for message, outcome in format_checks.items() if outcome is None]

    if failed:
        format_status = CheckStatus.MISMATCH
        format_explanation = "; ".join(failed) + "."
    elif unknown or evidence.confidence is None or evidence.confidence < 0.75:
        format_status = CheckStatus.REVIEW
        format_explanation = (
            "Formatting evidence is incomplete or low confidence; confirm capitalization, "
            "bolding, paragraph continuity, and separation manually."
        )
    else:
        format_status = CheckStatus.MATCH
        format_explanation = "The supported capitalization, bolding, and layout checks match."

    format_result = FieldResult(
        key="warning_format",
        label="Government warning format",
        status=format_status,
        expected="Uppercase bold heading; non-bold body; continuous and separate paragraph",
        found=_format_evidence_summary(evidence),
        explanation=format_explanation,
    )
    return text_result, format_result, _type_size_result()


def _format_evidence_summary(evidence: WarningEvidence) -> str:
    def answer(value: bool | None) -> str:
        if value is None:
            return "unknown"
        return "yes" if value else "no"

    return (
        f"Heading: {evidence.header_text or 'unknown'}; "
        f"heading bold: {answer(evidence.header_bold)}; "
        f"body bold: {answer(evidence.body_bold)}; "
        f"continuous: {answer(evidence.continuous_paragraph)}; "
        f"separate: {answer(evidence.separate_from_other_text)}"
    )


def _type_size_result() -> FieldResult:
    return FieldResult(
        key="warning_type_size",
        label="Government warning physical type size",
        status=CheckStatus.NOT_ASSESSED,
        expected="Minimum physical type size and permitted character density for the container",
        found="No reliable physical scale was supplied",
        explanation=(
            "An ordinary image does not establish physical millimeters or characters per inch. "
            "Confirm this requirement manually."
        ),
    )
