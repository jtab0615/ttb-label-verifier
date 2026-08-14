from pathlib import Path

import httpx
from PIL import Image, ImageDraw, ImageFont

from app.synthetic_cases import get_synthetic_case
from scripts.generate_sample_labels import generate_sample_labels
from scripts.run_live_smoke import (
    AttemptResult,
    UploadArtifact,
    build_synthetic_label,
    build_upload_artifact,
    expected_status_issues,
    parse_report_metrics,
    run_once,
    summarize_attempts,
)


def test_generate_sample_labels_writes_every_live_case(tmp_path: Path) -> None:
    from app.synthetic_cases import live_smoke_cases

    cases = live_smoke_cases()
    generated = generate_sample_labels(tmp_path, cases)

    assert [path.name for path in generated] == [f"{case.slug}.png" for case in cases]
    assert len(generated) == 11
    for path in generated:
        with Image.open(path) as image:
            assert image.format == "PNG"
            assert image.width >= 1600
            assert image.height >= 1500


def test_low_confidence_artwork_degrades_only_semantic_region(tmp_path: Path) -> None:
    clean_path = tmp_path / "clean.png"
    degraded_path = tmp_path / "degraded.png"
    build_synthetic_label(clean_path, get_synthetic_case("clean-equivalent"))
    build_synthetic_label(degraded_path, get_synthetic_case("low-confidence"))

    with Image.open(clean_path) as clean, Image.open(degraded_path) as degraded:
        assert (
            clean.crop((75, 75, 1525, 660)).tobytes()
            != degraded.crop((75, 75, 1525, 660)).tobytes()
        )
        assert (
            clean.crop((75, 690, 1525, 1845)).tobytes()
            == degraded.crop((75, 690, 1525, 1845)).tobytes()
        )


def test_landscape_artwork_uses_wide_two_column_geometry(tmp_path: Path) -> None:
    label_path = tmp_path / "landscape.png"
    build_synthetic_label(label_path, get_synthetic_case("landscape-two-column"))

    with Image.open(label_path) as image:
        assert image.size == (1900, 1500)
        assert image.getbbox() == (0, 0, 1900, 1500)


def test_clean_artwork_visibly_bolds_the_warning_heading(tmp_path: Path) -> None:
    label_path = tmp_path / "clean.png"
    build_synthetic_label(label_path, get_synthetic_case("clean-equivalent"))
    heading = "GOVERNMENT WARNING:"
    font = ImageFont.load_default(size=36)
    reference = Image.new("RGB", (430, 55), "#fffdf4")
    ImageDraw.Draw(reference).text((0, 0), heading, font=font, fill="#111111")

    with Image.open(label_path) as image:
        rendered_heading = image.crop((125, 1190, 555, 1245))

    def dark_pixels(candidate: Image.Image) -> int:
        return sum(
            1 for red, green, blue in candidate.get_flattened_data() if max(red, green, blue) < 80
        )

    assert dark_pixels(rendered_heading) > dark_pixels(reference)


def test_upload_artifacts_use_the_declared_file_signatures(tmp_path: Path) -> None:
    case = get_synthetic_case("clean-equivalent")
    source_png = tmp_path / "clean-equivalent.png"
    build_synthetic_label(source_png, case)
    expected_signatures = {
        "png": lambda content: content.startswith(b"\x89PNG\r\n\x1a\n"),
        "jpeg": lambda content: content.startswith(b"\xff\xd8\xff"),
        "webp": lambda content: content.startswith(b"RIFF") and content[8:12] == b"WEBP",
        "pdf": lambda content: content.startswith(b"%PDF-"),
    }

    for format_name, has_expected_signature in expected_signatures.items():
        upload = build_upload_artifact(source_png, tmp_path, case, format_name)
        assert upload.path.exists()
        assert has_expected_signature(upload.path.read_bytes())


def test_parse_report_metrics_reads_comparison_and_component_timings() -> None:
    html = """
    <dl class="result-meta">
      <div><dt>Comparison time</dt><dd>4380 ms</dd></div>
      <div><dt>Azure AI Document Intelligence</dt><dd>1490 ms</dd></div>
      <div><dt>Azure OpenAI</dt><dd>2310 ms</dd></div>
    </dl>
    """
    comparison_ms, service_timings_ms = parse_report_metrics(html)
    assert comparison_ms == 4380
    assert service_timings_ms == {
        "Azure AI Document Intelligence": 1490,
        "Azure OpenAI": 2310,
    }


def test_expected_status_issues_accepts_known_synthetic_outcome() -> None:
    case = get_synthetic_case("clean-equivalent")
    html = """
    <article class="result-card status-match"><h3>Brand name</h3></article>
    <article class="result-card status-match"><h3>Class/type</h3></article>
    <article class="result-card status-match"><h3>Alcohol content</h3></article>
    <article class="result-card status-match"><h3>Net contents</h3></article>
    <article class="result-card status-match"><h3>Producer or bottler</h3></article>
    <article class="result-card status-match"><h3>Producer address</h3></article>
    <article class="result-card status-match"><h3>Government warning text</h3></article>
    <article class="result-card status-match"><h3>Government warning format</h3></article>
    <article class="result-card status-not_assessed">
      <h3>Government warning physical type size</h3>
    </article>
    """
    assert expected_status_issues(html, case.live_expected_statuses or {}) == ()


def test_run_once_preserves_handled_http_error_evidence(tmp_path: Path) -> None:
    label_path = tmp_path / "label.png"
    label_path.write_bytes(b"synthetic")
    captured_request_body = b""

    def handled_error(request: httpx.Request) -> httpx.Response:
        nonlocal captured_request_body
        captured_request_body = request.read()
        return httpx.Response(
            422,
            request=request,
            text=(
                '<section class="alert" data-error-alert>'
                "<strong>We could not review that label.</strong>"
                "<span>The label-reading services are temporarily unavailable.</span>"
                "</section>"
            ),
        )

    transport = httpx.MockTransport(handled_error)
    upload = UploadArtifact(label_path, "synthetic-label.webp", "image/webp", "webp")

    with httpx.Client(transport=transport) as client:
        result = run_once(
            client,
            "https://example.test",
            get_synthetic_case("clean-equivalent"),
            upload,
        )

    assert result.http_status == 422
    assert result.accuracy_issues == ("http_status=422",)
    assert result.error_message == "The label-reading services are temporarily unavailable."
    assert b'filename="synthetic-label.webp"' in captured_request_body
    assert b"Content-Type: image/webp" in captured_request_body


def test_run_once_preserves_transport_failure_without_request_details(tmp_path: Path) -> None:
    label_path = tmp_path / "label.png"
    label_path.write_bytes(b"synthetic")
    upload = UploadArtifact(label_path, "synthetic-label.png", "image/png", "png")

    def fail_transport(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("synthetic connection failure", request=request)

    with httpx.Client(transport=httpx.MockTransport(fail_transport)) as client:
        result = run_once(
            client,
            "https://example.test",
            get_synthetic_case("clean-equivalent"),
            upload,
        )

    assert result.http_status is None
    assert result.accuracy_issues == ("request_error=transport",)
    assert result.error_message == "The deployed review service could not be reached."


def test_run_once_preserves_missing_provider_evidence(tmp_path: Path) -> None:
    label_path = tmp_path / "label.webp"
    label_path.write_bytes(b"synthetic")
    upload = UploadArtifact(label_path, "synthetic-label.webp", "image/webp", "webp")
    response_html = """
    <dl class="result-meta">
      <div><dt>Evidence source</dt><dd>Azure OpenAI</dd></div>
      <div><dt>Comparison time</dt><dd>4380 ms</dd></div>
      <div><dt>Azure OpenAI</dt><dd>2310 ms</dd></div>
    </dl>
    """
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, request=request, text=response_html)
    )

    with httpx.Client(transport=transport) as client:
        result = run_once(
            client,
            "https://example.test",
            get_synthetic_case("clean-equivalent"),
            upload,
        )

    assert "missing_source=azure_ai_document_intelligence" in result.accuracy_issues
    assert result.service_timings_ms == {"Azure OpenAI": 2310}


def test_summarize_attempts_uses_warm_runs_for_release_gate_metrics() -> None:
    summary = summarize_attempts(
        [
            AttemptResult(
                9.8,
                9300,
                {"Azure AI Document Intelligence": 3100, "Azure OpenAI": 5200},
            ),
            AttemptResult(
                4.7,
                4300,
                {"Azure AI Document Intelligence": 1400, "Azure OpenAI": 2300},
            ),
            AttemptResult(
                4.9,
                4500,
                {"Azure AI Document Intelligence": 1500, "Azure OpenAI": 2400},
            ),
            AttemptResult(
                5.4,
                4700,
                {"Azure AI Document Intelligence": 1520, "Azure OpenAI": 2450},
                ("mismatched=Government warning text:mismatch",),
            ),
        ],
        warm_target=5.0,
    )
    assert summary.warm_attempts == 3
    assert summary.median_wall_seconds == 4.9
    assert summary.p90_wall_seconds == 5.4
    assert summary.median_comparison_ms == 4500
    assert summary.accuracy_pass_rate == 2 / 3
    assert summary.warm_target_pass_rate == 2 / 3
    assert summary.service_medians_ms == {
        "Azure AI Document Intelligence": 1500,
        "Azure OpenAI": 2400,
    }
