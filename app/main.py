from __future__ import annotations

import asyncio
import io
import logging
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from time import monotonic, perf_counter
from typing import Annotated

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from PIL import Image, UnidentifiedImageError

from app.domain import ApplicationData, VerificationReport, verify_application
from app.services import ExtractionError, build_extractor, synthetic_sample

LOGGER = logging.getLogger("ttb_label_verifier")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = Jinja2Templates(directory=PROJECT_ROOT / "app" / "templates")
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
MAX_REVIEWS_PER_MINUTE = 30
MAX_CONCURRENT_REVIEWS = 2
EXTRACTION_SLOT_WAIT_SECONDS = 0.05
SAMPLE_SCENARIOS = (
    ("clean-equivalent", "Match example"),
    ("different-brand", "Mismatch example"),
    ("low-confidence", "Human review example"),
)
SAMPLE_SCENARIO_SLUGS = frozenset(slug for slug, _ in SAMPLE_SCENARIOS)
UNEXPECTED_REVIEW_ERROR = (
    "The review service hit an unexpected problem. Try again shortly or inspect the label manually."
)
ALLOWED_MEDIA_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "application/pdf",
}
STATIC_DIR = PROJECT_ROOT / "app" / "static"


@dataclass(frozen=True, slots=True)
class ErrorPresentation:
    title: str
    message: str
    guidance: str


class SlidingWindowRateLimiter:
    """Bound cloud-backed review starts without retaining requester identifiers."""

    def __init__(
        self,
        limit: int,
        window_seconds: float,
        *,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self._limit = limit
        self._window_seconds = window_seconds
        self._clock = clock
        self._starts: deque[float] = deque()
        self._lock = Lock()

    def allow(self) -> bool:
        now = self._clock()
        cutoff = now - self._window_seconds
        with self._lock:
            while self._starts and self._starts[0] <= cutoff:
                self._starts.popleft()
            if len(self._starts) >= self._limit:
                return False
            self._starts.append(now)
            return True


_REVIEW_RATE_LIMITER = SlidingWindowRateLimiter(MAX_REVIEWS_PER_MINUTE, 60)
_EXTRACTION_SLOTS = asyncio.Semaphore(MAX_CONCURRENT_REVIEWS)


app = FastAPI(
    title="TTB Label Verifier",
    description="Human-in-the-loop alcohol label verification prototype",
    version="0.1.0",
)
app.mount("/static", StaticFiles(directory=PROJECT_ROOT / "app" / "static"), name="static")


@app.middleware("http")
async def add_security_and_privacy_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; "
        "img-src 'self' data:; object-src 'none'; script-src 'self'; style-src 'self'; "
        "connect-src 'self'"
    )
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Permissions-Policy"] = "camera=(), geolocation=(), microphone=()"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    if not request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/healthz", include_in_schema=False)
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return _render(request)


@app.post("/sample", response_class=HTMLResponse)
async def sample(
    request: Request,
    case_slug: Annotated[str, Form()] = "clean-equivalent",
) -> HTMLResponse:
    started = perf_counter()
    selected_slug = case_slug if case_slug in SAMPLE_SCENARIO_SLUGS else "clean-equivalent"
    application, extracted = synthetic_sample(selected_slug)
    report = verify_application(
        application,
        extracted,
        elapsed_ms=round((perf_counter() - started) * 1000),
    )
    return _render(
        request,
        application=application,
        report=report,
        sample_used=True,
        sample_slug=selected_slug,
    )


@app.post("/verify", response_class=HTMLResponse)
async def verify(
    request: Request,
    label_file: Annotated[UploadFile, File()],
    beverage_type: Annotated[str, Form()],
    brand_name: Annotated[str, Form()],
    class_type: Annotated[str, Form()],
    alcohol_content: Annotated[str, Form()],
    net_contents: Annotated[str, Form()],
    producer_name: Annotated[str, Form()] = "",
    producer_address: Annotated[str, Form()] = "",
    country_of_origin: Annotated[str, Form()] = "",
) -> HTMLResponse:
    application = ApplicationData(
        beverage_type=beverage_type.strip(),
        brand_name=brand_name.strip(),
        class_type=class_type.strip(),
        alcohol_content=alcohol_content.strip(),
        net_contents=net_contents.strip(),
        producer_name=producer_name.strip(),
        producer_address=producer_address.strip(),
        country_of_origin=country_of_origin.strip(),
    )
    extraction_slot_acquired = False
    try:
        content, media_type = await _read_upload(label_file)
        if not _REVIEW_RATE_LIMITER.allow():
            raise ExtractionError(
                "This public review environment has reached its short-term request limit.",
                category="rate_limited",
            )
        try:
            await asyncio.wait_for(
                _EXTRACTION_SLOTS.acquire(), timeout=EXTRACTION_SLOT_WAIT_SECONDS
            )
        except TimeoutError as exc:
            raise ExtractionError(
                "The public review environment is already processing other labels.",
                category="service_busy",
            ) from exc
        extraction_slot_acquired = True
        started = perf_counter()
        if media_type == "image/webp":
            content, media_type = await asyncio.to_thread(_normalize_webp_for_extraction, content)
        extractor = build_extractor()
        extracted = await extractor.extract(content, media_type)
        elapsed_ms = round((perf_counter() - started) * 1000)
        report = verify_application(application, extracted, elapsed_ms=elapsed_ms)
        LOGGER.info(
            "verification_complete source=%s elapsed_ms=%s overall=%s checks=%s timings=%s",
            extracted.source,
            elapsed_ms,
            report.overall_status,
            len(report.results),
            dict(extracted.service_timings_ms),
        )
        return _render(request, application=application, report=report)
    except ExtractionError as exc:
        LOGGER.warning("verification_failed category=%s", exc.category)
        response = _render(
            request,
            application=application,
            error=_error_presentation(exc.category, exc.user_message),
            status_code=_status_code_for_error(exc.category),
        )
        retry_after = _retry_after_for_error(exc.category)
        if retry_after is not None:
            response.headers["Retry-After"] = retry_after
        return response
    except Exception as exc:
        LOGGER.error(
            "verification_failed category=unexpected_runtime_error error_type=%s",
            type(exc).__name__,
        )
        return _render(
            request,
            application=application,
            error=_error_presentation("unexpected_runtime_error", UNEXPECTED_REVIEW_ERROR),
            status_code=503,
        )
    finally:
        if extraction_slot_acquired:
            _EXTRACTION_SLOTS.release()
        await label_file.close()


async def _read_upload(label_file: UploadFile) -> tuple[bytes, str]:
    media_type = (label_file.content_type or "").casefold()
    if media_type not in ALLOWED_MEDIA_TYPES:
        raise ExtractionError(
            "Choose a PNG, JPEG, WebP, or PDF label file.",
            category="unsupported_media_type",
        )
    content = await label_file.read(MAX_UPLOAD_BYTES + 1)
    if not content:
        raise ExtractionError("The selected file is empty.", category="empty_upload")
    if len(content) > MAX_UPLOAD_BYTES:
        raise ExtractionError(
            "The selected file is larger than 10 MB. Use a smaller image or PDF.",
            category="upload_too_large",
        )
    if not _matches_declared_media_type(content, media_type):
        raise ExtractionError(
            "The file contents do not match the selected PNG, JPEG, WebP, or PDF format.",
            category="file_signature_mismatch",
        )
    return content, media_type


def _matches_declared_media_type(content: bytes, media_type: str) -> bool:
    if media_type == "image/png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if media_type == "image/jpeg":
        return content.startswith(b"\xff\xd8\xff")
    if media_type == "image/webp":
        return len(content) >= 12 and content.startswith(b"RIFF") and content[8:12] == b"WEBP"
    if media_type == "application/pdf":
        return b"%PDF-" in content[:1024]
    return False


def _normalize_webp_for_extraction(content: bytes) -> tuple[bytes, str]:
    try:
        with Image.open(io.BytesIO(content)) as image:
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ExtractionError(
                    "The WebP image dimensions are too large. Use a smaller label image.",
                    category="upload_too_large",
                )
            image.load()
            normalized = image.convert("RGB")
            buffer = io.BytesIO()
            normalized.save(buffer, format="PNG", optimize=True)
    except ExtractionError:
        raise
    except (Image.DecompressionBombError, UnidentifiedImageError, OSError, ValueError) as exc:
        raise ExtractionError(
            "The WebP file could not be read. Choose a valid label image.",
            category="file_signature_mismatch",
        ) from exc
    normalized_content = buffer.getvalue()
    if len(normalized_content) > MAX_UPLOAD_BYTES:
        raise ExtractionError(
            "The converted WebP image is larger than 10 MB. Use a smaller label image.",
            category="upload_too_large",
        )
    return normalized_content, "image/png"


def _status_code_for_error(category: str) -> int:
    if category == "rate_limited":
        return 429
    if category == "upload_too_large":
        return 413
    if category in {
        "azure_configuration_invalid",
        "azure_configuration_missing",
        "azure_services_unavailable",
        "azure_timeout",
        "extraction_not_configured",
        "invalid_configuration",
        "service_busy",
    }:
        return 503
    return 422


def _retry_after_for_error(category: str) -> str | None:
    if category == "rate_limited":
        return "60"
    if category == "service_busy":
        return "2"
    return None


def _error_presentation(category: str, user_message: str) -> ErrorPresentation:
    if category in {
        "unsupported_media_type",
        "empty_upload",
        "file_signature_mismatch",
        "upload_too_large",
    }:
        return ErrorPresentation(
            title="Check the selected file.",
            message=user_message,
            guidance=(
                "Choose one PNG, JPEG, WebP, or PDF under 10 MB, then submit again. "
                "Your application values are still filled in below."
            ),
        )
    if category in {"rate_limited", "service_busy"}:
        return ErrorPresentation(
            title="The public review service is busy.",
            message=user_message,
            guidance=(
                "Wait briefly and submit again, or inspect the label manually if the service "
                "does not recover. Your application values are still filled in below."
            ),
        )
    if category in {
        "azure_configuration_invalid",
        "azure_configuration_missing",
        "extraction_not_configured",
        "invalid_configuration",
    }:
        return ErrorPresentation(
            title="The review service is not ready.",
            message=user_message,
            guidance=(
                "Use the synthetic sample to show the complete workflow, or inspect the "
                "label manually until cloud extraction is configured."
            ),
        )
    return ErrorPresentation(
        title="The review service needs human fallback.",
        message=user_message,
        guidance=(
            "Wait a moment and try again, or inspect the label manually if the service "
            "does not recover. Your application values are still filled in below."
        ),
    )


def _static_asset_url(filename: str) -> str:
    asset_path = STATIC_DIR / filename
    version = asset_path.stat().st_mtime_ns
    return f"/static/{filename}?v={version}"


def _render(
    request: Request,
    *,
    application: ApplicationData | None = None,
    report: VerificationReport | None = None,
    error: ErrorPresentation | None = None,
    status_code: int = 200,
    sample_used: bool = False,
    sample_slug: str | None = None,
) -> HTMLResponse:
    context = {
        "request": request,
        "application": application,
        "report": report,
        "error": error,
        "sample_used": sample_used,
        "sample_slug": sample_slug,
        "sample_scenarios": SAMPLE_SCENARIOS,
        "favicon_url": _static_asset_url("favicon.svg"),
        "styles_url": _static_asset_url("styles.css"),
        "script_url": _static_asset_url("app.js"),
    }
    return TEMPLATES.TemplateResponse(
        request=request,
        name="index.html",
        context=context,
        status_code=status_code,
    )
