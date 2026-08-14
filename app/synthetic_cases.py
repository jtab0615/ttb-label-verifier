from __future__ import annotations

from dataclasses import dataclass, replace

from app.domain.models import ApplicationData, CheckStatus, ExtractedLabel, WarningEvidence
from app.domain.warning import CANONICAL_GOVERNMENT_WARNING


@dataclass(frozen=True, slots=True)
class RenderedLabel:
    brand_name: str
    class_type: str
    alcohol_line: str
    producer_lines: tuple[str, ...]
    warning_text: str
    degrade_semantic_fields: bool = False
    landscape_two_column: bool = False


@dataclass(frozen=True, slots=True)
class SyntheticCase:
    slug: str
    description: str
    application: ApplicationData
    extracted: ExtractedLabel
    expected_overall_status: CheckStatus
    expected_statuses: dict[str, CheckStatus]
    rendered_label: RenderedLabel | None = None
    live_expected_statuses: dict[str, str] | None = None

    @property
    def supports_live_smoke(self) -> bool:
        return self.rendered_label is not None and self.live_expected_statuses is not None


def default_synthetic_case() -> SyntheticCase:
    return get_synthetic_case("clean-equivalent")


def get_synthetic_case(slug: str) -> SyntheticCase:
    try:
        return _CASES[slug]
    except KeyError as exc:
        raise KeyError(f"Unknown synthetic case: {slug}") from exc


def synthetic_cases() -> tuple[SyntheticCase, ...]:
    return tuple(_CASES.values())


def live_smoke_cases() -> tuple[SyntheticCase, ...]:
    return tuple(case for case in _CASES.values() if case.supports_live_smoke)


_BASE_APPLICATION = ApplicationData(
    beverage_type="Distilled spirits",
    brand_name="OLD TOM DISTILLERY",
    class_type="Kentucky Straight Bourbon Whiskey",
    alcohol_content="45%",
    net_contents="750 mL",
    producer_name="Old Tom Distilling Company",
    producer_address="Louisville, Kentucky",
    country_of_origin="",
)

_BASE_WARNING = WarningEvidence(
    text=CANONICAL_GOVERNMENT_WARNING,
    header_text="GOVERNMENT WARNING",
    header_bold=True,
    body_bold=False,
    continuous_paragraph=True,
    separate_from_other_text=True,
    confidence=0.99,
)

_BASE_EXTRACTED = ExtractedLabel(
    brand_name="Old Tom Distillery",
    class_type="KENTUCKY STRAIGHT BOURBON WHISKEY",
    alcohol_content="45% Alc./Vol. (90 Proof)",
    net_contents="0.75 L",
    producer_name="Old Tom Distilling Co.",
    producer_address="Louisville, KY",
    country_of_origin=None,
    warning=_BASE_WARNING,
    confidence=0.98,
    source="Synthetic demonstration",
)

_MATCH_STATUSES = {
    "brand_name": CheckStatus.MATCH,
    "class_type": CheckStatus.MATCH,
    "alcohol_content": CheckStatus.MATCH,
    "net_contents": CheckStatus.MATCH,
    "producer_name": CheckStatus.MATCH,
    "producer_address": CheckStatus.MATCH,
    "warning_text": CheckStatus.MATCH,
    "warning_format": CheckStatus.MATCH,
    "warning_type_size": CheckStatus.NOT_ASSESSED,
}

_LIVE_WARNING_FORMAT_MATCH = {
    "Brand name": "match",
    "Class/type": "match",
    "Alcohol content": "match",
    "Net contents": "match",
    "Producer or bottler": "match",
    "Producer address": "match",
    "Government warning text": "match",
    "Government warning format": "match",
    "Government warning physical type size": "not_assessed",
}

_BASE_RENDERED_LABEL = RenderedLabel(
    brand_name="OLD TOM DISTILLERY",
    class_type="KENTUCKY STRAIGHT BOURBON WHISKEY",
    alcohol_line="45% Alc./Vol. (90 Proof)    750 mL",
    producer_lines=(
        "DISTILLED AND BOTTLED BY",
        "OLD TOM DISTILLING CO.",
        "LOUISVILLE, KY",
    ),
    warning_text=CANONICAL_GOVERNMENT_WARNING,
)

_WINE_APPLICATION = ApplicationData(
    beverage_type="Wine",
    brand_name="GOLDEN HILL",
    class_type="California Cabernet Sauvignon",
    alcohol_content="13.5%",
    net_contents="750 mL",
    producer_name="Ridgeview Winery",
    producer_address="Napa, California",
    country_of_origin="",
)

_WINE_EXTRACTED = ExtractedLabel(
    brand_name="Golden Hill",
    class_type="CALIFORNIA CABERNET SAUVIGNON",
    alcohol_content="13.5% Alc. by Vol.",
    net_contents="0.75 L",
    producer_name="Ridgeview Winery",
    producer_address="Napa, CA",
    country_of_origin=None,
    warning=_BASE_WARNING,
    confidence=0.98,
    source="Synthetic demonstration",
)

_WINE_RENDERED_LABEL = RenderedLabel(
    brand_name="GOLDEN HILL",
    class_type="CALIFORNIA CABERNET SAUVIGNON",
    alcohol_line="13.5% Alc. by Vol.    750 mL",
    producer_lines=(
        "PRODUCED AND BOTTLED BY",
        "RIDGEVIEW WINERY",
        "NAPA, CA",
    ),
    warning_text=CANONICAL_GOVERNMENT_WARNING,
)

_MALT_APPLICATION = ApplicationData(
    beverage_type="Malt beverage",
    brand_name="HARBOR LIGHT",
    class_type="American Pale Ale",
    alcohol_content="5.5%",
    net_contents="12 fl oz",
    producer_name="Harbor Light Brewing Company",
    producer_address="Portland, Maine",
    country_of_origin="",
)

_MALT_EXTRACTED = ExtractedLabel(
    brand_name="Harbor Light",
    class_type="AMERICAN PALE ALE",
    alcohol_content="5.5% Alc. by Vol.",
    net_contents="355 mL",
    producer_name="Harbor Light Brewing Co.",
    producer_address="Portland, ME",
    country_of_origin=None,
    warning=_BASE_WARNING,
    confidence=0.98,
    source="Synthetic demonstration",
)

_MALT_RENDERED_LABEL = RenderedLabel(
    brand_name="HARBOR LIGHT",
    class_type="AMERICAN PALE ALE",
    alcohol_line="5.5% Alc. by Vol.    355 mL",
    producer_lines=(
        "BREWED AND PACKAGED BY",
        "HARBOR LIGHT BREWING CO.",
        "PORTLAND, ME",
    ),
    warning_text=CANONICAL_GOVERNMENT_WARNING,
)

_IMPORTED_APPLICATION = ApplicationData(
    beverage_type="Distilled spirits",
    brand_name="NORTHERN COMPASS",
    class_type="Canadian Whisky",
    alcohol_content="40%",
    net_contents="750 mL",
    producer_name="Northern Compass Distilling Company",
    producer_address="Winnipeg, Manitoba",
    country_of_origin="Canada",
)

_IMPORTED_EXTRACTED = ExtractedLabel(
    brand_name="Northern Compass",
    class_type="CANADIAN WHISKY",
    alcohol_content="40% Alc./Vol. (80 Proof)",
    net_contents="0.75 L",
    producer_name="Northern Compass Distilling Co.",
    producer_address="Winnipeg, Manitoba",
    country_of_origin="Canada",
    warning=_BASE_WARNING,
    confidence=0.98,
    source="Synthetic demonstration",
)

_IMPORTED_RENDERED_LABEL = RenderedLabel(
    brand_name="NORTHERN COMPASS",
    class_type="CANADIAN WHISKY",
    alcohol_line="40% Alc./Vol. (80 Proof)    750 mL",
    producer_lines=(
        "PRODUCED AND BOTTLED BY",
        "NORTHERN COMPASS DISTILLING CO.",
        "WINNIPEG, MANITOBA",
        "PRODUCT OF CANADA",
    ),
    warning_text=CANONICAL_GOVERNMENT_WARNING,
)

_CASES = {
    "clean-equivalent": SyntheticCase(
        slug="clean-equivalent",
        description="Clean synthetic label with harmless presentation differences.",
        application=_BASE_APPLICATION,
        extracted=_BASE_EXTRACTED,
        expected_overall_status=CheckStatus.MATCH,
        expected_statuses=_MATCH_STATUSES,
        rendered_label=_BASE_RENDERED_LABEL,
        live_expected_statuses=_LIVE_WARNING_FORMAT_MATCH,
    ),
    "different-brand": SyntheticCase(
        slug="different-brand",
        description="Clear brand mismatch with all other supported fields aligned.",
        application=_BASE_APPLICATION,
        extracted=replace(_BASE_EXTRACTED, brand_name="Another Brand Distillery"),
        expected_overall_status=CheckStatus.MISMATCH,
        expected_statuses={**_MATCH_STATUSES, "brand_name": CheckStatus.MISMATCH},
        rendered_label=replace(_BASE_RENDERED_LABEL, brand_name="ANOTHER BRAND DISTILLERY"),
        live_expected_statuses={
            **_LIVE_WARNING_FORMAT_MATCH,
            "Brand name": "mismatch",
        },
    ),
    "low-confidence": SyntheticCase(
        slug="low-confidence",
        description="Representative low-confidence extraction that must stay in review.",
        application=_BASE_APPLICATION,
        extracted=replace(_BASE_EXTRACTED, confidence=0.4),
        expected_overall_status=CheckStatus.REVIEW,
        expected_statuses={
            **_MATCH_STATUSES,
            "brand_name": CheckStatus.REVIEW,
            "class_type": CheckStatus.REVIEW,
            "alcohol_content": CheckStatus.REVIEW,
            "net_contents": CheckStatus.REVIEW,
            "producer_name": CheckStatus.REVIEW,
            "producer_address": CheckStatus.REVIEW,
        },
        rendered_label=replace(_BASE_RENDERED_LABEL, degrade_semantic_fields=True),
        live_expected_statuses={
            **_LIVE_WARNING_FORMAT_MATCH,
            "Brand name": "review",
            "Class/type": "review",
            "Alcohol content": "review",
            "Net contents": "review",
            "Producer or bottler": "review",
            "Producer address": "review",
        },
    ),
    "class-typo-review": SyntheticCase(
        slug="class-typo-review",
        description="Near-match application typo that must remain a human decision.",
        application=replace(
            _BASE_APPLICATION,
            class_type="Kentucky Straight Bourbon Whiske",
        ),
        extracted=_BASE_EXTRACTED,
        expected_overall_status=CheckStatus.REVIEW,
        expected_statuses={**_MATCH_STATUSES, "class_type": CheckStatus.REVIEW},
        rendered_label=_BASE_RENDERED_LABEL,
        live_expected_statuses={
            **_LIVE_WARNING_FORMAT_MATCH,
            "Class/type": "review",
        },
    ),
    "inline-producer": SyntheticCase(
        slug="inline-producer",
        description="Explicit inline bottler marker with a following address line.",
        application=_BASE_APPLICATION,
        extracted=_BASE_EXTRACTED,
        expected_overall_status=CheckStatus.MATCH,
        expected_statuses=_MATCH_STATUSES,
        rendered_label=replace(
            _BASE_RENDERED_LABEL,
            producer_lines=(
                "BOTTLED BY: OLD TOM DISTILLING CO.",
                "LOUISVILLE, KY",
            ),
        ),
        live_expected_statuses=_LIVE_WARNING_FORMAT_MATCH,
    ),
    "landscape-two-column": SyntheticCase(
        slug="landscape-two-column",
        description="Wide label with semantic and operator evidence in separate columns.",
        application=_BASE_APPLICATION,
        extracted=_BASE_EXTRACTED,
        expected_overall_status=CheckStatus.MATCH,
        expected_statuses=_MATCH_STATUSES,
        rendered_label=replace(_BASE_RENDERED_LABEL, landscape_two_column=True),
        live_expected_statuses=_LIVE_WARNING_FORMAT_MATCH,
    ),
    "wine-common-fields": SyntheticCase(
        slug="wine-common-fields",
        description="Wine example limited to the common fields named in the take-home brief.",
        application=_WINE_APPLICATION,
        extracted=_WINE_EXTRACTED,
        expected_overall_status=CheckStatus.MATCH,
        expected_statuses=_MATCH_STATUSES,
        rendered_label=_WINE_RENDERED_LABEL,
        live_expected_statuses=_LIVE_WARNING_FORMAT_MATCH,
    ),
    "malt-beverage-common-fields": SyntheticCase(
        slug="malt-beverage-common-fields",
        description=(
            "Malt-beverage example limited to the common fields named in the take-home brief."
        ),
        application=_MALT_APPLICATION,
        extracted=_MALT_EXTRACTED,
        expected_overall_status=CheckStatus.MATCH,
        expected_statuses=_MATCH_STATUSES,
        rendered_label=_MALT_RENDERED_LABEL,
        live_expected_statuses=_LIVE_WARNING_FORMAT_MATCH,
    ),
    "imported-origin-common-fields": SyntheticCase(
        slug="imported-origin-common-fields",
        description=(
            "Imported distilled-spirits example limited to the take-home's common fields, "
            "including a single-country origin statement."
        ),
        application=_IMPORTED_APPLICATION,
        extracted=_IMPORTED_EXTRACTED,
        expected_overall_status=CheckStatus.MATCH,
        expected_statuses={
            **_MATCH_STATUSES,
            "country_of_origin": CheckStatus.MATCH,
        },
        rendered_label=_IMPORTED_RENDERED_LABEL,
        live_expected_statuses={
            **_LIVE_WARNING_FORMAT_MATCH,
            "Country of origin": "match",
        },
    ),
    "warning-punctuation": SyntheticCase(
        slug="warning-punctuation",
        description="Warning punctuation mutation that must fail exact 27 CFR wording checks.",
        application=_BASE_APPLICATION,
        extracted=replace(
            _BASE_EXTRACTED,
            warning=replace(
                _BASE_WARNING,
                text=CANONICAL_GOVERNMENT_WARNING.replace("machinery,", "machinery"),
            ),
        ),
        expected_overall_status=CheckStatus.MISMATCH,
        expected_statuses={**_MATCH_STATUSES, "warning_text": CheckStatus.MISMATCH},
        rendered_label=replace(
            _BASE_RENDERED_LABEL,
            warning_text=CANONICAL_GOVERNMENT_WARNING.replace("machinery,", "machinery"),
        ),
        live_expected_statuses={
            **_LIVE_WARNING_FORMAT_MATCH,
            "Government warning text": "mismatch",
        },
    ),
    "conflicting-abv-proof": SyntheticCase(
        slug="conflicting-abv-proof",
        description="Contradictory percent ABV and proof values that must not auto-match.",
        application=_BASE_APPLICATION,
        extracted=replace(
            _BASE_EXTRACTED,
            alcohol_content="45% Alc./Vol. (80 Proof)",
        ),
        expected_overall_status=CheckStatus.MISMATCH,
        expected_statuses={**_MATCH_STATUSES, "alcohol_content": CheckStatus.MISMATCH},
        rendered_label=replace(
            _BASE_RENDERED_LABEL,
            alcohol_line="45% Alc./Vol. (80 Proof)    750 mL",
        ),
        live_expected_statuses={
            **_LIVE_WARNING_FORMAT_MATCH,
            "Alcohol content": "mismatch",
        },
    ),
}
