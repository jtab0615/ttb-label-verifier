from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.synthetic_cases import SyntheticCase, live_smoke_cases  # noqa: E402
from scripts.run_live_smoke import build_synthetic_label  # noqa: E402


def generate_sample_labels(
    output_dir: Path,
    cases: tuple[SyntheticCase, ...],
) -> tuple[Path, ...]:
    output_dir.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []
    for case in cases:
        target = output_dir / f"{case.slug}.png"
        build_synthetic_label(target, case)
        generated.append(target)
    return tuple(generated)


def main() -> int:
    available_cases = live_smoke_cases()
    cases_by_slug = {case.slug: case for case in available_cases}
    parser = argparse.ArgumentParser(
        description="Generate the privacy-safe synthetic labels used by the live evaluation."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "build" / "sample-labels",
        help="destination directory (default: build/sample-labels)",
    )
    parser.add_argument(
        "--case",
        action="append",
        choices=tuple(cases_by_slug),
        help="case to generate; repeat this option or omit it to generate every case",
    )
    args = parser.parse_args()
    selected_cases = (
        tuple(cases_by_slug[slug] for slug in args.case) if args.case else available_cases
    )
    generated = generate_sample_labels(args.output_dir, selected_cases)
    for target, case in zip(generated, selected_cases, strict=True):
        print(
            f"[GENERATED] case={case.slug} "
            f"expected={case.expected_overall_status.value} path={target}"
        )
    print(f"Generated {len(generated)} synthetic label images in {args.output_dir}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
