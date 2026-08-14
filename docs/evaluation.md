# Evaluation plan

## Release gates

- No false automatic passes in the curated fixture suite.
- All deterministic warning mutations are detected after correct transcription.
- At least 95 percent field-status accuracy on clean synthetic labels.
- At least 90 percent of warm clean-label runs complete within five seconds.
- Every expected failure ends in a useful user-facing state.
- The core flow is keyboard operable and does not rely on color alone.
- Logs contain no label images, extracted text, or application values.

## Test layers

- Unit tests for text normalization, quantities, field comparison, and warning rules.
- Contract tests for extraction schemas.
- Mocked integration tests for service failures and conflicting evidence.
- Browser smoke tests for the complete workflow.
- An opt-in live Azure evaluation recording median, p90, and service timings.

The curated synthetic suite now names ten representative cases:

- `clean-equivalent` for the expected happy path.
- `different-brand` for a deterministic mismatch.
- `low-confidence` for a non-passing human-review outcome.
- `class-typo-review` for a stable near-match human-review outcome in live runs.
- `inline-producer` for an alternate explicit bottler/operator layout.
- `landscape-two-column` for a wide geometry with semantic and operator evidence
  in separate columns.
- `wine-common-fields` for a wine example limited to the common elements named
  in the take-home brief.
- `imported-origin-common-fields` for a single-country imported-spirits example
  limited to the brief's common fields.
- `warning-punctuation` for exact 27 CFR 16.21 text enforcement.
- `conflicting-abv-proof` for contradictory percent-ABV and proof evidence that
  must not auto-match an otherwise matching application.

All committed fixtures must be synthetic and carry explicit ground truth.

## First live Azure benchmark

On July 30, 2026, a synthetic 1600-by-1900 PNG was submitted twice to the
deployed review environment after a fresh application deployment:

- The first cold request completed in 23.22 seconds.
- The immediate warm request completed in 4.76 seconds wall-clock and 4.38
  seconds inside the comparison service.
- The tracked smoke script subsequently recorded 4.98 and 4.59 second requests,
  with 4.54 and 4.34 second in-service comparison times.
- Both Azure AI Document Intelligence and Azure OpenAI supplied evidence.
- Seven supported checks matched, one warning-layout check correctly mismatched
  because OCR did not represent the rendered line wrapping as one continuous
  paragraph, and physical type size remained not assessed.

This is a smoke benchmark, not enough evidence for the 90-percent release gate.
Use `python scripts/run_live_smoke.py <url> --attempts 11` to collect ten warm
samples after the first warm-up request. The script uses synthetic artwork and
does not retain uploads.

To broaden live evidence beyond the clean label, repeat `--fixture` with the
supported live cases, for example:

```bash
python scripts/run_live_smoke.py <url> --attempts 3 \
  --fixture clean-equivalent \
  --fixture different-brand \
  --fixture warning-punctuation
```

The `class-typo-review` case provides a reproducible live human-review path
through deterministic near-match handling. A separate degraded-image gate below
measures provider-confidence behavior.

## Follow-up smoke check

On July 31, 2026, the upgraded smoke script was rerun against the same public
review URL with two synthetic attempts:

- The first request completed in 4.86 seconds wall-clock and 4.41 seconds
  inside the comparison service.
- The immediate warm request completed in 4.54 seconds wall-clock and 4.42
  seconds inside the comparison service.
- The updated script now records warm median, p90, and provider timing fields
  when the response exposes them, and it preserves timing summaries even when
  expected synthetic outcomes drift.
- Both attempts reported review drift in `Government warning text`, and the
  second attempt also reported drift in `Producer or bottler`.

This confirms the warm-latency target on the observed warm attempt, but it
blocks using the current live environment as clean accuracy evidence until the
deployed extraction behavior is investigated.

The subsequent ten-warm-run investigation showed that the synthetic artwork
clipped part of the warning sentence at the image boundary. The live verifier
correctly classified that incomplete label as a mismatch. The fixture now wraps
the full warning within the image before further accuracy measurements.

## Corrected ten-warm gate

On July 31, 2026, the corrected fixture and calibrated low-detail semantic prompt
were deployed and evaluated with one warm-up request followed by ten measured
requests:

- Expected-outcome accuracy was 10 of 10 measured requests.
- All 10 measured requests completed within five seconds.
- Median wall time was 4.68 seconds and p90 was 4.90 seconds.
- Median in-service comparison time was 4.44 seconds.
- Azure AI Document Intelligence was the limiting component at a 4.42-second
  median; Azure OpenAI completed at a 2.81-second median and ran concurrently.
- The post-deployment warm-up took 17.32 seconds, so Always On and a pre-demo
  health warm-up remain operational requirements.

A controlled high-detail vision comparison produced only 70 percent expected
outcomes, a 5.08-second median, a 5.32-second p90, and 40 percent of warm requests
under five seconds. The application therefore retains low-detail vision plus an
explicit brand-versus-producer extraction contract. This gate validates one
synthetic label shape; it does not yet establish the broader 95-percent release
gate across a curated live set.

## Expanded live fixture gate

On July 31, 2026, the deployed build was evaluated with clean-equivalent,
different-brand, and warning-punctuation artwork. The first matrix exposed
intermittent semantic confusion between the brand and the explicitly marked
producer. Document Intelligence also flattened the producer name and address
onto one OCR line. The reconciliation now anchors operator fields to an explicit
`distilled/bottled/produced/brewed/imported by` marker and uses the semantic
address only to split a matching OCR suffix; an unrelated hint is not accepted.

After that correction:

- Clean-equivalent and different-brand each produced two of two accurate warm
  outcomes, with median wall times of 4.54 and 4.60 seconds respectively.
- Warning-punctuation produced ten of ten accurate warm outcomes and detected
  the exact punctuation mutation every time.
- All ten measured warning runs completed within five seconds, with a
  4.54-second median and 4.69-second p90.
- The earlier post-correction three-fixture sample had one 5.05-second warning
  request, which prompted the larger ten-warm measurement instead of relying on
  a two-run latency sample.
- Application Insights separately confirmed managed-identity ingestion of
  request traces, dependency spans, and the bounded `verification_complete`
  event without image, OCR-text, or submitted-field logging.

This expands evidence across three label outcomes but still does not represent
a production dataset.

## Human-review and operator-layout gate

On July 31, 2026, two additional synthetic cases were exercised against the
same deployed build:

- `class-typo-review` compares the application value `Whiske` with the clearly
  rendered label value `Whiskey`. All ten measured warm runs produced the
  expected deterministic human-review status. Nine of ten completed within five
  seconds, meeting the 90-percent gate, with a 4.56-second median and
  4.70-second p90.
- `inline-producer` renders `BOTTLED BY:` and the operator name on one line. Its
  two measured warm runs both produced the expected outcomes and completed
  within five seconds, with a 4.65-second median and 4.74-second p90.

The near-match case is a stable live demonstration of conservative human review;
it is separate from the provider-confidence evidence below.

## Provider-confidence gate

On July 31, 2026, the `low-confidence` artwork was rendered with strong blur and
fading limited to the brand, class, alcohol, and net-contents region. The
operator and government-warning regions remained clear. This creates explicit
cross-provider uncertainty without changing the submitted ground truth.

- All ten measured warm runs routed all six semantic fields to human review.
- No measured semantic field became an automatic match or mismatch.
- All ten runs completed within five seconds.
- Median wall time was 4.48 seconds and p90 was 4.50 seconds.
- Document Intelligence remained the limiting provider at a 4.29-second median;
  Azure OpenAI completed at a 2.79-second median and ran concurrently.

This is reproducible synthetic evidence that uncertainty does not become an
automatic pass. It does not establish robustness for every real blur, glare,
perspective, or typography pattern.

## Deployed browser and responsive smoke

On July 31, 2026, the public review flow was exercised in the in-app browser at
the deployed HTTPS URL. This check exposed that Starlette-generated absolute
static-asset URLs used the internal proxy's `http` scheme, so the browser blocked
the CSS and JavaScript as mixed content. Static assets now use same-origin paths,
and a regression test rejects the earlier absolute URL shape.

After redeployment:

- The stylesheet and script loaded from `/static/` over the page's HTTPS origin.
- The synthetic-sample flow rendered the full evidence result, and the script
  moved focus to the result section identified by `results-title`.
- A 390-by-844 viewport used a single-column workspace and field layout with no
  horizontal overflow.
- Every select and input had an associated label, heading levels were ordered,
  and status pills included text in addition to their visual symbols.
- Submitting without a file focused the required file input and exposed the
  native `Please select a file.` validation message.
- The skip link became visible with a focus outline and referenced the existing
  `main-content` target.
- No browser console warnings or errors were recorded after redeployment.

The in-app automation runtime did not reliably activate the native skip-link
anchor with simulated Enter. A separate native Chrome Guest check then confirmed
that one Tab focused **Skip to main content**, Enter changed the URL to
`#main-content`, and accessibility focus moved into the main document. This
smoke is evidence for the synthetic public flow; it is not a comprehensive
assistive-technology certification.

## Landscape two-column gate

On July 31, 2026, a 1900-by-1500 synthetic label placed class, alcohol, and net
contents in a left column and the explicitly marked producer and address in a
right column. The first live trial exposed two real reconciliation problems:
Document Intelligence flattened the producer and address onto one line, then
placed the alcohol line next in OCR reading order. The model also occasionally
assigned a low global confidence despite returning values independently present
in high-confidence OCR.

The reconciler now:

- Rejects alcohol or volume evidence as an operator address.
- Splits a flattened operator line only with either a matching semantic address
  hint or a strong business-suffix-to-city/state boundary.
- Raises low semantic confidence only to the existing decision threshold when
  high-confidence OCR independently contains brand, class/type, alcohol, and net
  contents. Missing corroboration still caps confidence below the automatic
  decision threshold.

After redeployment, the low-confidence fixture was rechecked first; both requests
retained the expected human-review statuses for all six semantic fields. The
unchanged landscape gate then ran one warm-up and ten measured requests:

- Expected-outcome accuracy was 10 of 10 measured requests.
- Nine of ten measured requests completed within five seconds.
- Median wall time was 4.47 seconds and p90 was 4.52 seconds.
- Document Intelligence median time was 4.38 seconds and Azure OpenAI median
  time was 3.18 seconds.
- The only over-target request took 6.40 seconds, with Azure OpenAI at 6.24
  seconds; the decision outcome remained correct.

This adds one reproducible geometry and a safer OCR-order reconciliation rule.
It does not establish accuracy on the diversity of real submitted artwork.

The live runner also preserves bounded evidence when a request cannot be
evaluated. Handled HTTP responses record their status and the fixed user-facing
error message; transport failures record a generic reachability error. These
attempts count against accuracy instead of terminating the run and discarding
the remaining summary. Request URLs, uploaded content, extracted text, and
submitted field values are not printed by this failure path.

## Local handled-error matrix

On August 5, 2026, the local validation flow added
`python scripts/run_error_matrix.py` to exercise reproducible reviewer-facing
failure states without calling Azure. The matrix covers unsupported media type,
empty upload, oversized upload, mismatched file signature, extraction not
configured, bounded Azure timeout, Azure service unavailable, and unexpected
runtime failure.

The gate verifies three properties for each scenario:

- The HTTP status stays aligned with the intended reviewer boundary.
- The fixed user-facing error message remains visible while preserving submitted
  form values.
- The error alert includes action-specific recovery guidance matched to file,
  configuration, or temporary-service failures.
- Unexpected runtime failures do not echo the underlying exception text into
  the HTML response.

## Security and privacy hardening gate

On August 5, 2026, the deployed app was checked after adding file-signature
validation, dynamic-response privacy/security headers, and bounded in-process
rate and concurrency controls. The public checks confirmed:

- `/healthz` and the deterministic synthetic workflow returned HTTP 200.
- The home page returned `Cache-Control: no-store`, CSP with anti-framing,
  HSTS, no-referrer, permissions, and MIME-sniffing protections.
- A synthetic payload declared as PNG without a PNG signature returned HTTP
  422, preserved the submitted brand, and did not invoke cloud extraction.
- A clean-equivalent live warm request produced the expected outcome in 4.984
  seconds. This was one measured warm request, not a new accuracy sample or SLA.

The related live Azure resource, identity, retention, and budget evidence is in
the [security, privacy, cost, and operations review](security-privacy-cost-review.md).

## Post-hardening nine-fixture drift sweep

Later on August 5, 2026, all nine curated visual fixtures were run twice against
the hardened deployment: one warm-up and one measured request per fixture. All
18 requests produced the expected field outcomes, including the clear mismatch,
human-review cases, imported origin, and exact-warning punctuation mutation. No
handled HTTP or transport failure occurred during this sweep.

The latency gate did not pass:

- 2 of 9 measured requests completed within five seconds.
- Median measured wall time was 5.649 seconds; the range was 4.600 to 6.006
  seconds.
- Median measured Document Intelligence time was 4.400 seconds.
- Median measured Azure OpenAI time was 5.459 seconds.

This preserves correctness evidence but is a current performance regression
relative to the earlier ten-warm gates. The result is retained as drift evidence
and the sub-five-second behavior must not be described as currently consistent
or as an SLA.

The live Azure catalog and Microsoft Foundry's
[current model reference](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure?pivots=azure-openai)
showed `gpt-5.4-mini` image processing, structured output, and Responses support
in the deployed region. A temporary 10-thousand-token-per-minute candidate was
created for an outcome-and-latency gate without changing the tracked default.
The clean case remained correct but took 5.514 seconds; the next fixture hit a
transport timeout. The trial was stopped, the app automatically restored
`gpt-5-mini`, and the rejected candidate deployment was removed. A clean restart
then returned both provider signals: one request produced the intended handled
timeout, and the next produced the correct result in 6.928 seconds.

Decision: keep the proven `gpt-5-mini` deployment. Do not promote a model based
on catalog recency. The next performance work should separate transient provider
drift from application behavior and improve bounded partial-result recovery
without converting missing evidence into a match.

## Bounded partial-provider recovery

The timeout orchestration was then changed so each Azure provider completes
independently within the shared deadline. The previous all-or-nothing gather
could discard a completed provider result when its peer crossed the deadline.
Deterministic tests now prove:

- Completed Document Intelligence warning evidence survives an Azure OpenAI
  timeout; missing semantic fields stay in human review.
- Completed semantic evidence survives a Document Intelligence timeout, is
  confidence-capped, and warning analysis stays in human review.
- If neither provider finishes, the fixed handled-timeout response remains.
- Connection, read, and long-running-operation deadlines are passed to Document
  Intelligence.
- A single-provider result visibly identifies **Partial cloud evidence** and
  instructs the reviewer to retry or inspect every unresolved field manually.

This is a recovery improvement, not a claim that provider work can always be
canceled after dispatch or that partial evidence is equivalent to a full review.

After deployment, a controlled fault injection temporarily isolated only the
Azure OpenAI endpoint while leaving Document Intelligence available. The exact
original endpoint and 12-second deadline were captured before the drill and
restored in a `finally` guard. Privacy-bounded live telemetry recorded:

- `azure_component_timeout component=openai`.
- A completed verification sourced only from Azure AI Document Intelligence,
  with its 5.779-second provider timing retained.
- A 12.003-second bounded comparison instead of discarding the completed OCR
  result and returning a total provider failure.

The public client connection timed out while App Service was recycling, so this
is not represented as a browser-observed chaos response. The application-side
partial-result path is live-proven; the exact banner and human-review contract
remain deterministically covered by the web suite. After restoration, health
returned HTTP 200 and a two-attempt clean smoke again contained both provider
signals with correct outcomes. Its measured warm request took 6.552 seconds,
confirming that correctness and recovery improved while the latency gate remains
open.

## Rejected Priority processing trial

Later on August 5, 2026, a second isolated `gpt-5.4-mini` candidate tested
Microsoft Foundry's request-level
[Priority processing](https://learn.microsoft.com/azure/foundry/openai/concepts/priority-processing).
The deployment remained temporary and the tracked `gpt-5-mini` default was not
changed. Deployment-level `service_tier` was rejected by the tested ARM schemas;
`serviceTier` was accepted syntactically but not retained by the resource. The
candidate therefore used the documented request-level `service_tier=priority`
parameter for its clean-case gate.

The gate failed safely. The first request took 7.614 seconds and the next four
warm requests took 4.579, 4.986, 4.604, and 4.722 seconds, but Azure OpenAI
failed on every attempt. Each response retained Document Intelligence evidence,
identified partial cloud evidence, and kept the semantic fields in human review.
Four fast partial responses are not a correctness or latency pass for the full
workflow, so no broader fixture sweep was run.

The Priority override was removed, `gpt-5-mini`, the original endpoint, and the
12-second shared deadline were restored, and the temporary candidate deployment
was deleted. The repository-aligned application was then redeployed. Health and
the synthetic sample returned HTTP 200, required security headers remained
present, and the app-setting inspection confirmed there was no remaining
service-tier override. A two-attempt clean smoke produced the expected full
result both times; the cold request took 12.577 seconds and the measured warm
request took 5.590 seconds.

Decision: reject this candidate configuration. Priority processing materially
improved the timing of partial responses in this small trial, but did not deliver
the complete provider evidence required by the application. Keep the existing
safe fallback and continue treating consistent sub-five-second performance as an
open target rather than an achieved service guarantee.

A follow-up isolated the tier hypothesis from the model change by temporarily
requesting Priority processing from the already-proven `gpt-5-mini` deployment.
The first request encountered a 40.106-second client transport failure while the
new App Service worker was becoming reachable. The next four requests all
produced the expected complete result, but took 7.007, 5.745, 5.855, and 6.992
seconds: a 6.424-second median and zero warm requests under five seconds. The
short evaluation did not retain a response-tier diagnostic in Application
Insights, so it does not claim that the backend served Priority capacity merely
because the request parameter was sent.

The temporary request parameter was removed and the repository-aligned stable
build was redeployed immediately. Health and the synthetic sample again returned
HTTP 200. A two-attempt clean smoke produced the expected complete result twice;
the cold request took 13.028 seconds and the warm request took 6.368 seconds.
Decision: do not promote request-level Priority on the proven model either. The
stable deployment remains the defensible reviewer path while provider latency is
reported as variable.

## Three-decision reviewer rehearsal

On August 5, 2026, the deployed deterministic demo was expanded from one Match
button to separate **Match example**, **Mismatch example**, and **Human review
example** actions. This lets a nontechnical reviewer see the three primary
decision states without uploading data or depending on Azure provider latency.
Each scenario reuses the curated synthetic case and the same deterministic
verification engine as the automated evaluation.

The deployed browser rehearsal confirmed the expected result title and
scenario-specific explanation for all three actions. Each response moved focus
to its labelled result region. The Human review scenario kept six semantic fields
in review, the Mismatch scenario identified the brand difference, and the Match
scenario retained eight matches plus the explicitly not-assessed physical type
size. At 320 CSS pixels, the three controls stacked at full available width with
no horizontal document overflow. No browser-console warning or error was
recorded.

Post-deployment HTTP checks returned success for health and all three examples.
A separate two-attempt cloud-backed clean smoke produced the expected complete
result twice: the cold request took 13.223 seconds and the single measured warm
request took 4.587 seconds. That one warm observation supports the rehearsal but
does not replace the broader latency-drift evidence or establish an SLA.

## Corrected warning-format artwork

The adversarial evidence review found that the generated `clean-equivalent`
artwork advertised a Match outcome while rendering `GOVERNMENT WARNING:` at the
same visual weight as the body. Azure correctly treated that visual fixture as a
warning-format mismatch even though the deterministic demonstration object
represented a compliant heading. This was an evaluation-fixture defect, not a
reason to weaken the warning rule or change a cloud result.

The renderer now adds visible bold weight only to the warning heading while
leaving the body regular and the wording unchanged. A regression test compares
the rendered heading against the regular-weight reference. The first two live
candidate uploads both changed only the warning-format result from Mismatch to
Match, causing the old expected-outcome map to fail as designed. The expected
map was updated only after that evidence.

All nine corrected images were then run twice against the unchanged deployed
verifier. All 18 requests produced their intended Match, Mismatch, or Human
review field outcomes, including a warning-format Match and the separate exact-
punctuation failure. Three of nine measured warm requests were under five
seconds; median measured wall time was 5.608 seconds and the range was 4.610 to
6.055 seconds. This closes the visual-fixture inconsistency while preserving the
existing conclusion that current Azure latency is variable. Physical type size
remains Not assessed because visual boldness does not supply real-world scale.

## Wine common-field gate

On July 31, 2026, the curated suite added a synthetic California Cabernet
Sauvignon label. This case intentionally covers only the common elements named
in the take-home brief: brand, class/type, alcohol content, net contents,
producer and address, and government warning. It does not claim comprehensive
wine-specific regulatory coverage.

The deterministic trial first exposed that address normalization recognized
only the earlier Kentucky example. Address comparison now expands U.S. postal
abbreviations only in the terminal address position. This allows `Napa, CA` to
match `Napa, California` without rewriting ordinary `IN` or `OR` tokens in brand
or class text.

After deployment, one warm-up and ten measured wine requests produced:

- Expected-outcome accuracy of 10 of 10 measured requests.
- All 10 measured requests under five seconds.
- Median wall time of 4.46 seconds and p90 of 4.55 seconds.
- Median Document Intelligence time of 4.33 seconds and median Azure OpenAI time
  of 2.99 seconds.

This is evidence that the common-field workflow can generalize beyond the
distilled-spirits example. Beverage-specific completeness remains explicitly
outside this gate.

## Imported country-of-origin common-field gate

Before adding an imported example, the implementation boundary was checked
against current official guidance. TTB's
[distilled-spirits labeling page](https://www.ttb.gov/regulated-commodities/beverage-alcohol/distilled-spirits/labeling)
identifies country of origin as mandatory for imports, and its
[mandatory-information checklist](https://www.ttb.gov/system/files/images/labeling-ds/ds-labeling-checklist.pdf)
cites 27 CFR 5.69 and CBP marking rules.
[TTB Ruling 2001-2](https://www.ttb.gov/images/pdfs/rulings/2001-2.htm) describes
`Product of ______` as the substantially equivalent form for a spirit wholly
from one country. The new synthetic `PRODUCT OF CANADA` panel evaluates only
extraction and comparison of the take-home's common fields; it is not evidence
of comprehensive imported-label compliance or a country-of-origin determination.

The first three live requests exposed two evidence-shape failures. The semantic
extractor returned `PRODUCT OF CANADA` instead of only the country name, while
Document Intelligence flattened the producer, address, and origin statement
onto one OCR line. All three requests remained under five seconds but correctly
failed the expected-outcome gate rather than being reclassified as passes.

The correction is deliberately field-specific:

- Country comparison treats `Product of Canada` and `Made in Canada` as the
  country name `Canada` only in the country-of-origin field.
- The semantic contract requests only the country name.
- OCR operator reconciliation removes a trailing origin statement only when a
  semantic country hint supplies the same country, then applies the existing
  evidence-backed producer/address split.

The first post-deployment request hit the bounded cold timeout and returned the
fixed review message; the next two requests passed. After that warm-up evidence,
one additional warm-up and ten measured requests produced:

- Expected-outcome accuracy of 10 of 10 measured requests.
- All 10 measured requests under five seconds.
- Median wall time of 4.444 seconds and p90 of 4.567 seconds.
- Median Document Intelligence time of 4,329 ms and median Azure OpenAI time of
  3,122.5 ms.

This closes the brief's dedicated country-of-origin evidence gap for one
single-country synthetic layout. Mixed-origin products, legal origin
determinations, importer-specific completeness, and broader real-label accuracy
remain outside the claim.

## Reviewer progress-feedback deployment

On August 5, 2026, the existing Azure review environment received an
application-only deployment of the reviewer progress-feedback refinement. The
upload control now gives immediate plain-language file-selection feedback,
stops obvious unsupported types or files over 10 MB before cloud work starts,
and exposes that feedback as a polite atomic status. Once a valid review starts,
the page moves from **Starting the review** to **Reading the label** and, after
4.5 seconds, **Still working**. The final message makes provider variability and
the conservative human-review boundary explicit rather than presenting a
motion-only spinner.

The deployment also added a same-origin SVG favicon. Post-deployment checks
confirmed HTTP 200 for `/healthz` and the favicon, the expected no-store and
browser-security headers, and the intended Match, Mismatch, and Needs human
review outcome for the three one-click examples. The local browser rehearsal
found two polite atomic status regions, correct focus on the Match result, native
missing-file prevention, and no console warning or error.

A two-attempt cloud-backed `clean-equivalent` smoke produced the expected
complete result twice. The cold request took 11.986 seconds. The single measured
warm request took 6.211 seconds, with 6,074 ms comparison time, 4,347 ms Document
Intelligence time, and 6,066 ms Azure OpenAI time. Accuracy therefore passed and
the five-second warm target failed. This remains a point observation, not an SLA,
and is consistent with the broader provider-latency variability already recorded.

## Contradictory alcohol evidence and ten-fixture gate

On August 6, 2026, a new synthetic label printed `45% Alc./Vol. (80 Proof)`
against a 45-percent application. The pre-fix deployed verifier incorrectly
matched Alcohol content on both requests because semantic extraction retained
45 percent while discarding the contradictory proof value. The failure was
preserved as a red gate rather than changing the expected outcome.

The correction now validates every printed percent and proof representation for
internal consistency. Document Intelligence preserves a line containing both
representations for deterministic comparison even when semantic extraction
returns only one. A separate false-equivalence regression also limits postal
abbreviation expansion to address fields, and missing producer/address
application values force Human review instead of silently skipping core checks.

After the corrected application-only deployment, the same contradictory image
produced the intended Mismatch twice; its measured warm request took 4.477
seconds. On August 11, all ten curated fixtures were then submitted twice:

- All 20 requests produced their intended field decisions.
- All 10 measured warm requests completed within five seconds.
- Median measured warm wall time was 4.478 seconds; the range was 4.377 to
  4.915 seconds.
- The matrix covered clean Match, clear brand Mismatch, low-confidence Human
  review, deterministic near-match review, inline operator, landscape layout,
  wine common fields, imported origin, exact warning punctuation, and
  contradictory ABV/proof.

This is the strongest current cross-fixture point-in-time result. It is still a
synthetic prototype sample, not a production-accuracy claim or latency SLA.

## First-time-user finalization audit

On August 11, the deployed page was exercised as a reviewer with no setup. The
three no-upload examples produced the intended Match, Mismatch, and Needs human
review summaries and moved focus to the result region. Missing-file submission
focused the upload control with the browser's `Please select a file.` guidance.
At 320 CSS pixels the page had no horizontal overflow and all three example
buttons were full-width, 46-pixel-high targets. The browser console remained
free of warnings and errors.

The audit identified one preventable ambiguity: the page did not explicitly say
that examples require no upload or that producer and address are core inputs.
The final-candidate UI now states both rules before cloud work begins and marks
producer and address as required browser fields.

The exact final-candidate source at commit `f86ab34` was then deployed to the
review environment on August 11. Post-deployment health and home-page requests
returned HTTP 200 with `no-store`, HSTS, CSP, and MIME-sniffing protection. A
second deployed browser rehearsal confirmed all three no-upload outcomes,
native missing-file focus and `Please select a file.` guidance, and no horizontal
overflow at 320 CSS pixels.

Selected cloud-backed labels were rerun after that UX-only deployment. The clean
label and contradictory `45% (80 Proof)` label both produced their intended
decisions twice. The contradictory label's measured warm request took 4.554
seconds. The clean label's first measured warm request took 6.259 seconds, so a
five-warm follow-up was retained rather than treating one request as a stable
distribution: all five decisions were correct, four completed under five
seconds, median wall time was 4.468 seconds, and the range was 4.389 to 5.393
seconds. The outliers are provider variability, not hidden failures; the
prototype continues to describe an observed approximately-five-second result,
not an SLA.

## Clean-clone reproducibility and bounded drift audit

On August 12, 2026, a clean isolated clone of `codex/ttb-final-candidate` was
synced, recreated on Python 3.12, and exercised as an outsider would. The first
reproducibility pass exposed one release-package defect: the README's `.[dev]`
install path is sufficient for demo mode and the three no-upload examples, but
the full credential-free `pytest` gate imports the Azure adapter module and
therefore needs `.[azure,dev]` even without live Azure credentials. The README
now separates those two install paths, and `scripts/check_evidence_claims.py`
fails if either documented install command disappears.

After that correction, the clean clone passed the full local gate:

- 94 automated tests.
- 10 deterministic synthetic cases.
- 8 handled-error scenarios.
- Runtime configuration, evidence-claim, and synthetic-fixture generation checks.

A local browser rehearsal against the clean clone loaded the first screen,
showed the explicit no-upload example guidance, moved focus to the Match result
section after the example action, and recorded no browser-console warnings or
errors.

The deployed review URL then passed a bounded drift check instead of a full
matrix rerun:

- `GET /healthz` returned `{\"status\":\"ok\"}`.
- `GET /` returned HTTP 200 with `no-store`, HSTS, CSP, COOP, permissions,
  referrer, MIME-sniffing, and anti-framing headers.
- The deployed Match example still focused the Match result section with no
  browser-console warnings or errors.
- `clean-equivalent` stayed correct twice: a 7.250-second cold request and a
  4.901-second warm request.
- `conflicting-abv-proof` stayed correct twice: 4.763-second and 4.549-second
  requests, preserving the contradictory-evidence Mismatch boundary.

This closes the clean-clone reproducibility gap and preserves current live
latency truth without re-spending on an unchanged full matrix.

## August 13 independent release audit

On Thursday, August 13, 2026, a separate clean isolated clone of
`codex/ttb-final-candidate` was created so the original private workspace could
remain untouched. The first reproducibility attempt exposed one remaining
evaluator-package risk: on this macOS machine, the default `python3` still
resolved to Python 3.9, so the project could not even install until an explicit
3.11+ interpreter was chosen. The README now calls out that preflight check
before the virtual environment step instead of assuming the shell default is new
enough.

Recreated with Python 3.12, the clean clone passed the full local gate again:

- 94 automated tests.
- 10 deterministic synthetic cases.
- 8 handled-error scenarios.
- Runtime configuration, evidence-claim, and synthetic-fixture generation
  checks.

The independent browser audit against the clean clone then verified the actual
reviewer path instead of only static markup:

- Match, Mismatch, and Human review examples each moved focus into the result
  section and rendered the expected scenario explanation.
- A submit attempt with all required fields filled but no upload focused the
  file input and exposed the browser's native `Please select a file.` message.
- A 320-by-844 viewport still had no horizontal overflow, a 288-pixel main
  column, and all three example buttons at the intended 48-pixel minimum height.
- The local browser console remained free of warning and error entries.

The deployed review URL then received a bounded drift check rather than a full
matrix rerun:

- `GET /healthz` returned `{\"status\":\"ok\"}`.
- `GET /` still returned the expected `no-store`, HSTS, CSP, COOP, permissions,
  referrer, MIME-sniffing, and anti-framing headers.
- `clean-equivalent` stayed correct twice: a 6.910-second cold request and a
  4.907-second warm request.
- `conflicting-abv-proof` stayed correct twice: a 6.911-second cold request and
  a 4.852-second warm request, preserving the contradictory-evidence Mismatch
  boundary.

The two cold requests were slower than the approximately-five-second target, so
they remain explicit evidence rather than being hidden inside a warm-only
summary. This audit closes the independent release-check item without claiming a
fresh latency guarantee.

## August 13 deployment-alignment accessibility fix

Later on Thursday, August 13, 2026, the final-candidate branch and the public
review URL were compared directly before freezing the evidence package. The
clean branch already contained the August 12 accessibility correction, but a
live fetch of `https://ttb-label-nbdafljkb3gwi.azurewebsites.net/static/styles.css`
showed the public deployment was still serving the older values:

- `.button-compact { min-height: 44px; }`
- `.button { min-height: 46px; }`

That meant the public review URL still lagged the reviewed branch on the exact
target-size fix, even though the local clean clone, tests, and documentation had
already moved to the 48-pixel contract. Because this was a reproducible live
reviewer defect, the exact clean-clone branch head `1896116` was deployed
application-only to the existing `ttb-review` environment with `azd deploy web`.

Post-deployment checks confirmed the alignment:

- `GET /healthz` returned `{\"status\":\"ok\"}`.
- `GET /` still returned HTTP 200 with `no-store`, HSTS, CSP, COOP, permissions,
  referrer, MIME-sniffing, and anti-framing headers.
- `GET /static/styles.css` now exposes `.button-compact { min-height: 48px; }`
  and `.button { min-height: 48px; }`, matching the reviewed branch.

Selected live correctness checks were rerun after the deployment instead of
spending on another full unchanged matrix:

- `clean-equivalent` stayed correct twice: an 8.535-second cold request and a
  4.522-second warm request.
- `conflicting-abv-proof` stayed correct twice: 4.422-second and 4.456-second
  requests, preserving the contradictory-evidence Mismatch boundary.

The 8.535-second cold request remains explicit evidence. This closes the
deployment-drift gap and leaves one exact source/deployment identity for the
final candidate without overstating performance.

## August 13 post-alignment bounded drift recheck

Later on Thursday, August 13, 2026, the same deployed review URL was checked
again without any code or infrastructure change so the final-candidate evidence
would include one more bounded drift sample instead of assuming the earlier
post-deployment state held indefinitely.

The clean isolated clone first reran the local release gates on Python 3.12:

- 94 automated tests.
- 10 deterministic synthetic cases.
- 8 handled-error scenarios.
- Runtime configuration, evidence-claim, synthetic-fixture, and workspace
  validation checks, with the workspace validator passing for 665 tracked files.

The public URL then received a selected live drift check:

- `GET /healthz` returned `{\"status\":\"ok\"}`.
- `GET /static/styles.css` still exposed `.button-compact { min-height: 48px; }`
  and `.button { min-height: 48px; }`, confirming the deployment remained
  aligned with the reviewed branch.
- `clean-equivalent` stayed correct twice: a 6.008-second cold request and a
  4.670-second warm request.
- `conflicting-abv-proof` stayed correct twice: 4.400-second and 4.789-second
  requests, preserving the contradictory-evidence Mismatch boundary.

The 6.008-second clean cold request remains explicit evidence. This recheck did
not justify another full unchanged matrix run, but it did preserve current live
truth through the finalization audit.

## August 13 no-change final bounded drift audit

Later that day, one more isolated-clone audit was run from the same
final-candidate branch without any source or deployment change. The purpose was
to confirm that the still-aligned public review URL matched the reviewed
evidence package without paying for another full unchanged matrix.

Using Python 3.12, the local validation stack passed again:

- 94 automated tests.
- 10 deterministic synthetic cases.
- 8 handled-error scenarios.
- Runtime configuration and evidence-claim checks.

The public deployment then received a bounded live recheck:

- `GET /healthz` returned HTTP 200 with `{\"status\":\"ok\"}`.
- `GET /` returned HTTP 200 with the expected `no-store`, HSTS, CSP, COOP,
  permissions, referrer, MIME-sniffing, and anti-framing headers.
- `clean-equivalent` stayed correct twice: a 5.298-second cold request and a
  4.920-second warm request.
- `conflicting-abv-proof` stayed correct twice: a 5.246-second cold request and
  a 4.945-second warm request, preserving the contradictory-evidence Mismatch
  boundary.

Both warm requests stayed under five seconds, while both cold requests remained
explicitly above five seconds. This keeps the final evidence honest about
provider variability while confirming there was no late correctness drift after
the deployment-alignment fix.

## August 13 three-hour finalization check

Later on Thursday, August 13, 2026, one more independent finalization check was
run from a fresh clean isolated clone of `codex/ttb-final-candidate`. No source,
deployment, or infrastructure change was made before this audit; the purpose was
to preserve one more bounded evidence point while the final candidate remained
unchanged.

The local credential-free validation stack passed on Python 3.12:

- 100 automated tests.
- 11 deterministic synthetic cases.
- 8 handled-error scenarios.
- Runtime configuration, evidence-claim, synthetic-fixture, and workspace
  validation checks, with the workspace validator again passing for 665 tracked
  files.

The same clean clone then rechecked the local reviewer path in the Codex in-app
browser:

- Match, Mismatch, and Human review examples each rendered the expected result
  title and moved focus to the result `SECTION` with
  `aria-labelledby="results-title"`, `tabindex="-1"`, and `data-results`.
- A submit attempt with every other required field completed and no file
  selected again focused the `label_file` control and exposed the browser's
  native `Please select a file.` message.
- At 320 by 844 CSS pixels, the document still had no horizontal overflow.
- All three compact example buttons still measured exactly 48 CSS pixels high.
- The browser console remained free of warning and error entries.

The unchanged public deployment then received one bounded live drift check:

- `GET /healthz` returned HTTP 200 with `{\"status\":\"ok\"}`.
- `GET /` returned HTTP 200 with the expected `no-store`, HSTS, CSP, COOP,
  permissions, referrer, MIME-sniffing, and anti-framing headers.
- `clean-equivalent` stayed correct twice: a 4.571-second cold request and a
  4.397-second warm request.
- `conflicting-abv-proof` stayed correct twice: a 5.995-second cold request and
  a 4.561-second warm request, preserving the contradictory-evidence Mismatch
  boundary.

Both warm requests again stayed under five seconds. The two cold requests remain
explicit evidence of provider variability, not a reason to spend on another
unchanged full matrix.

## August 14 pre-deadline release audit

On Friday, August 14, 2026, one more independent release audit was run from a
fresh clean isolated clone of `codex/ttb-final-candidate`. No source,
deployment, or infrastructure change was made before this audit; its purpose was
to preserve a current final-candidate evidence point on the review deadline
without re-spending on an unchanged full matrix.

The local credential-free validation stack passed again on Python 3.12:

- 100 automated tests.
- 11 deterministic synthetic cases.
- 8 handled-error scenarios.
- Runtime configuration, evidence-claim, synthetic-fixture, and workspace
  validation checks, with the workspace validator again passing for 665 tracked
  files.

The live reviewer path was then rechecked directly against the public URL in the
Codex in-app browser at 320 by 844 CSS pixels:

- The page title still read `TTB Label Verifier`.
- The main content column still measured 288 CSS pixels with no horizontal
  overflow.
- Match, Mismatch, and Human review examples each rendered the expected result
  title and again moved focus to the result `SECTION` with
  `aria-labelledby="results-title"` and `data-results`.
- All three compact example buttons still measured exactly 48 CSS pixels high,
  and the deployed stylesheet still exposed both
  `.button-compact { min-height: 48px; }` and `.button { min-height: 48px; }`.
- A submit attempt with every other required field completed and no file
  selected again focused the `label_file` control and exposed the browser's
  native `Please select a file.` message.
- The browser console remained free of warning and error entries.

The unchanged public deployment then received one bounded PNG-only live drift
check:

- `GET /healthz` returned HTTP 200 with `{"status":"ok"}`.
- `GET /` returned HTTP 200 with the expected `no-store`, HSTS, CSP, COOP,
  permissions, referrer, MIME-sniffing, and anti-framing headers.
- `clean-equivalent` stayed correct twice: a 5.262-second cold request and a
  4.502-second warm request.
- `conflicting-abv-proof` stayed correct twice: a 4.817-second cold request and
  a 4.509-second warm request, preserving the contradictory-evidence Mismatch
  boundary.

Both warm requests again stayed under five seconds. The one 5.262-second cold
request is retained as timing truth, not averaged away or treated as a blocker
after correctness and warm behavior remained stable.

## August 13 malt-beverage and supported-format finalization

The submission-finalization pass added one malt-beverage fixture limited to the
common fields in the take-home brief and made the live runner generate PNG,
JPEG, WebP, and one-page PDF artifacts reproducibly. The PDF was rendered back
to a raster image and visually inspected before live use; it had one page with
no clipping or visible layout defect.

The first format sweep against the preceding deployment exposed an actual
interoperability defect rather than merely checking file acceptance:

- The new malt-beverage PNG produced complete intended Match results at 4.860
  and 4.504 seconds.
- Clean PNG produced complete intended Match results at 4.726 and 4.393
  seconds.
- Clean JPEG produced complete intended Match results at 5.869 and 4.521
  seconds.
- Clean one-page PDF produced complete intended Match results at 4.875 and
  4.497 seconds.
- Clean WebP returned conservative Human review fields twice at 4.446 and
  2.770 seconds because Document Intelligence evidence was absent; Azure OpenAI
  evidence alone was preserved.

The original live runner raised when provider evidence was absent, which hid
the summary on the first WebP attempt. It now records missing-provider evidence
as an accuracy issue, preserving partial results and returning a nonzero gate
without crashing. The application fix validates and decodes WebP in memory,
rejects images over 40 million pixels or normalized output over 10 MB, converts
the content to PNG without adding storage, and sends that supported format to
both configured providers. Automated regression coverage verifies valid and
unreadable WebP behavior plus the generated signatures for all four formats.

The clean isolated-clone gate then passed with 100 automated tests, 11
deterministic cases, 8 handled-error scenarios, dependency checks, formatting,
lint, JavaScript syntax, runtime configuration, executable evidence claims, 11
generated visual fixtures, and workspace validation for 665 tracked files.

Exact commit `5f78ea1` was archived from Git and deployed application-only to the
existing `ttb-review` environment; infrastructure was not reprovisioned. The
deployment completed successfully in 2 minutes 21 seconds. The first WebP request
immediately afterward hit a 41.645-second transport failure. The next reachable
request returned a complete intended Match with both providers at 6.637 seconds.
A warmed bounded recheck then returned two more complete intended Match results
at 6.311 and 5.985 seconds. The correctness defect is closed, but the measured
warm request missed the five-second target.

The same exact deployment then received the remaining bounded regression gate:

- Clean PNG: complete intended Match results at 4.993 and 4.725 seconds.
- Clean JPEG: complete intended Match results at 4.587 and 4.554 seconds.
- Clean one-page PDF: complete intended Match results at 5.030 and 4.665
  seconds.
- Malt-beverage PNG: complete intended Match results at 6.242 and 4.505
  seconds.
- `GET /healthz`: HTTP 200 with `{"status":"ok"}`.
- `GET /`: HTTP 200 with `no-store`, HSTS, CSP, COOP, permissions, referrer,
  MIME-sniffing, and anti-framing headers.

This proves the four advertised formats for one clean synthetic label and the
brief's common fields for one malt-beverage layout. It does not prove every
encoder, multi-page PDF, real-world photograph, beverage-specific rule, or a
five-second SLA. Batch upload and difficult-image recovery remain stretch work.
