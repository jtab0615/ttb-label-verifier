# Reviewer demonstration runbook

## What to communicate

This is a deployed decision-support prototype for comparing one alcohol-label
application with one label image or PDF. It makes supported matches, differences,
and uncertainty visible to a reviewer. It does not approve a label, replace an
agent's judgment, establish an authorization to operate, or claim FedRAMP or
production readiness.

- Live application: <https://ttb-label-nbdafljkb3gwi.azurewebsites.net/>
- Public source: <https://github.com/jtab0615/ttb-label-verifier>

The strongest design decision is the boundary between AI and deterministic
rules. Azure AI Document Intelligence supplies OCR and layout evidence while
Azure OpenAI structures human-equivalent fields. Those services run concurrently.
Ordinary code performs field normalization, quantity equivalence, exact
government-warning checks, and final status decisions. Low confidence or missing
corroboration becomes human review, never an automatic pass.

## Ten minutes before the review

1. Open the [deployed review URL](https://ttb-label-nbdafljkb3gwi.azurewebsites.net/)
   and confirm the styled page loads.
2. Open `/healthz` in a separate tab and confirm `{"status":"ok"}`.
3. Select **Match example** once so the result-focus behavior is ready.
4. Manually use Tab and Enter to confirm the skip link reaches the main content.
5. From the project directory, run one synthetic live check:

   ```bash
   python scripts/run_live_smoke.py \
     https://ttb-label-nbdafljkb3gwi.azurewebsites.net \
     --attempts 2 --fixture clean-equivalent \
     --upload-format png --upload-format jpeg \
     --upload-format webp --upload-format pdf
   ```

6. Use synthetic material only. Do not upload a real application or private
   label during the demonstration.

## Seven-minute demonstration

### 1. Frame the problem — 45 seconds

Alcohol-label review combines transcription, human-equivalent comparisons,
numeric equivalence, exact statutory wording, formatting evidence, and reviewer
judgment. The prototype reduces repetitive comparison work while keeping the
decision and uncertainty visible.

### 2. Show the reviewer workflow — 90 seconds

Use **Match example**, **Mismatch example**, and **Human review example**. Point
out that a nontechnical reviewer can see all three decision states without
uploading any data. Then orient them to application values first, artwork second,
and one evidence card per decision. Call out the explicit statement that the
tool does not approve a label.

### 3. Explain the decisions — 90 seconds

Show capitalization and punctuation normalization, `45%` versus `90 Proof`, and
`750 mL` versus `0.75 L`. Then show that the government-warning text is checked
exactly against 27 CFR 16.21. Physical type size is **Not assessed** because an
ordinary image does not provide reliable physical scale.

### 4. Show live AI evidence — 60 seconds

Run the two-attempt live smoke command. Explain that the first request is treated
as warm-up and the summary reports warm median, p90, provider timings, expected
outcome drift, and handled service failures. Do not describe the observed
sub-five-second result as an SLA. The latest cross-fixture sweep preserved all
expected decisions but missed the latency gate, so do not claim that current
performance is consistently under five seconds.

### 5. Explain architecture and controls — 75 seconds

Describe the single FastAPI application, concurrent Azure providers, deterministic
verification engine, managed identity, Bicep infrastructure, short-retention
telemetry, in-memory uploads, and absence of a storage account or database. Logs
contain bounded timing, outcome, provider, and error-category data—not images,
OCR text, or submitted values. File signatures, dynamic-response `no-store`,
browser security headers, and bounded in-process rate/concurrency controls reduce
prototype risk without being presented as production edge security.

### 6. Close with evidence and boundaries — 60 seconds

The deterministic suite contains eleven synthetic cases and the automated suite
contains one hundred tests, plus eight reproducible handled-error scenarios. Live
gates cover clean matches, mismatches, exact warning punctuation, human-review
behavior, degraded evidence, inline operator layout, a landscape two-column
geometry, wine and malt-beverage common fields, one imported country-of-origin
layout, and the four advertised upload formats on a clean synthetic label. This
is credible prototype evidence, not a claim about all real labels.

## Evidence to cite

| Evidence | Observed result |
| --- | --- |
| Earlier clean baseline gate | 10/10 expected outcomes; 10/10 under five seconds |
| Warning punctuation mutation | 10/10 detected; 10/10 under five seconds |
| Near-match class typo | 10/10 human review; 9/10 under five seconds |
| Degraded semantic region | 10/10 all six semantic fields stayed in review |
| Landscape two-column label | 10/10 expected outcomes; 9/10 under five seconds |
| Wine common fields | 10/10 expected outcomes; 10/10 under five seconds |
| Imported country of origin | 10/10 expected outcomes; 10/10 under five seconds |
| Malt-beverage common fields | Exact candidate returned 2/2 intended Match results; measured warm request 4.505 seconds |
| Exact-candidate upload formats | PNG, JPEG, and PDF returned 2/2 complete intended results each; WebP returned 3/3 complete results on reachable post-deployment requests; measured warm times were 4.725, 4.554, 4.665, and 5.985 seconds respectively |
| August 11 ten-fixture matrix | 20/20 intended outcomes; 10/10 measured warm requests under five seconds; 4.478-second median |
| Post-final-UX clean sample | 5/5 intended warm outcomes; 4/5 under five seconds; 4.468-second median; 5.393-second maximum |
| Contradictory `45% (80 Proof)` | Correctly changed from reproduced false Match to Mismatch; post-deployment warm check 4.554 seconds |
| Browser accessibility | Same-origin assets, labels, result focus, native upload validation, 640/320-pixel reflow, reduced motion, no console errors |

Full conditions and provider timing are in [evaluation.md](evaluation.md).
The take-home traceability view is in
[requirements-evidence.md](requirements-evidence.md).
The dated control review is in
[security-privacy-cost-review.md](security-privacy-cost-review.md).

## If a service is slow or unavailable

- Keep the error visible; it is part of the human-review safety story.
- Do not repeatedly submit or reinterpret an error as a decision.
- Use the deterministic synthetic sample to continue the workflow explanation.
- Refer to the recorded live gates and state exactly what was previously
  measured.
- A cold deployment has taken materially longer than five seconds. Always On and
  a pre-review warm-up reduce that risk but do not create a latency guarantee.

## Likely reviewer questions

**Why use AI at all?** OCR and semantic structuring handle presentation variation.
Deterministic code retains legal-text and final-decision authority.

**How do you control hallucination or low confidence?** Important semantic values
must be corroborated by high-confidence OCR before a low model score can reach
the decision threshold. Missing or conflicting evidence routes to human review.

**What happens to uploaded labels?** The prototype processes them in memory and
does not provision application storage. Telemetry is deliberately bounded.

**Why Azure?** It provides relevant managed services, managed identity, monitoring,
and reproducible infrastructure as code. That deployment choice is not a claim
of government authorization or production compliance.

**Why no batch upload?** Single-label correctness, clear reviewer UX, latency,
error handling, and reproducible evidence were prioritized. Batch processing and
difficult-image recovery remain stretch work.

**What would come next?** Evaluate approved, representative, privacy-safe label
shapes; add field-level confidence and scale metadata; complete assistive-
technology testing; add CI deployment gates; and conduct security, privacy,
records, and authorization reviews appropriate to the intended environment.
