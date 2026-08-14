from __future__ import annotations

import argparse
import html
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from math import ceil
from pathlib import Path
from statistics import median
from textwrap import wrap
from time import perf_counter

import httpx
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.synthetic_cases import (  # noqa: E402
    SyntheticCase,
    get_synthetic_case,
    live_smoke_cases,
)

COMPARISON_TIME_PATTERN = re.compile(r"Comparison time</dt><dd>(\d+) ms", re.IGNORECASE)
SERVICE_TIMING_PATTERN = re.compile(
    r"<dt>(Azure AI Document Intelligence|Azure OpenAI)</dt><dd>(\d+) ms</dd>",
    re.IGNORECASE,
)
RESULT_CARD_PATTERN = re.compile(
    r'<article class="result-card status-(?P<status>[\w_]+)">.*?<h3>(?P<label>[^<]+)</h3>',
    re.DOTALL,
)
ERROR_ALERT_PATTERN = re.compile(
    r"<section[^>]*data-error-alert[^>]*>.*?<span>(?P<message>.*?)</span>",
    re.IGNORECASE | re.DOTALL,
)


@dataclass(frozen=True, slots=True)
class AttemptResult:
    wall_seconds: float
    comparison_ms: int | None
    service_timings_ms: dict[str, int]
    accuracy_issues: tuple[str, ...] = ()
    http_status: int | None = 200
    error_message: str | None = None


@dataclass(frozen=True, slots=True)
class BenchmarkSummary:
    warm_attempts: int
    median_wall_seconds: float
    p90_wall_seconds: float
    median_comparison_ms: float | None
    warm_target_pass_rate: float
    accuracy_pass_rate: float
    service_medians_ms: dict[str, float]


@dataclass(frozen=True, slots=True)
class UploadArtifact:
    path: Path
    filename: str
    media_type: str
    format_name: str


UPLOAD_FORMATS = {
    "png": (".png", "image/png"),
    "jpeg": (".jpg", "image/jpeg"),
    "webp": (".webp", "image/webp"),
    "pdf": (".pdf", "application/pdf"),
}


def build_synthetic_label(target: Path, case: SyntheticCase) -> None:
    if case.rendered_label is None:
        raise ValueError(f"Synthetic case {case.slug} does not support live smoke rendering")
    if case.rendered_label.landscape_two_column:
        _build_landscape_two_column_label(target, case)
        return
    image = Image.new("RGB", (1600, 1900), "#fffdf4")
    draw = ImageDraw.Draw(image)
    title = ImageFont.load_default(size=72)
    heading = ImageFont.load_default(size=46)
    body = ImageFont.load_default(size=36)
    draw.rectangle((55, 55, 1545, 1845), outline="#251b12", width=7)
    draw.multiline_text(
        (125, 130),
        f"{case.rendered_label.brand_name}\n\n"
        f"{case.rendered_label.class_type}\n\n"
        f"{case.rendered_label.alcohol_line}",
        font=title,
        spacing=18,
        fill="#21160d",
    )
    draw.multiline_text(
        (125, 690),
        "\n".join(case.rendered_label.producer_lines),
        font=heading,
        spacing=16,
        fill="#21160d",
    )
    wrapped_warning = "\n".join(wrap(case.rendered_label.warning_text, width=68))
    draw.multiline_text(
        (125, 1190),
        wrapped_warning,
        font=body,
        spacing=14,
        fill="#111111",
    )
    draw.text(
        (125, 1190),
        "GOVERNMENT WARNING:",
        font=body,
        fill="#111111",
        stroke_width=2,
        stroke_fill="#111111",
    )
    if case.rendered_label.degrade_semantic_fields:
        semantic_region = (75, 75, 1525, 660)
        degraded = image.crop(semantic_region).filter(ImageFilter.GaussianBlur(5.5))
        degraded = ImageEnhance.Contrast(degraded).enhance(0.2)
        degraded = Image.blend(
            degraded,
            Image.new("RGB", degraded.size, "white"),
            0.68,
        )
        image.paste(degraded, semantic_region)
    image.save(target, format="PNG", optimize=True)


def _build_landscape_two_column_label(target: Path, case: SyntheticCase) -> None:
    if case.rendered_label is None:
        raise ValueError(f"Synthetic case {case.slug} does not support live smoke rendering")
    image = Image.new("RGB", (1900, 1500), "#fffdf4")
    draw = ImageDraw.Draw(image)
    title = ImageFont.load_default(size=76)
    heading = ImageFont.load_default(size=54)
    body = ImageFont.load_default(size=30)
    draw.rectangle((55, 55, 1845, 1445), outline="#251b12", width=7)
    draw.text((110, 120), case.rendered_label.brand_name, font=title, fill="#21160d")
    draw.multiline_text(
        (110, 355),
        "\n".join(wrap(case.rendered_label.class_type, width=26)),
        font=heading,
        spacing=14,
        fill="#21160d",
    )
    draw.text((110, 625), case.rendered_label.alcohol_line, font=heading, fill="#21160d")
    draw.multiline_text(
        (1040, 355),
        "\n".join(case.rendered_label.producer_lines),
        font=heading,
        spacing=16,
        fill="#21160d",
    )
    draw.multiline_text(
        (110, 860),
        "\n".join(wrap(case.rendered_label.warning_text, width=92)),
        font=body,
        spacing=12,
        fill="#111111",
    )
    draw.text(
        (110, 860),
        "GOVERNMENT WARNING:",
        font=body,
        fill="#111111",
        stroke_width=2,
        stroke_fill="#111111",
    )
    image.save(target, format="PNG", optimize=True)


def build_upload_artifact(
    source_png: Path,
    output_dir: Path,
    case: SyntheticCase,
    format_name: str,
) -> UploadArtifact:
    try:
        suffix, media_type = UPLOAD_FORMATS[format_name]
    except KeyError as exc:
        raise ValueError(f"Unsupported upload format: {format_name}") from exc
    target = output_dir / f"{case.slug}{suffix}"
    if format_name == "png":
        target = source_png
    elif format_name == "pdf":
        with Image.open(source_png) as image:
            width, height = image.size
        document = canvas.Canvas(str(target), pagesize=(width, height), invariant=1)
        document.drawImage(ImageReader(str(source_png)), 0, 0, width=width, height=height)
        document.showPage()
        document.save()
    else:
        with Image.open(source_png) as image:
            image.convert("RGB").save(
                target,
                format="JPEG" if format_name == "jpeg" else "WEBP",
                quality=95,
            )
    return UploadArtifact(
        path=target,
        filename=f"synthetic-label{suffix}",
        media_type=media_type,
        format_name=format_name,
    )


def parse_report_metrics(html: str) -> tuple[int | None, dict[str, int]]:
    comparison_match = COMPARISON_TIME_PATTERN.search(html)
    comparison_ms = int(comparison_match.group(1)) if comparison_match else None
    service_timings_ms = {
        label: int(elapsed_ms) for label, elapsed_ms in SERVICE_TIMING_PATTERN.findall(html)
    }
    return comparison_ms, service_timings_ms


def expected_status_issues(html: str, expected_statuses: dict[str, str]) -> tuple[str, ...]:
    found_statuses = {
        label.strip(): status.casefold() for status, label in RESULT_CARD_PATTERN.findall(html)
    }
    missing = sorted(set(expected_statuses) - set(found_statuses))
    mismatched = [
        label
        for label, expected_status in expected_statuses.items()
        if found_statuses.get(label) != expected_status
    ]
    details: list[str] = []
    if missing:
        details.append(f"missing={','.join(missing)}")
    if mismatched:
        details.append(
            "mismatched="
            + ",".join(f"{label}:{found_statuses.get(label, 'absent')}" for label in mismatched)
        )
    return tuple(details)


def parse_error_message(response_html: str) -> str | None:
    match = ERROR_ALERT_PATTERN.search(response_html)
    if match is None:
        return None
    plain_text = re.sub(r"<[^>]+>", " ", html.unescape(match.group("message")))
    collapsed = re.sub(r"\s+", " ", plain_text).strip()
    return collapsed[:240] or None


def summarize_attempts(attempts: list[AttemptResult], warm_target: float) -> BenchmarkSummary:
    warm_attempts = attempts[1:] if len(attempts) > 1 else attempts
    wall_seconds = [attempt.wall_seconds for attempt in warm_attempts]
    comparison_ms_values = [
        attempt.comparison_ms for attempt in warm_attempts if attempt.comparison_ms is not None
    ]
    provider_names = sorted(
        {provider_name for attempt in warm_attempts for provider_name in attempt.service_timings_ms}
    )
    service_medians_ms = {
        provider_name: median(
            [attempt.service_timings_ms[provider_name] for attempt in warm_attempts]
        )
        for provider_name in provider_names
        if all(provider_name in attempt.service_timings_ms for attempt in warm_attempts)
    }
    return BenchmarkSummary(
        warm_attempts=len(warm_attempts),
        median_wall_seconds=median(wall_seconds),
        p90_wall_seconds=_percentile_nearest_rank(wall_seconds, 0.9),
        median_comparison_ms=median(comparison_ms_values) if comparison_ms_values else None,
        warm_target_pass_rate=(
            sum(seconds <= warm_target for seconds in wall_seconds) / len(wall_seconds)
            if wall_seconds
            else 0.0
        ),
        accuracy_pass_rate=(
            sum(not attempt.accuracy_issues for attempt in warm_attempts) / len(warm_attempts)
            if warm_attempts
            else 0.0
        ),
        service_medians_ms=service_medians_ms,
    )


def _percentile_nearest_rank(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("percentile requires at least one value")
    rank = max(1, ceil(percentile * len(ordered)))
    return ordered[rank - 1]


def run_once(
    client: httpx.Client,
    url: str,
    case: SyntheticCase,
    upload: UploadArtifact,
) -> AttemptResult:
    started = perf_counter()
    try:
        with upload.path.open("rb") as label_file:
            response = client.post(
                f"{url.rstrip('/')}/verify",
                files={
                    "label_file": (upload.filename, label_file, upload.media_type),
                },
                data={
                    "beverage_type": case.application.beverage_type,
                    "brand_name": case.application.brand_name,
                    "class_type": case.application.class_type,
                    "alcohol_content": case.application.alcohol_content,
                    "net_contents": case.application.net_contents,
                    "producer_name": case.application.producer_name,
                    "producer_address": case.application.producer_address,
                    "country_of_origin": case.application.country_of_origin,
                },
            )
    except httpx.RequestError:
        return AttemptResult(
            wall_seconds=perf_counter() - started,
            comparison_ms=None,
            service_timings_ms={},
            accuracy_issues=("request_error=transport",),
            http_status=None,
            error_message="The deployed review service could not be reached.",
        )
    elapsed = perf_counter() - started
    if response.is_error:
        return AttemptResult(
            wall_seconds=elapsed,
            comparison_ms=None,
            service_timings_ms={},
            accuracy_issues=(f"http_status={response.status_code}",),
            http_status=response.status_code,
            error_message=parse_error_message(response.text),
        )
    missing_source_issues = tuple(
        "missing_source=" + source.casefold().replace(" ", "_")
        for source in ("Azure AI Document Intelligence", "Azure OpenAI")
        if source not in response.text
    )
    if case.live_expected_statuses is None:
        raise ValueError(f"Synthetic case {case.slug} does not define live smoke expectations")
    accuracy_issues = missing_source_issues + expected_status_issues(
        response.text, case.live_expected_statuses
    )
    comparison_ms, service_timings_ms = parse_report_metrics(response.text)
    return AttemptResult(
        wall_seconds=elapsed,
        comparison_ms=comparison_ms,
        service_timings_ms=service_timings_ms,
        accuracy_issues=accuracy_issues,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a synthetic live Azure smoke benchmark.")
    parser.add_argument("url", nargs="?", default=os.getenv("SERVICE_WEB_URI"))
    parser.add_argument(
        "--attempts",
        type=int,
        default=2,
        help="total requests including the first warm-up request",
    )
    parser.add_argument("--warm-target", type=float, default=5.0)
    parser.add_argument("--enforce-warm-target", action="store_true")
    parser.add_argument(
        "--fixture",
        action="append",
        choices=[case.slug for case in live_smoke_cases()],
        help="synthetic fixture to exercise; repeat the flag to run multiple fixtures",
    )
    parser.add_argument(
        "--upload-format",
        action="append",
        choices=tuple(UPLOAD_FORMATS),
        help="upload encoding to exercise; repeat the flag or omit it for PNG",
    )
    args = parser.parse_args()
    if not args.url:
        parser.error("provide the deployed URL or set SERVICE_WEB_URI")
    if args.attempts < 1:
        parser.error("--attempts must be at least 1")
    fixture_names = args.fixture or ["clean-equivalent"]
    upload_formats = args.upload_format or ["png"]

    overall_exit_code = 0
    with (
        tempfile.TemporaryDirectory(prefix="ttb-live-smoke-") as temp_dir,
        httpx.Client(timeout=40, follow_redirects=True) as client,
    ):
        for fixture_name in fixture_names:
            case = get_synthetic_case(fixture_name)
            source_png = Path(temp_dir) / f"{case.slug}.png"
            build_synthetic_label(source_png, case)
            for upload_format in upload_formats:
                upload = build_upload_artifact(
                    source_png,
                    Path(temp_dir),
                    case,
                    upload_format,
                )
                timings = [run_once(client, args.url, case, upload) for _ in range(args.attempts)]
                for index, attempt in enumerate(timings, start=1):
                    provider_timings = " ".join(
                        f"{name.casefold().replace(' ', '_')}_ms={elapsed_ms}"
                        for name, elapsed_ms in sorted(attempt.service_timings_ms.items())
                    )
                    comparison_ms = (
                        str(attempt.comparison_ms)
                        if attempt.comparison_ms is not None
                        else "unavailable"
                    )
                    issues = " ".join(
                        f"accuracy_issue={issue}" for issue in attempt.accuracy_issues
                    )
                    failure = (
                        f"http_status={attempt.http_status} error_message={attempt.error_message!r}"
                        if attempt.http_status != 200 or attempt.error_message
                        else ""
                    )
                    outcome = "PASS" if not attempt.accuracy_issues else "REVIEW"
                    print(
                        f"[{outcome}] fixture={case.slug} format={upload.format_name} "
                        f"attempt={index} wall_seconds={attempt.wall_seconds:.3f} "
                        f"comparison_ms={comparison_ms} "
                        f"{provider_timings} {failure} {issues}".rstrip()
                    )
                summary = summarize_attempts(timings, args.warm_target)
                target_met = summary.warm_target_pass_rate >= 0.9
                accuracy_met = summary.accuracy_pass_rate == 1.0
                comparison_summary = (
                    f"{summary.median_comparison_ms:.1f}"
                    if summary.median_comparison_ms is not None
                    else "unavailable"
                )
                provider_summary = " ".join(
                    f"{name.casefold().replace(' ', '_')}_median_ms={elapsed_ms:.1f}"
                    for name, elapsed_ms in sorted(summary.service_medians_ms.items())
                )
                print(
                    f"[SUMMARY] fixture={case.slug} format={upload.format_name} "
                    f"warm_attempts={summary.warm_attempts} "
                    f"median_wall_seconds={summary.median_wall_seconds:.3f} "
                    f"p90_wall_seconds={summary.p90_wall_seconds:.3f} "
                    f"median_comparison_ms={comparison_summary} "
                    f"accuracy_pass_rate={summary.accuracy_pass_rate:.3f} "
                    f"{provider_summary}".rstrip()
                )
                print(
                    f"[{'PASS' if target_met else 'REVIEW'}] fixture={case.slug} "
                    f"format={upload.format_name} "
                    f"warm_target_seconds={args.warm_target:.3f} "
                    f"warm_pass_rate={summary.warm_target_pass_rate:.3f}"
                )
                if not accuracy_met:
                    print(
                        f"[REVIEW] fixture={case.slug} format={upload.format_name} "
                        "synthetic_expected_outcomes_changed=true"
                    )
                if (args.enforce_warm_target and not target_met) or not accuracy_met:
                    overall_exit_code = 1
    return overall_exit_code


if __name__ == "__main__":
    raise SystemExit(main())
