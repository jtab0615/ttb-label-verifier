from __future__ import annotations

import html
import re
import sys
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import app.main as main  # noqa: E402
from app.domain.models import ExtractedLabel  # noqa: E402
from app.services import ExtractionError  # noqa: E402

ERROR_ALERT_PATTERN = re.compile(
    r"<section[^>]*data-error-alert[^>]*>.*?<span>(?P<message>.*?)</span>",
    re.IGNORECASE | re.DOTALL,
)
ERROR_GUIDANCE_PATTERN = re.compile(
    r"<p[^>]*id=\"error-guidance\"[^>]*>(?P<guidance>.*?)</p>",
    re.IGNORECASE | re.DOTALL,
)
BASE_FORM_DATA = {
    "beverage_type": "Distilled spirits",
    "brand_name": "ERROR MATRIX BRAND",
    "class_type": "Bourbon Whiskey",
    "alcohol_content": "45%",
    "net_contents": "750 mL",
    "producer_name": "Error Matrix Distilling Company",
    "producer_address": "Louisville, Kentucky",
}
VALID_PNG = b"\x89PNG\r\n\x1a\nsynthetic"


@dataclass(frozen=True, slots=True)
class ErrorScenario:
    slug: str
    expected_status: int
    expected_title: str
    expected_message: str
    expected_guidance: str
    patcher: Callable[[], AbstractContextManager[object]]
    filename: str = "label.png"
    content: bytes = VALID_PNG
    content_type: str = "image/png"
    forbidden_text: str | None = None


@dataclass(frozen=True, slots=True)
class ErrorScenarioResult:
    slug: str
    http_status: int
    error_title: str | None
    error_message: str | None
    error_guidance: str | None
    preserved_brand_name: bool
    leaked_forbidden_text: bool
    ok: bool


class _FailingExtractor:
    def __init__(
        self,
        *,
        user_message: str | None = None,
        category: str | None = None,
        runtime_error: Exception | None = None,
    ) -> None:
        self._user_message = user_message
        self._category = category
        self._runtime_error = runtime_error

    async def extract(self, content: bytes, media_type: str) -> ExtractedLabel:
        del content, media_type
        if self._runtime_error is not None:
            raise self._runtime_error
        assert self._user_message is not None
        assert self._category is not None
        raise ExtractionError(self._user_message, category=self._category)


def parse_error_message(response_html: str) -> str | None:
    match = ERROR_ALERT_PATTERN.search(response_html)
    if match is None:
        return None
    plain_text = re.sub(r"<[^>]+>", " ", html.unescape(match.group("message")))
    collapsed = re.sub(r"\s+", " ", plain_text).strip()
    return collapsed or None


def parse_error_guidance(response_html: str) -> str | None:
    match = ERROR_GUIDANCE_PATTERN.search(response_html)
    if match is None:
        return None
    plain_text = re.sub(r"<[^>]+>", " ", html.unescape(match.group("guidance")))
    collapsed = re.sub(r"\s+", " ", plain_text).strip()
    return collapsed or None


def error_scenarios() -> tuple[ErrorScenario, ...]:
    return (
        ErrorScenario(
            slug="unsupported-media-type",
            expected_status=422,
            expected_title="Check the selected file.",
            expected_message="Choose a PNG, JPEG, WebP, or PDF label file.",
            expected_guidance=(
                "Choose one PNG, JPEG, WebP, or PDF under 10 MB, then submit again. "
                "Your application values are still filled in below."
            ),
            patcher=nullcontext,
            filename="label.txt",
            content=b"not an image",
            content_type="text/plain",
        ),
        ErrorScenario(
            slug="empty-upload",
            expected_status=422,
            expected_title="Check the selected file.",
            expected_message="The selected file is empty.",
            expected_guidance=(
                "Choose one PNG, JPEG, WebP, or PDF under 10 MB, then submit again. "
                "Your application values are still filled in below."
            ),
            patcher=nullcontext,
            content=b"",
        ),
        ErrorScenario(
            slug="oversized-upload",
            expected_status=413,
            expected_title="Check the selected file.",
            expected_message="The selected file is larger than 10 MB. Use a smaller image or PDF.",
            expected_guidance=(
                "Choose one PNG, JPEG, WebP, or PDF under 10 MB, then submit again. "
                "Your application values are still filled in below."
            ),
            patcher=lambda: patch.object(main, "MAX_UPLOAD_BYTES", 4),
            content=b"12345",
        ),
        ErrorScenario(
            slug="file-signature-mismatch",
            expected_status=422,
            expected_title="Check the selected file.",
            expected_message=(
                "The file contents do not match the selected PNG, JPEG, WebP, or PDF format."
            ),
            expected_guidance=(
                "Choose one PNG, JPEG, WebP, or PDF under 10 MB, then submit again. "
                "Your application values are still filled in below."
            ),
            patcher=nullcontext,
            content=b"not really a png",
        ),
        ErrorScenario(
            slug="extraction-not-configured",
            expected_status=503,
            expected_title="The review service is not ready.",
            expected_message=(
                "Cloud extraction is not configured yet. Try the synthetic sample to review "
                "the complete comparison workflow."
            ),
            expected_guidance=(
                "Use the synthetic sample to show the complete workflow, or inspect the "
                "label manually until cloud extraction is configured."
            ),
            patcher=lambda: patch.object(
                main,
                "build_extractor",
                lambda: _FailingExtractor(
                    user_message=(
                        "Cloud extraction is not configured yet. Try the synthetic sample "
                        "to review the complete comparison workflow."
                    ),
                    category="extraction_not_configured",
                ),
            ),
        ),
        ErrorScenario(
            slug="azure-services-unavailable",
            expected_status=503,
            expected_title="The review service needs human fallback.",
            expected_message=(
                "The label-reading services are temporarily unavailable. Try again shortly."
            ),
            expected_guidance=(
                "Wait a moment and try again, or inspect the label manually if the service "
                "does not recover. Your application values are still filled in below."
            ),
            patcher=lambda: patch.object(
                main,
                "build_extractor",
                lambda: _FailingExtractor(
                    user_message=(
                        "The label-reading services are temporarily unavailable. Try again shortly."
                    ),
                    category="azure_services_unavailable",
                ),
            ),
        ),
        ErrorScenario(
            slug="azure-timeout",
            expected_status=503,
            expected_title="The review service needs human fallback.",
            expected_message=(
                "The label review took too long. Try again or inspect the label manually."
            ),
            expected_guidance=(
                "Wait a moment and try again, or inspect the label manually if the service "
                "does not recover. Your application values are still filled in below."
            ),
            patcher=lambda: patch.object(
                main,
                "build_extractor",
                lambda: _FailingExtractor(
                    user_message=(
                        "The label review took too long. Try again or inspect the label manually."
                    ),
                    category="azure_timeout",
                ),
            ),
        ),
        ErrorScenario(
            slug="unexpected-runtime-error",
            expected_status=503,
            expected_title="The review service needs human fallback.",
            expected_message=main.UNEXPECTED_REVIEW_ERROR,
            expected_guidance=(
                "Wait a moment and try again, or inspect the label manually if the service "
                "does not recover. Your application values are still filled in below."
            ),
            patcher=lambda: patch.object(
                main,
                "build_extractor",
                lambda: _FailingExtractor(
                    runtime_error=RuntimeError("sensitive label text should not be logged")
                ),
            ),
            forbidden_text="sensitive label text should not be logged",
        ),
    )


def run_error_matrix() -> list[ErrorScenarioResult]:
    results: list[ErrorScenarioResult] = []
    with TestClient(main.app) as client:
        for scenario in error_scenarios():
            with scenario.patcher():
                response = client.post(
                    "/verify",
                    data=BASE_FORM_DATA,
                    files={
                        "label_file": (
                            scenario.filename,
                            scenario.content,
                            scenario.content_type,
                        )
                    },
                )
            error_message = parse_error_message(response.text)
            error_guidance = parse_error_guidance(response.text)
            preserved_brand_name = BASE_FORM_DATA["brand_name"] in response.text
            leaked_forbidden_text = (
                scenario.forbidden_text in response.text
                if scenario.forbidden_text is not None
                else False
            )
            ok = (
                response.status_code == scenario.expected_status
                and scenario.expected_title in response.text
                and error_message == scenario.expected_message
                and error_guidance == scenario.expected_guidance
                and preserved_brand_name
                and not leaked_forbidden_text
            )
            results.append(
                ErrorScenarioResult(
                    slug=scenario.slug,
                    http_status=response.status_code,
                    error_title=scenario.expected_title
                    if scenario.expected_title in response.text
                    else None,
                    error_message=error_message,
                    error_guidance=error_guidance,
                    preserved_brand_name=preserved_brand_name,
                    leaked_forbidden_text=leaked_forbidden_text,
                    ok=ok,
                )
            )
    return results


def main_cli() -> int:
    overall_ok = True
    for result, scenario in zip(run_error_matrix(), error_scenarios(), strict=True):
        outcome = "PASS" if result.ok else "FAIL"
        print(
            f"[{outcome}] scenario={result.slug} "
            f"http_status={result.http_status} "
            f"preserved_brand_name={str(result.preserved_brand_name).lower()} "
            f"leaked_forbidden_text={str(result.leaked_forbidden_text).lower()} "
            f"error_title={result.error_title!r} "
            f"error_message={result.error_message!r} "
            f"error_guidance={result.error_guidance!r}"
        )
        if (
            result.http_status != scenario.expected_status
            or result.error_title != scenario.expected_title
            or result.error_message != scenario.expected_message
            or result.error_guidance != scenario.expected_guidance
        ):
            overall_ok = False
        if not result.preserved_brand_name or result.leaked_forbidden_text:
            overall_ok = False
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main_cli())
