# Final GS-14 evidence brief

## Candidate identity

- Date frozen: Friday, August 14, 2026
- Branch: `codex/ttb-final-candidate`
- Exact reviewed application/deployment commit: `5f78ea1` (`feat(ttb): verify malt and supported upload formats`)
- Deployed review URL: <https://ttb-label-nbdafljkb3gwi.azurewebsites.net/>
- Public project-only source: <https://github.com/jtab0615/ttb-label-verifier>
- Azure environment: `ttb-review`
- Azure resource group: `rg-ttb-label-ttb-review`

On August 13, 2026, a clean isolated clone was synced, validated, and used for
application-only deployments. The first realigned the public review app after
the live site was found to still be serving older example-button CSS. The final
deployment used an exact tracked archive of commit `5f78ea1` to add a
malt-beverage common-field case and correct WebP provider interoperability.

Later branch commits add only dated evidence-freeze updates and do not change
the deployed application behavior. The live review URL therefore corresponds to
the reviewed application commit `5f78ea1`.

## What this prototype demonstrates

TTB Label Verifier is a single-label decision-support prototype for comparing
one alcohol-label application with one label image or PDF. It keeps AI in an
evidence-extraction role and keeps final decisions deterministic:

- Azure AI Document Intelligence provides OCR and layout evidence.
- Azure OpenAI structures semantic fields from the same label.
- Ordinary Python comparison rules decide Match, Mismatch, Needs human review,
  and Not assessed outcomes.
- Exact 27 CFR 16.21 warning wording is validated deterministically.
- Missing, contradictory, or low-confidence evidence becomes human review,
  never an automatic pass.

The prototype is intentionally reviewer-first: one primary review action, three
no-upload example paths, plain-language evidence cards, bounded handled errors,
and no retained upload storage.

## Architecture and tradeoffs

- One native Python FastAPI app on Azure App Service keeps the deployed shape
  simple for a low-technical-comfort reviewer.
- Managed identity is used in Azure; local keys remain optional and ignored.
- Uploads stay in memory. No storage account or database is provisioned.
- Telemetry is bounded to timing, outcome, provider, and error-category data.
- Dynamic responses use `Cache-Control: no-store` and explicit browser security
  headers.
- The prototype proves the single-label core only. Batch upload and difficult
  image recovery remain stretch work by design.

## Reproducible validation evidence

The August 13 finalization gate passed from the clean isolated clone on Python
3.12 with no Azure credentials:

- `python -m pytest -q`: 100 passed
- `python scripts/run_accuracy_review.py`: 11 deterministic cases passed
- `python scripts/run_error_matrix.py`: 8 handled-error scenarios passed
- `python scripts/check_runtime_config.py`: passed
- `python scripts/check_evidence_claims.py`: passed
- `python scripts/generate_sample_labels.py`: 11 synthetic fixtures generated
- `python scripts/validation/validate-workspace.py`: passed for 665 tracked files

Earlier August 13 isolated-clone audits at the pre-extension candidate recorded
94 passing tests, 10 deterministic cases, and 8 handled-error scenarios. Those
historical counts remain in the detailed evaluation record; 100/11/8 is the
current executable evidence floor.

On Friday, August 14, 2026, a pre-deadline release audit reran the same clean
isolated-clone validation stack with the same 100/11/8 counts and passing
runtime, evidence-claim, fixture-generation, and workspace-validation checks.
This preserved one more current executable evidence point without changing the
candidate source or deployment.

The same clean clone also rechecked the local reviewer path:

- Match, Mismatch, and Human review examples moved focus to the result
  `SECTION` with `aria-labelledby="results-title"`, `tabindex="-1"`, and
  `data-results`.
- Native missing-file submission focused the file input with the browser's
  `Please select a file.` message.
- A 320-by-844 viewport kept a 288-pixel main content column with no horizontal
  overflow.
- All three example buttons measured at the intended 48-pixel minimum height.
- The local browser console remained free of warnings and errors.

## Live deployment evidence

The finalization pass first tested the advertised formats against the preceding
deployment. PNG, JPEG, and one-page PDF produced complete intended Match results,
but both WebP submissions lacked Document Intelligence evidence and therefore
returned conservative Human review fields. That red result exposed a real gap
between accepting a WebP signature and supporting it end to end. Commit `5f78ea1`
now validates and normalizes WebP to PNG in memory before concurrent extraction.

The exact commit archive was deployed application-only to `ttb-review`. After
the App Service restart, the final live gate recorded:

- `GET /healthz` returned `{"status":"ok"}` and `GET /` returned HTTP 200
  with the expected privacy and security headers.
- Clean PNG returned two complete intended Match results at 4.993 and 4.725
  seconds; the measured warm request met the five-second target.
- Clean JPEG returned two complete intended Match results at 4.587 and 4.554
  seconds; the measured warm request met the target.
- Clean PDF returned two complete intended Match results at 5.030 and 4.665
  seconds; the measured warm request met the target.
- WebP returned complete intended Match results with both Azure providers on all
  three reachable post-deployment requests. The bounded warm recheck measured
  6.311 and 5.985 seconds, so the measured warm request missed the target.
- The first WebP request immediately after deployment failed at the transport
  boundary after 41.645 seconds and is retained as post-deployment availability
  evidence, not counted as a verification result.
- The malt-beverage PNG returned two complete intended Match results at 6.242
  and 4.505 seconds; the measured warm request met the target.

The cross-format gate uses one clean synthetic label and the malt case exercises
only the brief's common fields. It does not prove every PDF/encoder combination
or comprehensive malt-beverage regulation coverage.

Earlier broad live evidence remains the best distribution-level performance
proof:

- August 11 ten-fixture matrix: 20 of 20 intended outcomes and all 10 measured
  warm requests under five seconds, with a 4.478-second warm median.
- August 12 bounded drift audit: correct 4.901-second warm clean result and
  correct 4.763/4.549-second contradictory-ABV results.
- August 13 independent bounded drift audit: correct 6.910/4.907-second clean
  results and correct 6.911/4.852-second contradictory-ABV results.
- August 13 post-alignment bounded drift recheck: correct 6.008/4.670-second
  clean results and correct 4.400/4.789-second contradictory-ABV results.
- August 13 no-change final bounded drift audit: `GET /healthz` and `GET /`
  still returned HTTP 200 with the expected headers; `clean-equivalent` stayed
  correct at 5.298/4.920 seconds and `conflicting-abv-proof` stayed correct at
  5.246/4.945 seconds.

After the August 13 deployment-alignment fix from commit `1896116`, the public
review URL was reverified:

- `GET /healthz` returned `{"status":"ok"}`.
- `GET /` still returned `Cache-Control: no-store`, HSTS, CSP, COOP,
  permissions, referrer, MIME-sniffing, and anti-framing headers.
- `GET /static/styles.css` now exposes `.button-compact { min-height: 48px; }`
  and `.button { min-height: 48px; }`, matching the reviewed branch.
- `clean-equivalent` stayed correct twice: an 8.535-second cold request and a
  4.522-second warm request.
- `conflicting-abv-proof` stayed correct twice: 4.422-second and 4.456-second
  requests, preserving the contradictory-evidence Mismatch boundary.

An unchanged-deployment recheck later that day confirmed the public URL still
matched the reviewed branch:

- `GET /healthz` returned `{"status":"ok"}`.
- `GET /static/styles.css` still exposed 48-pixel minimum heights for both
  shared and compact example buttons.
- `clean-equivalent` stayed correct twice again: a 6.008-second cold request
  and a 4.670-second warm request.
- `conflicting-abv-proof` stayed correct twice again: 4.400-second and
  4.789-second requests.

A later no-change final audit the same day confirmed the public URL still
returned HTTP 200 for both `GET /healthz` and `GET /` with the expected
security and privacy headers. The two selected live fixtures stayed correct at
5.298/4.920 seconds for `clean-equivalent` and 5.246/4.945 seconds for
`conflicting-abv-proof`.

The August 13 three-hour finalization check preserved one more unchanged-deploy
sample from a fresh clean clone:

- `GET /healthz` returned `{\"status\":\"ok\"}` and `GET /` again returned HTTP
  200 with the expected privacy and security headers.
- `clean-equivalent` stayed correct at 4.571 and 4.397 seconds.
- `conflicting-abv-proof` stayed correct at 5.995 and 4.561 seconds, preserving
  the contradictory-evidence Mismatch boundary.

The Friday, August 14, 2026 pre-deadline live audit then rechecked the public
review URL without any deployment change:

- `GET /healthz` returned HTTP 200 with `{"status":"ok"}`.
- `GET /` returned HTTP 200 with the expected `no-store`, HSTS, CSP, COOP,
  permissions, referrer, MIME-sniffing, and anti-framing headers.
- `GET /static/styles.css` still exposed `.button-compact { min-height: 48px; }`
  and `.button { min-height: 48px; }`.
- At 320 by 844 CSS pixels, the live page still kept a 288-pixel main content
  column, no horizontal overflow, 48-pixel example buttons, result-section
  focus for Match/Mismatch/Human review, native missing-file focus on
  `label_file`, and a clean browser console.
- `clean-equivalent` stayed correct at 5.262 and 4.502 seconds.
- `conflicting-abv-proof` stayed correct at 4.817 and 4.509 seconds,
  preserving the contradictory-evidence Mismatch boundary.

The 8.535-second, 6.008-second, 5.995-second, 5.298-second, and 5.262-second
cold requests remain explicit evidence. This prototype reports observed timing
truth, not an SLA.

## Reviewer-facing strengths

- The reviewer can demonstrate Match, Mismatch, and Needs human review without
  uploading data.
- Deterministic logic handles numeric equivalence, contradictory quantity
  evidence, statutory warning wording, and final status selection.
- Producer/address handling is conservative and OCR-anchored rather than purely
  semantic.
- Handled failures preserve entered values and provide a concrete next action.
- The Azure environment is reproducible with Bicep, `azd`, managed identity,
  and a documented eight-resource boundary.

## Explicit limits and submission status

- This is not TTB approval, legal approval, production readiness, an ATO,
  Section 508 certification, FedRAMP readiness, or a latency guarantee.
- Physical warning type size is not assessed from ordinary raster inputs
  without trustworthy scale evidence.
- The public repository contains the validated project-only publication archive;
  internal workspace guidance and unrelated projects are excluded.
- Native VoiceOver speech testing was not run. Do not describe this prototype as
  VoiceOver-complete or as Section 508 certified.
- Batch upload and difficult-image recovery remain deferred stretch work.

The take-home deliverables are complete for submission: a public live application,
public project-only source, reproducible validation, infrastructure as code, and
an evidence-backed reviewer runbook. The limits above are future hardening or
formal-assurance work, not missing claims from this bounded prototype.

## Recommended final-candidate story

Present the prototype as a deliberately bounded, reviewer-centered proof of
concept:

1. Show the three no-upload decision paths.
2. Explain the deterministic boundary around warning validation and final
   status.
3. Cite the clean-clone local gate plus the August 11 broad live matrix.
4. Call out the August 13 WebP red-to-green result as evidence that advertised
   support was tested end to end and a discovered defect was not hidden.
5. Close with the explicit limits above rather than overstating readiness.
