from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.domain.models import CheckStatus  # noqa: E402
from app.domain.verification import verify_application  # noqa: E402
from app.synthetic_cases import synthetic_cases  # noqa: E402


def main() -> int:
    failures: list[str] = []
    for case in synthetic_cases():
        report = verify_application(case.application, case.extracted)
        field_statuses = {result.key: result.status for result in report.results}
        overall_ok = report.overall_status is case.expected_overall_status
        field_failures = [
            key
            for key, expected_status in case.expected_statuses.items()
            if field_statuses.get(key) is not expected_status
        ]
        marker = "PASS" if overall_ok and not field_failures else "FAIL"
        print(
            f"[{marker}] {case.slug}: "
            f"expected_overall={case.expected_overall_status.value} "
            f"actual_overall={report.overall_status.value}"
        )
        if field_failures:
            details = ", ".join(
                f"{key} expected={case.expected_statuses[key].value} "
                f"actual={field_statuses.get(key, CheckStatus.NOT_ASSESSED).value}"
                for key in field_failures
            )
            print(f"  field_drift={details}")
        if not overall_ok or field_failures:
            failures.append(case.slug)

    if failures:
        print(f"Accuracy review failed for {len(failures)} case(s): {', '.join(failures)}")
        return 1
    print(f"Accuracy review passed for {len(synthetic_cases())} deterministic cases.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
