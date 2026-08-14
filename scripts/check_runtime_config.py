from __future__ import annotations

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.azure_extraction import AzureExtractionSettings  # noqa: E402
from app.services.extraction import ExtractionError  # noqa: E402


def main() -> int:
    mode = os.getenv("TTB_EXTRACTION_MODE", "demo").strip().casefold()
    if mode == "demo":
        print("[PASS] Demo mode requires no external credentials.")
        return 0
    if mode != "azure":
        print("[FAIL] TTB_EXTRACTION_MODE must be demo or azure.")
        return 1
    try:
        settings = AzureExtractionSettings.from_environment()
    except ExtractionError as exc:
        print(f"[FAIL] Azure runtime configuration: {exc.category}")
        return 1
    authentication = (
        "local keys" if settings.document_key or settings.openai_key else "managed identity"
    )
    print(f"[PASS] Azure runtime configuration is complete; authentication={authentication}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
