from __future__ import annotations

import logging
from time import perf_counter, sleep
from types import SimpleNamespace

import pytest

from app.domain.models import CheckStatus
from app.domain.warning import CANONICAL_GOVERNMENT_WARNING, evaluate_warning
from app.services.azure_extraction import (
    AzureExtractionSettings,
    AzureExtractor,
    OcrAnalysis,
    SemanticFields,
    TimedResult,
    _extract_operator_fields,
    _reconciled_alcohol_content,
    _reconciled_confidence,
    parse_document_analysis,
)
from app.services.extraction import ExtractionError


def span(offset: int, length: int) -> SimpleNamespace:
    return SimpleNamespace(offset=offset, length=length)


def document_result(
    content: str = CANONICAL_GOVERNMENT_WARNING,
    *,
    paragraph_content: str | None = None,
    header_bold: bool = True,
) -> SimpleNamespace:
    header_length = len("GOVERNMENT WARNING")
    styles = []
    if header_bold:
        styles.append(
            SimpleNamespace(
                font_weight="bold",
                spans=[span(content.upper().find("GOVERNMENT WARNING"), header_length)],
            )
        )
    else:
        styles.append(SimpleNamespace(font_weight="normal", spans=[span(0, len(content))]))
    paragraph = paragraph_content if paragraph_content is not None else content
    return SimpleNamespace(
        content=content,
        paragraphs=[SimpleNamespace(content=paragraph, spans=[span(0, len(content))])],
        styles=styles,
        pages=[
            SimpleNamespace(words=[SimpleNamespace(confidence=0.98, span=span(0, len(content)))])
        ],
    )


def test_document_analysis_extracts_exact_warning_and_font_evidence() -> None:
    analysis = parse_document_analysis(document_result())
    results = {result.key: result for result in evaluate_warning(analysis.warning)}
    assert results["warning_text"].status is CheckStatus.MATCH
    assert results["warning_format"].status is CheckStatus.MATCH
    assert analysis.warning.header_bold is True
    assert analysis.warning.body_bold is False


def test_explicit_operator_marker_anchors_name_and_address_to_ocr() -> None:
    content = (
        "OLD TOM DISTILLERY\n"
        "DISTILLED AND BOTTLED BY\n"
        "OLD TOM DISTILLING CO.\n"
        "LOUISVILLE, KY\n"
        f"{CANONICAL_GOVERNMENT_WARNING}"
    )

    assert _extract_operator_fields(content) == (
        "OLD TOM DISTILLING CO.",
        "LOUISVILLE, KY",
    )


def test_inline_operator_marker_is_supported_without_inference() -> None:
    assert _extract_operator_fields("IMPORTED BY: ACME IMPORTS\nNEW YORK, NY") == (
        "ACME IMPORTS",
        "NEW YORK, NY",
    )
    assert _extract_operator_fields("ACME RESERVE\nNEW YORK, NY") == (None, None)


def test_flattened_operator_line_uses_hint_or_explicit_business_boundary() -> None:
    content = "DISTILLED AND BOTTLED BY\nOLD TOM DISTILLING CO. LOUISVILLE, KY"

    assert _extract_operator_fields(content, "Louisville, Kentucky") == (
        "OLD TOM DISTILLING CO.",
        "LOUISVILLE, KY",
    )
    assert _extract_operator_fields(content, "Frankfort, Kentucky") == (
        "OLD TOM DISTILLING CO.",
        "LOUISVILLE, KY",
    )


def test_flattened_operator_line_excludes_evidence_backed_country_marking() -> None:
    content = (
        "PRODUCED AND BOTTLED BY\n"
        "NORTHERN COMPASS DISTILLING CO. WINNIPEG, MANITOBA PRODUCT OF CANADA"
    )

    assert _extract_operator_fields(
        content,
        "Winnipeg, Manitoba",
        "PRODUCT OF CANADA",
    ) == (
        "NORTHERN COMPASS DISTILLING CO.",
        "WINNIPEG, MANITOBA",
    )
    assert _extract_operator_fields(
        content,
        "Winnipeg, Manitoba",
        "Mexico",
    ) == (
        "NORTHERN COMPASS DISTILLING CO. WINNIPEG, MANITOBA PRODUCT OF CANADA",
        None,
    )


def test_flattened_operator_line_is_not_split_without_address_evidence() -> None:
    content = "DISTILLED BY\nACME RESERVE BATCH 12"

    assert _extract_operator_fields(content) == ("ACME RESERVE BATCH 12", None)


def test_alcohol_line_after_flattened_operator_is_not_used_as_address() -> None:
    content = (
        "DISTILLED AND BOTTLED BY\n"
        "OLD TOM DISTILLING CO. LOUISVILLE, KY\n"
        "45% Alc./Vol. (90 Proof) 750 mL"
    )

    assert _extract_operator_fields(content, "45% Alc./Vol. (90 Proof) 750 mL") == (
        "OLD TOM DISTILLING CO.",
        "LOUISVILLE, KY",
    )


def test_ocr_preserves_conflicting_abv_and_proof_for_deterministic_review() -> None:
    semantics = SemanticFields(
        brand_name="Old Tom Distillery",
        class_type="Kentucky Straight Bourbon Whiskey",
        alcohol_content="45%",
        net_contents="750 mL",
        producer_name="Old Tom Distilling Company",
        producer_address="Louisville, Kentucky",
        country_of_origin=None,
        confidence=0.98,
    )
    ocr = OcrAnalysis(
        content="45% Alc./Vol. (80 Proof)    750 mL",
        warning=parse_document_analysis(document_result()).warning,
        confidence=0.98,
    )

    assert _reconciled_alcohol_content(semantics, ocr) == ("45% Alc./Vol. (80 Proof) 750 mL")


def test_high_confidence_ocr_can_corroborate_low_semantic_confidence() -> None:
    semantics = SemanticFields(
        brand_name="Old Tom Distillery",
        class_type="Kentucky Straight Bourbon Whiskey",
        alcohol_content="45% Alc./Vol.",
        net_contents="750 mL",
        producer_name=None,
        producer_address=None,
        country_of_origin=None,
        confidence=0.68,
    )
    ocr = OcrAnalysis(
        content=("OLD TOM DISTILLERY\nKENTUCKY STRAIGHT BOURBON WHISKEY\n45% Alc./Vol.\n750 mL"),
        warning=parse_document_analysis(document_result()).warning,
        confidence=0.98,
    )

    assert _reconciled_confidence(semantics, ocr) == 0.75


def test_ocr_corroboration_does_not_raise_confidence_when_evidence_is_missing() -> None:
    semantics = SemanticFields(
        brand_name="Old Tom Distillery",
        class_type="Kentucky Straight Bourbon Whiskey",
        alcohol_content="45% Alc./Vol.",
        net_contents="750 mL",
        producer_name=None,
        producer_address=None,
        country_of_origin=None,
        confidence=0.68,
    )
    ocr = OcrAnalysis(
        content="OLD TOM DISTILLERY\nKENTUCKY STRAIGHT BOURBON WHISKEY\n750 mL",
        warning=parse_document_analysis(document_result()).warning,
        confidence=0.98,
    )

    assert _reconciled_confidence(semantics, ocr) == 0.68


def test_document_analysis_detects_warning_not_separate_from_other_text() -> None:
    content = CANONICAL_GOVERNMENT_WARNING
    analysis = parse_document_analysis(
        document_result(content, paragraph_content=f"Promotional copy {content}")
    )
    results = {result.key: result for result in evaluate_warning(analysis.warning)}
    assert analysis.warning.separate_from_other_text is False
    assert results["warning_format"].status is CheckStatus.MISMATCH


def test_document_analysis_preserves_title_case_heading_for_exact_failure() -> None:
    content = CANONICAL_GOVERNMENT_WARNING.replace(
        "GOVERNMENT WARNING",
        "Government Warning",
    )
    analysis = parse_document_analysis(document_result(content))
    results = {result.key: result for result in evaluate_warning(analysis.warning)}
    assert results["warning_text"].status is CheckStatus.MISMATCH
    assert results["warning_format"].status is CheckStatus.MISMATCH


def test_missing_warning_is_distinct_from_unavailable_analysis() -> None:
    analysis = parse_document_analysis(document_result("OLD TOM DISTILLERY"))
    result = evaluate_warning(analysis.warning)[0]
    assert result.status is CheckStatus.MISMATCH


def test_azure_settings_report_missing_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT",
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_DEPLOYMENT",
    ):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ExtractionError) as raised:
        AzureExtractionSettings.from_environment()
    assert raised.value.category == "azure_configuration_missing"


@pytest.mark.asyncio
async def test_partial_semantic_failure_returns_reviewable_ocr_evidence() -> None:
    class PartialExtractor(AzureExtractor):
        def _analyze_document(self, content: bytes, media_type: str) -> TimedResult:
            del content, media_type
            return TimedResult(
                OcrAnalysis(
                    content=CANONICAL_GOVERNMENT_WARNING,
                    warning=parse_document_analysis(document_result()).warning,
                    confidence=0.98,
                ),
                120,
            )

        def _analyze_semantics(self, content: bytes, media_type: str) -> TimedResult:
            del content, media_type
            raise RuntimeError("simulated provider failure")

    extractor = PartialExtractor(
        document_client=None,  # type: ignore[arg-type]
        openai_client=None,  # type: ignore[arg-type]
        deployment="test",
        timeout_seconds=1,
        image_detail="high",
    )
    extracted = await extractor.extract(b"synthetic", "image/png")
    assert extracted.brand_name is None
    assert extracted.warning is not None
    assert extracted.warning.analysis_available is True
    assert extracted.source == "Azure AI Document Intelligence"


@pytest.mark.asyncio
async def test_semantic_timeout_preserves_completed_ocr_evidence(
    caplog: pytest.LogCaptureFixture,
) -> None:
    class PartialTimeoutExtractor(AzureExtractor):
        def _analyze_document(self, content: bytes, media_type: str) -> TimedResult:
            del content, media_type
            return TimedResult(
                OcrAnalysis(
                    content=CANONICAL_GOVERNMENT_WARNING,
                    warning=parse_document_analysis(document_result()).warning,
                    confidence=0.98,
                ),
                12,
            )

        def _analyze_semantics(self, content: bytes, media_type: str) -> TimedResult:
            del content, media_type
            sleep(0.05)
            raise AssertionError("timed-out result must not be consumed")

    extractor = PartialTimeoutExtractor(
        document_client=None,  # type: ignore[arg-type]
        openai_client=None,  # type: ignore[arg-type]
        deployment="test",
        timeout_seconds=0.01,
        image_detail="low",
    )

    started = perf_counter()
    with caplog.at_level(logging.WARNING, logger="ttb_label_verifier.azure"):
        extracted = await extractor.extract(b"synthetic", "image/png")

    assert perf_counter() - started < 0.2
    assert extracted.brand_name is None
    assert extracted.warning is not None
    assert extracted.warning.analysis_available is True
    assert extracted.source == "Azure AI Document Intelligence"
    assert extracted.service_timings_ms == (("document_intelligence", 12),)
    assert "azure_component_timeout component=openai" in caplog.text


@pytest.mark.asyncio
async def test_document_timeout_preserves_completed_semantic_evidence() -> None:
    semantics = SemanticFields(
        brand_name="Old Tom Distillery",
        class_type="Kentucky Straight Bourbon Whiskey",
        alcohol_content="45%",
        net_contents="750 mL",
        producer_name="Old Tom Distilling Company",
        producer_address="Louisville, Kentucky",
        country_of_origin=None,
        confidence=0.98,
    )

    class PartialTimeoutExtractor(AzureExtractor):
        def _analyze_document(self, content: bytes, media_type: str) -> TimedResult:
            del content, media_type
            sleep(0.05)
            raise AssertionError("timed-out result must not be consumed")

        def _analyze_semantics(self, content: bytes, media_type: str) -> TimedResult:
            del content, media_type
            return TimedResult(semantics, 9)

    extractor = PartialTimeoutExtractor(
        document_client=None,  # type: ignore[arg-type]
        openai_client=None,  # type: ignore[arg-type]
        deployment="test",
        timeout_seconds=0.01,
        image_detail="low",
    )

    extracted = await extractor.extract(b"synthetic", "image/png")

    assert extracted.brand_name == "Old Tom Distillery"
    assert extracted.warning is not None
    assert extracted.warning.analysis_available is False
    assert extracted.confidence == 0.7
    assert extracted.source == "Azure OpenAI"
    assert extracted.service_timings_ms == (("azure_openai", 9),)


@pytest.mark.asyncio
async def test_both_provider_timeouts_return_bounded_timeout_error() -> None:
    class TimedOutExtractor(AzureExtractor):
        def _analyze_document(self, content: bytes, media_type: str) -> TimedResult:
            del content, media_type
            sleep(0.05)
            raise AssertionError("timed-out result must not be consumed")

        def _analyze_semantics(self, content: bytes, media_type: str) -> TimedResult:
            del content, media_type
            sleep(0.05)
            raise AssertionError("timed-out result must not be consumed")

    extractor = TimedOutExtractor(
        document_client=None,  # type: ignore[arg-type]
        openai_client=None,  # type: ignore[arg-type]
        deployment="test",
        timeout_seconds=0.01,
        image_detail="low",
    )

    with pytest.raises(ExtractionError) as raised:
        await extractor.extract(b"synthetic", "image/png")

    assert raised.value.category == "azure_timeout"


def test_document_analysis_applies_network_and_poller_deadlines() -> None:
    captured: dict[str, object] = {}

    class Poller:
        def wait(self, *, timeout: float) -> None:
            captured["poller_timeout"] = timeout

        def done(self) -> bool:
            return False

    class DocumentClient:
        def begin_analyze_document(self, model_id: str, **kwargs: object) -> Poller:
            captured["model_id"] = model_id
            captured.update(kwargs)
            return Poller()

    extractor = AzureExtractor(
        document_client=DocumentClient(),  # type: ignore[arg-type]
        openai_client=None,  # type: ignore[arg-type]
        deployment="test",
        timeout_seconds=3,
        image_detail="low",
    )

    with pytest.raises(TimeoutError):
        extractor._analyze_document(b"synthetic", "image/png")

    assert captured["model_id"] == "prebuilt-layout"
    assert captured["connection_timeout"] == 3
    assert captured["read_timeout"] == 3
    assert captured["poller_timeout"] == 3


@pytest.mark.asyncio
async def test_explicit_ocr_operator_overrides_semantic_field_drift() -> None:
    ocr_content = (
        "OLD TOM DISTILLERY\n"
        "DISTILLED AND BOTTLED BY\n"
        "OLD TOM DISTILLING CO.\n"
        "LOUISVILLE, KY\n"
        f"{CANONICAL_GOVERNMENT_WARNING}"
    )
    semantics = SemanticFields(
        brand_name="Old Tom Distillery",
        class_type="Kentucky Straight Bourbon Whiskey",
        alcohol_content="45%",
        net_contents="750 mL",
        producer_name="Old Tom Distillery",
        producer_address="Louisville, Kentucky",
        country_of_origin=None,
        confidence=0.98,
    )

    class ReconciledExtractor(AzureExtractor):
        def _analyze_document(self, content: bytes, media_type: str) -> TimedResult:
            del content, media_type
            return TimedResult(
                OcrAnalysis(
                    content=ocr_content,
                    warning=parse_document_analysis(document_result()).warning,
                    confidence=0.98,
                ),
                120,
            )

        def _analyze_semantics(self, content: bytes, media_type: str) -> TimedResult:
            del content, media_type
            return TimedResult(semantics, 90)

    extractor = ReconciledExtractor(
        document_client=None,  # type: ignore[arg-type]
        openai_client=None,  # type: ignore[arg-type]
        deployment="test",
        timeout_seconds=1,
        image_detail="low",
    )

    extracted = await extractor.extract(b"synthetic", "image/png")

    assert extracted.producer_name == "OLD TOM DISTILLING CO."
    assert extracted.producer_address == "LOUISVILLE, KY"


@pytest.mark.asyncio
async def test_both_provider_failures_return_safe_error() -> None:
    class FailedExtractor(AzureExtractor):
        def _analyze_document(self, content: bytes, media_type: str) -> TimedResult:
            del content, media_type
            raise RuntimeError("simulated document failure")

        def _analyze_semantics(self, content: bytes, media_type: str) -> TimedResult:
            del content, media_type
            raise RuntimeError("simulated model failure")

    extractor = FailedExtractor(
        document_client=None,  # type: ignore[arg-type]
        openai_client=None,  # type: ignore[arg-type]
        deployment="test",
        timeout_seconds=1,
        image_detail="high",
    )
    with pytest.raises(ExtractionError) as raised:
        await extractor.extract(b"synthetic", "image/png")
    assert raised.value.category == "azure_services_unavailable"


def test_semantic_schema_rejects_out_of_range_confidence() -> None:
    with pytest.raises(ValueError):
        SemanticFields(
            brand_name=None,
            class_type=None,
            alcohol_content=None,
            net_contents=None,
            producer_name=None,
            producer_address=None,
            country_of_origin=None,
            confidence=1.2,
        )


def test_semantic_extraction_uses_low_latency_reasoning() -> None:
    captured: dict[str, object] = {}
    parsed = SemanticFields(
        brand_name="Old Tom Distillery",
        class_type=None,
        alcohol_content=None,
        net_contents=None,
        producer_name=None,
        producer_address=None,
        country_of_origin=None,
        confidence=0.95,
    )

    class Responses:
        def parse(self, **kwargs: object) -> SimpleNamespace:
            captured.update(kwargs)
            return SimpleNamespace(output_parsed=parsed)

    client = SimpleNamespace(responses=Responses())
    extractor = AzureExtractor(
        document_client=None,  # type: ignore[arg-type]
        openai_client=client,  # type: ignore[arg-type]
        deployment="test",
        timeout_seconds=1,
        image_detail="low",
    )

    result = extractor._analyze_semantics(b"synthetic", "image/png")

    assert result.value is parsed
    assert captured["reasoning"] == {"effort": "minimal"}
    assert "verbosity" not in captured
    assert captured["max_output_tokens"] == 300
    assert "do not substitute the brand" in str(captured["instructions"]).casefold()
    assert "distilled and bottled by" in str(captured["input"]).casefold()
