from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

SERVICE_TIMING_LABELS = {
    "document_intelligence": "Azure AI Document Intelligence",
    "azure_openai": "Azure OpenAI",
}


class CheckStatus(StrEnum):
    MATCH = "match"
    REVIEW = "review"
    MISMATCH = "mismatch"
    NOT_ASSESSED = "not_assessed"

    @property
    def label(self) -> str:
        return {
            self.MATCH: "Match",
            self.REVIEW: "Needs human review",
            self.MISMATCH: "Mismatch",
            self.NOT_ASSESSED: "Not assessed",
        }[self]


@dataclass(frozen=True, slots=True)
class ApplicationData:
    beverage_type: str
    brand_name: str
    class_type: str
    alcohol_content: str
    net_contents: str
    producer_name: str = ""
    producer_address: str = ""
    country_of_origin: str = ""


@dataclass(frozen=True, slots=True)
class WarningEvidence:
    text: str | None
    header_text: str | None
    header_bold: bool | None
    body_bold: bool | None
    continuous_paragraph: bool | None
    separate_from_other_text: bool | None
    confidence: float | None = None
    analysis_available: bool = True


@dataclass(frozen=True, slots=True)
class ExtractedLabel:
    brand_name: str | None
    class_type: str | None
    alcohol_content: str | None
    net_contents: str | None
    producer_name: str | None = None
    producer_address: str | None = None
    country_of_origin: str | None = None
    warning: WarningEvidence | None = None
    confidence: float | None = None
    source: str = "unknown"
    service_timings_ms: tuple[tuple[str, int], ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class FieldResult:
    key: str
    label: str
    status: CheckStatus
    expected: str
    found: str
    explanation: str


@dataclass(frozen=True, slots=True)
class ServiceTiming:
    key: str
    label: str
    elapsed_ms: int


@dataclass(frozen=True, slots=True)
class VerificationReport:
    overall_status: CheckStatus
    results: tuple[FieldResult, ...] = field(default_factory=tuple)
    elapsed_ms: int | None = None
    extraction_source: str = "unknown"
    service_timings_ms: tuple[tuple[str, int], ...] = field(default_factory=tuple)

    @property
    def summary(self) -> str:
        return {
            CheckStatus.MATCH: "All supported checks match the application.",
            CheckStatus.REVIEW: "One or more checks need a person to confirm the evidence.",
            CheckStatus.MISMATCH: "One or more supported checks do not match.",
            CheckStatus.NOT_ASSESSED: "The submitted evidence could not be assessed.",
        }[self.overall_status]

    @property
    def service_timings(self) -> tuple[ServiceTiming, ...]:
        return tuple(
            ServiceTiming(
                key=key,
                label=SERVICE_TIMING_LABELS.get(key, key.replace("_", " ").title()),
                elapsed_ms=elapsed_ms,
            )
            for key, elapsed_ms in self.service_timings_ms
        )

    @property
    def has_partial_cloud_evidence(self) -> bool:
        provider_keys = {key for key, _ in self.service_timings_ms}
        expected = {"document_intelligence", "azure_openai"}
        return bool(provider_keys) and provider_keys < expected
