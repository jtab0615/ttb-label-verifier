from dataclasses import replace

from app.domain.models import CheckStatus
from app.domain.verification import verify_application
from app.services.extraction import synthetic_sample


def by_key(report, key: str):
    return next(result for result in report.results if result.key == key)


def test_synthetic_sample_matches_supported_checks() -> None:
    application, extracted = synthetic_sample()
    report = verify_application(application, extracted)
    assert report.overall_status is CheckStatus.MATCH
    assert by_key(report, "brand_name").status is CheckStatus.MATCH
    assert by_key(report, "producer_name").status is CheckStatus.MATCH
    assert by_key(report, "producer_address").status is CheckStatus.MATCH
    assert by_key(report, "alcohol_content").status is CheckStatus.MATCH
    assert by_key(report, "net_contents").status is CheckStatus.MATCH


def test_clear_field_difference_is_a_mismatch() -> None:
    application, extracted = synthetic_sample()
    report = verify_application(application, replace(extracted, brand_name="Another Brand"))
    assert report.overall_status is CheckStatus.MISMATCH
    assert by_key(report, "brand_name").status is CheckStatus.MISMATCH


def test_state_abbreviation_equivalence_does_not_apply_to_brand_names() -> None:
    application, extracted = synthetic_sample()
    report = verify_application(
        replace(application, brand_name="KY"),
        replace(extracted, brand_name="Kentucky"),
    )
    assert by_key(report, "brand_name").status is CheckStatus.MISMATCH


def test_small_unapproved_difference_requires_review() -> None:
    application, extracted = synthetic_sample()
    report = verify_application(application, replace(extracted, brand_name="Old Tom Distilerie"))
    assert by_key(report, "brand_name").status is CheckStatus.REVIEW


def test_low_confidence_never_auto_passes() -> None:
    application, extracted = synthetic_sample()
    report = verify_application(application, replace(extracted, confidence=0.4))
    assert report.overall_status is CheckStatus.REVIEW
    assert by_key(report, "brand_name").status is CheckStatus.REVIEW


def test_conflicting_abv_and_proof_is_a_mismatch() -> None:
    application, extracted = synthetic_sample()
    report = verify_application(
        application,
        replace(extracted, alcohol_content="45% Alc./Vol. (80 Proof)"),
    )
    assert by_key(report, "alcohol_content").status is CheckStatus.MISMATCH


def test_missing_core_operator_application_values_require_review() -> None:
    application, extracted = synthetic_sample()
    report = verify_application(
        replace(application, producer_name="", producer_address=""),
        extracted,
    )

    assert report.overall_status is CheckStatus.REVIEW
    assert by_key(report, "producer_name").status is CheckStatus.REVIEW
    assert by_key(report, "producer_address").status is CheckStatus.REVIEW
    assert by_key(report, "producer_name").expected == "Not supplied in the application"


def test_country_name_matches_standard_product_of_marking() -> None:
    application, extracted = synthetic_sample()
    report = verify_application(
        replace(application, country_of_origin="Canada"),
        replace(extracted, country_of_origin="PRODUCT OF CANADA"),
    )

    assert by_key(report, "country_of_origin").status is CheckStatus.MATCH


def test_service_timings_flow_into_the_report() -> None:
    application, extracted = synthetic_sample()
    report = verify_application(
        application,
        replace(
            extracted,
            service_timings_ms=(("document_intelligence", 1320), ("azure_openai", 2410)),
        ),
        elapsed_ms=3890,
    )
    assert report.elapsed_ms == 3890
    assert report.service_timings_ms == (
        ("document_intelligence", 1320),
        ("azure_openai", 2410),
    )
    assert [timing.label for timing in report.service_timings] == [
        "Azure AI Document Intelligence",
        "Azure OpenAI",
    ]
    assert report.has_partial_cloud_evidence is False


def test_single_provider_timing_marks_partial_cloud_evidence() -> None:
    application, extracted = synthetic_sample()
    report = verify_application(
        application,
        replace(
            extracted,
            source="Azure AI Document Intelligence",
            service_timings_ms=(("document_intelligence", 1320),),
        ),
    )

    assert report.has_partial_cloud_evidence is True
