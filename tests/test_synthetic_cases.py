from app.domain.models import CheckStatus
from app.domain.verification import verify_application
from app.services.extraction import synthetic_sample
from app.synthetic_cases import (
    default_synthetic_case,
    get_synthetic_case,
    live_smoke_cases,
    synthetic_cases,
)


def test_synthetic_sample_uses_default_case() -> None:
    sample_application, sample_extracted = synthetic_sample()
    default_case = default_synthetic_case()
    assert sample_application == default_case.application
    assert sample_extracted == default_case.extracted


def test_synthetic_sample_accepts_a_named_curated_case() -> None:
    sample_application, sample_extracted = synthetic_sample("different-brand")
    mismatch_case = get_synthetic_case("different-brand")

    assert sample_application == mismatch_case.application
    assert sample_extracted == mismatch_case.extracted


def test_curated_cases_match_their_expected_status_maps() -> None:
    for case in synthetic_cases():
        report = verify_application(case.application, case.extracted)
        assert report.overall_status is case.expected_overall_status
        result_statuses = {result.key: result.status for result in report.results}
        assert result_statuses == case.expected_statuses


def test_live_smoke_cases_have_rendering_and_expectations() -> None:
    expected_live_slugs = {
        "clean-equivalent",
        "different-brand",
        "low-confidence",
        "class-typo-review",
        "inline-producer",
        "landscape-two-column",
        "wine-common-fields",
        "malt-beverage-common-fields",
        "imported-origin-common-fields",
        "warning-punctuation",
        "conflicting-abv-proof",
    }
    assert {case.slug for case in live_smoke_cases()} == expected_live_slugs
    assert default_synthetic_case().supports_live_smoke is True
    warning_type_status = default_synthetic_case().expected_statuses["warning_type_size"]
    assert warning_type_status is CheckStatus.NOT_ASSESSED


def test_wine_case_is_limited_to_common_take_home_fields() -> None:
    case = get_synthetic_case("wine-common-fields")

    assert case.application.beverage_type == "Wine"
    assert case.application.class_type == "California Cabernet Sauvignon"
    assert set(case.expected_statuses) == {
        "brand_name",
        "class_type",
        "alcohol_content",
        "net_contents",
        "producer_name",
        "producer_address",
        "warning_text",
        "warning_format",
        "warning_type_size",
    }


def test_malt_beverage_case_is_limited_to_common_take_home_fields() -> None:
    case = get_synthetic_case("malt-beverage-common-fields")

    assert case.application.beverage_type == "Malt beverage"
    assert case.application.class_type == "American Pale Ale"
    assert case.application.net_contents == "12 fl oz"
    assert case.rendered_label is not None
    assert "BREWED AND PACKAGED BY" in case.rendered_label.producer_lines
    assert set(case.expected_statuses) == {
        "brand_name",
        "class_type",
        "alcohol_content",
        "net_contents",
        "producer_name",
        "producer_address",
        "warning_text",
        "warning_format",
        "warning_type_size",
    }


def test_imported_case_adds_only_the_common_country_origin_field() -> None:
    case = get_synthetic_case("imported-origin-common-fields")

    assert case.application.beverage_type == "Distilled spirits"
    assert case.application.country_of_origin == "Canada"
    assert case.rendered_label is not None
    assert "PRODUCT OF CANADA" in case.rendered_label.producer_lines
    assert set(case.expected_statuses) == {
        "brand_name",
        "class_type",
        "alcohol_content",
        "net_contents",
        "producer_name",
        "producer_address",
        "country_of_origin",
        "warning_text",
        "warning_format",
        "warning_type_size",
    }
