import asyncio
import io
import logging
from dataclasses import replace

from fastapi.testclient import TestClient
from PIL import Image

import app.main as main
from app.domain.models import ExtractedLabel, WarningEvidence
from app.main import app
from app.services import ExtractionError

client = TestClient(app)
VALID_PNG = b"\x89PNG\r\n\x1a\nsynthetic"


def test_home_page_explains_human_review_boundary() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "Compare the application with the label" in response.text
    assert "does not approve a label" in response.text


def test_dynamic_pages_send_browser_security_and_privacy_headers() -> None:
    response = client.get("/")

    assert response.headers["cache-control"] == "no-store"
    assert response.headers["content-security-policy"] == (
        "default-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; "
        "img-src 'self' data:; object-src 'none'; script-src 'self'; style-src 'self'; "
        "connect-src 'self'"
    )
    assert response.headers["cross-origin-opener-policy"] == "same-origin"
    assert response.headers["permissions-policy"] == ("camera=(), geolocation=(), microphone=()")
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["strict-transport-security"] == ("max-age=31536000; includeSubDomains")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"


def test_home_page_uses_same_origin_static_assets() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert '<link rel="icon" href="/static/favicon.svg?v=' in response.text
    assert 'href="/static/styles.css?v=' in response.text
    assert 'src="/static/app.js?v=' in response.text
    assert 'href="http://testserver/static/styles.css"' not in response.text
    assert 'src="http://testserver/static/app.js"' not in response.text


def test_favicon_is_available_as_svg() -> None:
    response = client.get("/static/favicon.svg")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/svg+xml"
    assert b'<rect width="64" height="64"' in response.content


def test_home_page_preserves_accessible_review_contract() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert '<html lang="en">' in response.text
    assert '<a class="skip-link" href="#main-content">' in response.text
    assert '<main id="main-content">' in response.text
    assert 'name="label_file"' in response.text
    assert 'role="status"' in response.text
    assert 'aria-live="polite"' in response.text
    assert 'aria-atomic="true"' in response.text
    assert "The file is checked first" in response.text
    assert 'aria-describedby="upload-help upload-status"' in response.text
    assert 'id="upload-status"' in response.text
    assert "data-upload-status" in response.text
    assert response.text.count('role="status"') == 2
    assert response.text.count('aria-live="polite"') == 2
    assert response.text.count('aria-atomic="true"') == 2


def test_home_page_sets_plain_language_progress_expectations() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "Starting the review" in response.text
    assert "label-reading services compare the supported fields" in response.text
    assert "No file selected yet" in response.text
    assert "supported file is chosen" in response.text


def test_reduced_motion_stops_nonessential_spinner_animation() -> None:
    response = client.get("/static/styles.css")

    assert response.status_code == 200
    reduced_motion = response.text.split("@media (prefers-reduced-motion: reduce)", 1)[1]
    assert ".spinner { animation: none; }" in reduced_motion


def test_styles_preserve_minimum_button_target_size() -> None:
    response = client.get("/static/styles.css")

    assert response.status_code == 200
    assert ".button {" in response.text
    assert "min-height: 48px;" in response.text.split(".button {", 1)[1].split("}", 1)[0]
    assert ".button-compact { min-height: 48px;" in response.text


def test_results_scroll_script_honors_reduced_motion() -> None:
    response = client.get("/static/app.js")

    assert response.status_code == 200
    assert 'matchMedia("(prefers-reduced-motion: reduce)")' in response.text
    assert 'behavior: prefersReducedMotion ? "auto" : "smooth"' in response.text
    assert 'reviewForm.setAttribute("aria-busy", "true")' in response.text
    assert 'uploadInput.addEventListener("change", validateSelectedFile)' in response.text
    assert "uploadInput.setCustomValidity(message)" in response.text
    assert 'Selected "${selectedFile.name}"' in response.text
    assert "window.setTimeout(() => {" in response.text
    assert "Cloud timing can vary by a few seconds." in response.text


def test_synthetic_sample_returns_complete_match_result() -> None:
    response = client.post("/sample")
    assert response.status_code == 200
    assert "Verification result" in response.text
    assert "All supported checks match" in response.text
    assert "Government warning physical type size" in response.text
    assert "Not assessed" in response.text
    assert 'aria-labelledby="results-title" tabindex="-1" data-results' in response.text
    assert '<span aria-hidden="true">✓</span>' in response.text


def test_home_page_offers_three_plain_language_sample_decisions() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "Match example" in response.text
    assert "Mismatch example" in response.text
    assert "Human review example" in response.text
    assert "No upload needed — try an example" in response.text
    assert "Complete every field below" in response.text
    assert 'name="producer_name" required' in response.text
    assert 'name="producer_address" required' in response.text
    assert "imported products only" in response.text


def test_synthetic_sample_scenarios_show_mismatch_and_human_review() -> None:
    mismatch = client.post("/sample", data={"case_slug": "different-brand"})
    review = client.post("/sample", data={"case_slug": "low-confidence"})

    assert mismatch.status_code == 200
    assert '<h2 id="results-title">Mismatch</h2>' in mismatch.text
    assert "intentionally changes the consumer-facing brand" in mismatch.text
    assert review.status_code == 200
    assert '<h2 id="results-title">Needs human review</h2>' in review.text
    assert "uncertain evidence is never passed automatically" in review.text


def test_unsupported_upload_returns_clear_error_and_preserves_values() -> None:
    response = client.post(
        "/verify",
        data={
            "beverage_type": "Distilled spirits",
            "brand_name": "PRESERVED BRAND",
            "class_type": "Bourbon Whiskey",
            "alcohol_content": "45%",
            "net_contents": "750 mL",
        },
        files={"label_file": ("label.txt", b"not an image", "text/plain")},
    )
    assert response.status_code == 422
    assert "Check the selected file." in response.text
    assert "Choose a PNG, JPEG, WebP, or PDF" in response.text
    assert "Your application values are still filled in below." in response.text
    assert "PRESERVED BRAND" in response.text


def test_oversized_upload_returns_413_and_preserves_values(
    monkeypatch,
) -> None:
    monkeypatch.setattr(main, "MAX_UPLOAD_BYTES", 4)

    response = client.post(
        "/verify",
        data={
            "beverage_type": "Distilled spirits",
            "brand_name": "OVERSIZED BRAND",
            "class_type": "Bourbon Whiskey",
            "alcohol_content": "45%",
            "net_contents": "750 mL",
        },
        files={"label_file": ("label.png", b"12345", "image/png")},
    )

    assert response.status_code == 413
    assert "Check the selected file." in response.text
    assert "larger than 10 MB" in response.text
    assert "under 10 MB" in response.text
    assert "OVERSIZED BRAND" in response.text


def test_spoofed_image_media_type_is_rejected_before_extraction(monkeypatch) -> None:
    extractor_built = False

    def build_stub_extractor():
        nonlocal extractor_built
        extractor_built = True
        raise AssertionError("extractor must not be built for a mismatched file signature")

    monkeypatch.setattr(main, "build_extractor", build_stub_extractor)
    response = client.post(
        "/verify",
        data={
            "beverage_type": "Distilled spirits",
            "brand_name": "SPOOFED FILE BRAND",
            "class_type": "Bourbon Whiskey",
            "alcohol_content": "45%",
            "net_contents": "750 mL",
        },
        files={"label_file": ("label.png", b"not really a png", "image/png")},
    )

    assert response.status_code == 422
    assert "file contents do not match" in response.text
    assert "SPOOFED FILE BRAND" in response.text
    assert extractor_built is False


def test_webp_upload_is_normalized_to_png_before_extraction(monkeypatch) -> None:
    captured: dict[str, bytes | str] = {}

    class StubExtractor:
        async def extract(self, content: bytes, media_type: str) -> ExtractedLabel:
            captured["content"] = content
            captured["media_type"] = media_type
            _, extracted = main.synthetic_sample()
            return extracted

    webp_buffer = io.BytesIO()
    Image.new("RGB", (40, 30), "white").save(webp_buffer, format="WEBP")
    monkeypatch.setattr(main, "build_extractor", lambda: StubExtractor())

    response = client.post(
        "/verify",
        data={
            "beverage_type": "Distilled spirits",
            "brand_name": "OLD TOM DISTILLERY",
            "class_type": "Kentucky Straight Bourbon Whiskey",
            "alcohol_content": "45%",
            "net_contents": "750 mL",
            "producer_name": "Old Tom Distilling Company",
            "producer_address": "Louisville, Kentucky",
        },
        files={"label_file": ("label.webp", webp_buffer.getvalue(), "image/webp")},
    )

    assert response.status_code == 200
    assert captured["media_type"] == "image/png"
    assert isinstance(captured["content"], bytes)
    assert captured["content"].startswith(b"\x89PNG\r\n\x1a\n")


def test_invalid_webp_returns_clear_file_error_before_extraction(monkeypatch) -> None:
    extractor_built = False

    def build_stub_extractor():
        nonlocal extractor_built
        extractor_built = True
        raise AssertionError("extractor must not be built for an unreadable WebP")

    monkeypatch.setattr(main, "build_extractor", build_stub_extractor)
    response = client.post(
        "/verify",
        data={
            "beverage_type": "Distilled spirits",
            "brand_name": "UNREADABLE WEBP BRAND",
            "class_type": "Bourbon Whiskey",
            "alcohol_content": "45%",
            "net_contents": "750 mL",
        },
        files={"label_file": ("label.webp", b"RIFFxxxxWEBPbroken", "image/webp")},
    )

    assert response.status_code == 422
    assert "WebP file could not be read" in response.text
    assert "UNREADABLE WEBP BRAND" in response.text
    assert extractor_built is False


def test_short_term_rate_limit_returns_429_with_retry_guidance(monkeypatch) -> None:
    monkeypatch.setattr(
        main,
        "_REVIEW_RATE_LIMITER",
        main.SlidingWindowRateLimiter(limit=0, window_seconds=60),
    )
    response = client.post(
        "/verify",
        data={
            "beverage_type": "Distilled spirits",
            "brand_name": "RATE LIMITED BRAND",
            "class_type": "Bourbon Whiskey",
            "alcohol_content": "45%",
            "net_contents": "750 mL",
        },
        files={"label_file": ("label.png", VALID_PNG, "image/png")},
    )

    assert response.status_code == 429
    assert response.headers["retry-after"] == "60"
    assert "public review service is busy" in response.text
    assert "RATE LIMITED BRAND" in response.text


def test_concurrency_limit_returns_503_with_retry_guidance(monkeypatch) -> None:
    monkeypatch.setattr(main, "_EXTRACTION_SLOTS", asyncio.Semaphore(0))
    monkeypatch.setattr(main, "EXTRACTION_SLOT_WAIT_SECONDS", 0.001)
    response = client.post(
        "/verify",
        data={
            "beverage_type": "Distilled spirits",
            "brand_name": "BUSY SERVICE BRAND",
            "class_type": "Bourbon Whiskey",
            "alcohol_content": "45%",
            "net_contents": "750 mL",
        },
        files={"label_file": ("label.png", VALID_PNG, "image/png")},
    )

    assert response.status_code == 503
    assert response.headers["retry-after"] == "2"
    assert "already processing other labels" in response.text
    assert "BUSY SERVICE BRAND" in response.text


def test_rate_limiter_releases_capacity_after_window() -> None:
    now = [100.0]
    limiter = main.SlidingWindowRateLimiter(
        limit=2,
        window_seconds=60,
        clock=lambda: now[0],
    )

    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is False
    now[0] = 160.0
    assert limiter.allow() is True


def test_service_unavailable_error_returns_503() -> None:
    class StubExtractor:
        async def extract(self, content: bytes, media_type: str) -> ExtractedLabel:
            del content, media_type
            raise ExtractionError(
                "The label-reading services are temporarily unavailable. Try again shortly.",
                category="azure_services_unavailable",
            )

    original = main.build_extractor
    main.build_extractor = lambda: StubExtractor()
    try:
        response = client.post(
            "/verify",
            data={
                "beverage_type": "Distilled spirits",
                "brand_name": "SERVICE BRAND",
                "class_type": "Bourbon Whiskey",
                "alcohol_content": "45%",
                "net_contents": "750 mL",
            },
            files={"label_file": ("label.png", VALID_PNG, "image/png")},
        )
    finally:
        main.build_extractor = original

    assert response.status_code == 503
    assert "The review service needs human fallback." in response.text
    assert "temporarily unavailable" in response.text
    assert "Wait a moment and try again" in response.text
    assert "SERVICE BRAND" in response.text


def test_timeout_error_returns_503_and_preserves_values() -> None:
    class StubExtractor:
        async def extract(self, content: bytes, media_type: str) -> ExtractedLabel:
            del content, media_type
            raise ExtractionError(
                "The label review took too long. Try again or inspect the label manually.",
                category="azure_timeout",
            )

    original = main.build_extractor
    main.build_extractor = lambda: StubExtractor()
    try:
        response = client.post(
            "/verify",
            data={
                "beverage_type": "Distilled spirits",
                "brand_name": "TIMEOUT BRAND",
                "class_type": "Bourbon Whiskey",
                "alcohol_content": "45%",
                "net_contents": "750 mL",
            },
            files={"label_file": ("label.png", VALID_PNG, "image/png")},
        )
    finally:
        main.build_extractor = original

    assert response.status_code == 503
    assert "The review service needs human fallback." in response.text
    assert "took too long" in response.text
    assert "Wait a moment and try again" in response.text
    assert "TIMEOUT BRAND" in response.text


def test_unexpected_runtime_error_returns_503_without_logging_exception_text(
    monkeypatch,
    caplog,
) -> None:
    class StubExtractor:
        async def extract(self, content: bytes, media_type: str) -> ExtractedLabel:
            del content, media_type
            raise RuntimeError("sensitive label text should not be logged")

    monkeypatch.setattr(main, "build_extractor", lambda: StubExtractor())

    with caplog.at_level(logging.ERROR, logger="ttb_label_verifier"):
        response = client.post(
            "/verify",
            data={
                "beverage_type": "Distilled spirits",
                "brand_name": "RUNTIME BRAND",
                "class_type": "Bourbon Whiskey",
                "alcohol_content": "45%",
                "net_contents": "750 mL",
            },
            files={"label_file": ("label.png", VALID_PNG, "image/png")},
        )

    assert response.status_code == 503
    assert "The review service needs human fallback." in response.text
    assert "unexpected problem" in response.text
    assert "inspect the label manually if the service does not recover" in response.text
    assert "RUNTIME BRAND" in response.text
    assert "error_type=RuntimeError" in caplog.text
    assert "sensitive label text should not be logged" not in caplog.text


def test_error_alert_exposes_label_and_guidance_relationships() -> None:
    response = client.post(
        "/verify",
        data={
            "beverage_type": "Distilled spirits",
            "brand_name": "ACCESSIBLE ERROR BRAND",
            "class_type": "Bourbon Whiskey",
            "alcohol_content": "45%",
            "net_contents": "750 mL",
        },
        files={"label_file": ("label.txt", b"not an image", "text/plain")},
    )

    assert response.status_code == 422
    assert 'role="alert"' in response.text
    assert 'aria-labelledby="error-title"' in response.text
    assert 'aria-describedby="error-guidance"' in response.text
    assert 'id="error-guidance" class="alert-guidance"' in response.text


def test_verify_page_shows_privacy_safe_service_timings(
    monkeypatch,
) -> None:
    class StubExtractor:
        async def extract(self, content: bytes, media_type: str) -> ExtractedLabel:
            del content, media_type
            return ExtractedLabel(
                brand_name="OLD TOM DISTILLERY",
                class_type="Kentucky Straight Bourbon Whiskey",
                alcohol_content="45%",
                net_contents="750 mL",
                producer_name="Old Tom Distilling Company",
                producer_address="Louisville, Kentucky",
                warning=WarningEvidence(
                    text=(
                        "GOVERNMENT WARNING: (1) According to the Surgeon General, women "
                        "should not drink alcoholic beverages during pregnancy because of "
                        "the risk of birth defects. (2) Consumption of alcoholic beverages "
                        "impairs your ability to drive a car or operate machinery, and may "
                        "cause health problems."
                    ),
                    header_text="GOVERNMENT WARNING",
                    header_bold=True,
                    body_bold=False,
                    continuous_paragraph=True,
                    separate_from_other_text=True,
                    confidence=0.99,
                ),
                confidence=0.99,
                source="Azure AI Document Intelligence + Azure OpenAI",
                service_timings_ms=(("document_intelligence", 1210), ("azure_openai", 2310)),
            )

    monkeypatch.setattr(main, "build_extractor", lambda: StubExtractor())

    response = client.post(
        "/verify",
        data={
            "beverage_type": "Distilled spirits",
            "brand_name": "OLD TOM DISTILLERY",
            "class_type": "Kentucky Straight Bourbon Whiskey",
            "alcohol_content": "45%",
            "net_contents": "750 mL",
            "producer_name": "Old Tom Distilling Company",
            "producer_address": "Louisville, Kentucky",
        },
        files={"label_file": ("label.png", VALID_PNG, "image/png")},
    )

    assert response.status_code == 200
    assert "Azure AI Document Intelligence</dt><dd>1210 ms" in response.text
    assert "Azure OpenAI</dt><dd>2310 ms" in response.text
    assert "Partial cloud evidence" not in response.text


def test_partial_provider_result_discloses_degraded_evidence(monkeypatch) -> None:
    class StubExtractor:
        async def extract(self, content: bytes, media_type: str) -> ExtractedLabel:
            del content, media_type
            _, extracted = main.synthetic_sample()
            return replace(
                extracted,
                brand_name=None,
                class_type=None,
                alcohol_content=None,
                net_contents=None,
                producer_name=None,
                producer_address=None,
                confidence=None,
                source="Azure AI Document Intelligence",
                service_timings_ms=(("document_intelligence", 4310),),
            )

    monkeypatch.setattr(main, "build_extractor", lambda: StubExtractor())

    response = client.post(
        "/verify",
        data={
            "beverage_type": "Distilled spirits",
            "brand_name": "PARTIAL EVIDENCE BRAND",
            "class_type": "Bourbon Whiskey",
            "alcohol_content": "45%",
            "net_contents": "750 mL",
            "producer_name": "Partial Evidence Distiller",
            "producer_address": "Louisville, Kentucky",
        },
        files={"label_file": ("label.png", VALID_PNG, "image/png")},
    )

    assert response.status_code == 200
    assert "Partial cloud evidence" in response.text
    assert "One label-reading service did not finish" in response.text
    assert "inspect every unresolved field manually" in response.text
    assert "Needs human review" in response.text
    assert "PARTIAL EVIDENCE BRAND" in response.text
