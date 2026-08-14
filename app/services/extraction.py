from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol

from app.domain.models import ApplicationData, ExtractedLabel
from app.synthetic_cases import get_synthetic_case


class ExtractionError(RuntimeError):
    def __init__(self, user_message: str, *, category: str) -> None:
        super().__init__(category)
        self.user_message = user_message
        self.category = category


class Extractor(Protocol):
    async def extract(self, content: bytes, media_type: str) -> ExtractedLabel: ...


@dataclass(frozen=True, slots=True)
class DemoOnlyExtractor:
    async def extract(self, content: bytes, media_type: str) -> ExtractedLabel:
        del content, media_type
        raise ExtractionError(
            "Cloud extraction is not configured yet. Try the synthetic sample to review the "
            "complete comparison workflow.",
            category="extraction_not_configured",
        )


def build_extractor() -> Extractor:
    mode = os.getenv("TTB_EXTRACTION_MODE", "demo").strip().casefold()
    if mode == "demo":
        return DemoOnlyExtractor()
    if mode == "azure":
        from app.services.azure_extraction import AzureExtractor

        return AzureExtractor.from_environment()
    raise ExtractionError(
        "The extraction mode is invalid. Set TTB_EXTRACTION_MODE to demo or azure.",
        category="invalid_configuration",
    )


def synthetic_sample(case_slug: str = "clean-equivalent") -> tuple[ApplicationData, ExtractedLabel]:
    sample_case = get_synthetic_case(case_slug)
    return sample_case.application, sample_case.extracted
