from __future__ import annotations

from collections.abc import Callable

from .models import (
    ApplicationData,
    CheckStatus,
    ExtractedLabel,
    FieldResult,
    VerificationReport,
)
from .normalization import (
    normalize_address,
    normalize_country_of_origin,
    normalize_human_text,
    parse_abv,
    parse_volume_ml,
    similarity,
)
from .warning import evaluate_warning

_REVIEW_CONFIDENCE = 0.75


def verify_application(
    application: ApplicationData,
    extracted: ExtractedLabel,
    *,
    elapsed_ms: int | None = None,
) -> VerificationReport:
    confidence = extracted.confidence
    results: list[FieldResult] = [
        _compare_text(
            "brand_name",
            "Brand name",
            application.brand_name,
            extracted.brand_name,
            confidence,
        ),
        _compare_text(
            "class_type",
            "Class/type",
            application.class_type,
            extracted.class_type,
            confidence,
        ),
        _compare_quantity(
            "alcohol_content",
            "Alcohol content",
            application.alcohol_content,
            extracted.alcohol_content,
            parse_abv,
            tolerance=0.05,
            confidence=confidence,
        ),
        _compare_quantity(
            "net_contents",
            "Net contents",
            application.net_contents,
            extracted.net_contents,
            parse_volume_ml,
            tolerance=0.6,
            confidence=confidence,
        ),
    ]

    core_operator_fields = (
        (
            "producer_name",
            "Producer or bottler",
            application.producer_name,
            extracted.producer_name,
        ),
        (
            "producer_address",
            "Producer address",
            application.producer_address,
            extracted.producer_address,
        ),
    )
    results.extend(
        (
            _compare_text(
                key,
                label,
                expected,
                found,
                confidence,
                normalizer=(
                    normalize_address if key == "producer_address" else normalize_human_text
                ),
            )
            if expected.strip()
            else _missing_application_field(key, label, found)
        )
        for key, label, expected, found in core_operator_fields
    )
    if application.country_of_origin.strip():
        results.append(
            _compare_text(
                "country_of_origin",
                "Country of origin",
                application.country_of_origin,
                extracted.country_of_origin,
                confidence,
                normalizer=normalize_country_of_origin,
            )
        )
    results.extend(evaluate_warning(extracted.warning))

    overall = _overall_status(results)
    return VerificationReport(
        overall_status=overall,
        results=tuple(results),
        elapsed_ms=elapsed_ms,
        extraction_source=extracted.source,
        service_timings_ms=extracted.service_timings_ms,
    )


def _compare_text(
    key: str,
    label: str,
    expected: str,
    found: str | None,
    confidence: float | None,
    *,
    normalizer: Callable[[str], str] = normalize_human_text,
) -> FieldResult:
    display_found = found.strip() if found and found.strip() else "Not found"
    if not found or not found.strip():
        status = CheckStatus.REVIEW if _is_low_confidence(confidence) else CheckStatus.MISMATCH
        explanation = (
            "The extraction was uncertain; inspect this field manually."
            if status is CheckStatus.REVIEW
            else "The expected field was not found on the label."
        )
        return FieldResult(key, label, status, expected, display_found, explanation)

    exact_human_match = normalizer(expected) == normalizer(found)
    if _is_low_confidence(confidence):
        return FieldResult(
            key,
            label,
            CheckStatus.REVIEW,
            expected,
            display_found,
            "The text is low confidence, so a person should confirm it even if it appears similar.",
        )
    if exact_human_match:
        explanation = (
            "The values match after approved address abbreviation normalization."
            if normalizer is normalize_address
            else "The country names match after normalizing a standard origin phrase."
            if normalizer is normalize_country_of_origin
            else "The values match after case, spacing, and ordinary punctuation normalization."
        )
        return FieldResult(
            key,
            label,
            CheckStatus.MATCH,
            expected,
            display_found,
            explanation,
        )
    if similarity(expected, found) >= 0.88:
        return FieldResult(
            key,
            label,
            CheckStatus.REVIEW,
            expected,
            display_found,
            "The values are very similar but not equivalent under the approved "
            "normalization rules.",
        )
    return FieldResult(
        key,
        label,
        CheckStatus.MISMATCH,
        expected,
        display_found,
        "The label value differs from the application value.",
    )


def _missing_application_field(key: str, label: str, found: str | None) -> FieldResult:
    display_found = found.strip() if found and found.strip() else "Not found"
    return FieldResult(
        key,
        label,
        CheckStatus.REVIEW,
        "Not supplied in the application",
        display_found,
        "A core application value is missing, so a person must complete or confirm this check.",
    )


def _compare_quantity(
    key: str,
    label: str,
    expected: str,
    found: str | None,
    parser: Callable[[str | None], float | None],
    *,
    tolerance: float,
    confidence: float | None,
) -> FieldResult:
    display_found = found.strip() if found and found.strip() else "Not found"
    expected_value = parser(expected)
    found_value = parser(found)
    if _is_low_confidence(confidence):
        return FieldResult(
            key,
            label,
            CheckStatus.REVIEW,
            expected,
            display_found,
            "The quantity was read with low confidence and needs manual confirmation.",
        )
    if expected_value is None:
        return FieldResult(
            key,
            label,
            CheckStatus.REVIEW,
            expected,
            display_found,
            "The application value could not be parsed as a supported quantity.",
        )
    if found_value is None:
        return FieldResult(
            key,
            label,
            CheckStatus.MISMATCH,
            expected,
            display_found,
            "A comparable quantity was not found on the label.",
        )
    if abs(expected_value - found_value) <= tolerance:
        return FieldResult(
            key,
            label,
            CheckStatus.MATCH,
            expected,
            display_found,
            "The quantities are numerically equivalent after unit normalization.",
        )
    return FieldResult(
        key,
        label,
        CheckStatus.MISMATCH,
        expected,
        display_found,
        "The numeric label value differs from the application value.",
    )


def _is_low_confidence(confidence: float | None) -> bool:
    return confidence is None or confidence < _REVIEW_CONFIDENCE


def _overall_status(results: list[FieldResult]) -> CheckStatus:
    statuses = {result.status for result in results}
    if CheckStatus.MISMATCH in statuses:
        return CheckStatus.MISMATCH
    if CheckStatus.REVIEW in statuses:
        return CheckStatus.REVIEW
    if CheckStatus.MATCH in statuses:
        return CheckStatus.MATCH
    return CheckStatus.NOT_ASSESSED
