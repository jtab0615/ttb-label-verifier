# Requirements-to-evidence matrix

This matrix traces the supplied take-home brief to implemented behavior,
evaluation evidence, and explicit boundaries. It separates what the prototype
demonstrates from what would require broader data, integration, or formal review.

| Brief need | Implementation and evidence | Status or boundary |
| --- | --- | --- |
| Compare application fields with label artwork | One FastAPI form accepts application values and one PNG, JPEG, WebP, or PDF; evidence cards show expected, found, status, and explanation per field. Reproducible live tooling renders all four formats, and validated WebP content is normalized in memory to PNG for consistent Azure-provider support. | Implemented for the supported single-label fields; cross-format evidence uses one clean synthetic label, not a claim about every encoder or document layout. |
| Brand name and class/type | Human-text normalization handles case, spacing, ordinary punctuation, state names, and conservative company suffixes; near matches route to human review. | Deterministic tests plus clean and class-typo live gates. |
| Alcohol content | Numeric comparison treats equivalent percent ABV and proof representations as equal while contradictory dual representations fail instead of selecting one value. | Deterministic tests, a dedicated synthetic contradiction image, and live clean cases. |
| Net contents | Quantity comparison normalizes supported volume units, including liters and milliliters. | Deterministic tests and live clean cases. |
| Producer/bottler name and address | Azure semantic extraction is reconciled with OCR anchored to explicit `distilled`, `bottled`, `produced`, `brewed`, or `imported by` wording. | Inline and two-column live layouts pass; this is not every possible operator statement. |
| Country of origin for imports | Optional application and extraction field plus field-specific `Product of`/`Made in` equivalence; official boundary traced to the [TTB labeling page](https://www.ttb.gov/regulated-commodities/beverage-alcohol/distilled-spirits/labeling) and [mandatory-information checklist](https://www.ttb.gov/system/files/images/labeling-ds/ds-labeling-checklist.pdf). | Single-country synthetic gate passes 10/10 live. This does not determine legal origin, cover mixed-origin products, or establish comprehensive import-label compliance. |
| Exact government warning | Wording, capitalization, numbering, and punctuation are checked deterministically against 27 CFR 16.21; supported bold/layout evidence is separate. | Exact punctuation mutation detected 10/10 live. Physical type size remains Not assessed without scale. |
| Beverage-type variation | Synthetic wine and malt-beverage examples exercise the brief's common brand, class/type, alcohol, net contents, producer/address, and warning fields. | Wine common-field gate passes 10/10 live and the malt-beverage case passes its bounded live gate; no comprehensive wine- or malt-specific rule claim. |
| Human-equivalent judgment | Obvious presentation differences can match; ambiguous similarity becomes human review instead of automatic pass. | Near-match class typo produced human review 10/10 live. |
| Result in about five seconds | Azure OCR and semantic extraction run concurrently; App Service uses Always On; the live runner reports warm median, p90, and provider timing. | The August 11 ten-fixture matrix completed 10/10 measured warm requests under five seconds with a 4.478-second median. A post-deployment five-warm clean sample completed 4/5 under five seconds with a 4.468-second median and 5.393-second maximum. Provider variability is retained; this is not an SLA. |
| Low-technical-comfort UX | Two-step form, one primary action, one-click no-upload Match/Mismatch/Human review examples, plain-language evidence, explicit core-field guidance, explicit decision-support boundary, preserved values on handled errors, and action-specific recovery guidance. | Deployed three-scenario browser rehearsal, native missing-file recovery, and 320-pixel responsive check pass. |
| Keyboard and non-color access | Skip link, semantic headings/landmarks, associated labels, visible focus, result/error focus, live progress status, reduced-motion handling, and icon-plus-text states. | Native Chrome skip-link check and deployed semantic, focus, 640/320-pixel reflow, target-size, and console checks pass. Native VoiceOver speech testing is still pending; comprehensive Section 508 certification is out of scope. |
| Error handling | File type/signature/size validation, differentiated 413/422/429/503 handled failures, independent provider deadlines that retain completed evidence, explicit partial-evidence disclosure, fixed user-facing errors, action-specific recovery guidance, a reproducible local error matrix, and smoke summaries that preserve handled failures. | Automated error and provider-timeout tests pass; unavailable evidence never becomes an automatic match. Unexpected runtime faults fall back to a bounded reviewer-facing state without logging exception text. |
| Azure environment | Native Python App Service, Azure AI Document Intelligence, Azure OpenAI, Application Insights, Log Analytics, managed identity, scoped roles, and Bicep/`azd`. | Deployed and verified. This is not an ATO, production, or FedRAMP claim. |
| Privacy-conscious prototype | Uploads stay in memory; no application database or storage account; telemetry excludes images, OCR text, and submitted values; dynamic responses use `no-store` and restrictive browser headers. | Architecture, live-resource, telemetry, and browser-header checks implemented; formal privacy/records review remains future work. |
| Public demonstration cost guard | Two concurrent cloud-backed reviews and 30 starts per rolling minute per runtime instance, provider timeouts, quota, and Azure budget alerts. | Implemented and tested as prototype safeguards; these are not enterprise edge protection or an automatic spending cap. |
| Source repository and setup | Project-contained code, tests, infrastructure, README, deployment guide, evaluation record, reviewer runbook, standalone ignore/archive boundaries, credential-free GitHub Actions gates, and a reproducible project-only bundle builder. | The [public project-only repository](https://github.com/jtab0615/ttb-label-verifier) is built from the validated archive. `python scripts/build_publication_bundle.py` keeps standalone CI and fails if internal workspace metadata leaks into the bundle. |
| Deployed URL | Public Azure App Service review environment with `/healthz`. | Implemented; resources incur cost until explicitly removed. |
| Batch uploads | Stakeholder-valued peak-season capability. | Deliberately deferred until single-label quality gates remain green. |
| Difficult photographs, glare, and perspective | Strong semantic degradation is routed to human review; one reproducible low-confidence case exists. | Recovery is a stretch goal. The prototype does not claim robust correction of all difficult images. |
| COLA integration | Brief explicitly describes a standalone proof of concept. | Not implemented; future integration would require separate architecture, security, records, privacy, and authorization work. |

## Current evidence floor

- One hundred automated tests, eight handled-error scenarios, and eleven
  deterministic synthetic cases.
- Live clean, mismatch, exact-warning, deterministic-review, provider-confidence,
  inline-operator, landscape-layout, wine, malt-beverage, imported-origin, and
  clean PNG/JPEG/WebP/PDF upload evidence.
- Managed-identity telemetry and infrastructure-as-code deployment.
- Deployed browser, responsive, required-file, result-focus, and native keyboard
  checks.
- Dated live security, privacy, cost, identity, retention, and resource-inventory
  review.

See [evaluation.md](evaluation.md) for dates, sample sizes, timings, early failed
trials, corrections, and the limits of each claim.
