# Security, privacy, cost, and operations review

Review date: August 5, 2026

Application upload-boundary addendum: August 13, 2026

## Scope and evidence

This review covers the take-home prototype's tracked application code and Bicep,
plus a read-only inspection of the deployed `ttb-review` Azure resource group. It
is a prototype risk review, not a security assessment, privacy impact assessment,
authorization package, ATO, or FedRAMP determination.

## Verified controls

| Area | Evidence | Result |
| --- | --- | --- |
| Resource boundary | Live resource inventory and `infra/` | Eight deployed resources; no database, storage account, queue, or search index |
| Workload identity | Live role assignments and Bicep | One user-assigned identity with exactly Monitoring Metrics Publisher, Cognitive Services User, and Cognitive Services OpenAI User |
| Local credentials | Live AI and Application Insights properties | Local authentication disabled for Document Intelligence, Azure OpenAI, and Application Insights |
| Transport | Live App Service configuration and Bicep | HTTPS-only, TLS 1.2 minimum for app and deployment endpoints, FTPS and remote debugging disabled |
| Upload boundary | `app/main.py` and tests | One allowlisted PNG, JPEG, WebP, or PDF under 10 MB; declared type must match its file signature before either AI service is called; validated WebP content is decoded and normalized to PNG in memory with a 40-megapixel limit |
| Retention | Live Log Analytics and Application Insights properties | 30-day telemetry retention; uploads have no application persistence path |
| Logging | Logging call review and telemetry tests | Application logs contain source names, timings, result counts, status, and bounded error categories/types—not images, OCR text, form values, or exception messages |
| Model request | Azure extraction adapter | Schema-constrained output, `store=False`, no tools or actions, and label content explicitly treated as untrusted data |
| Browser privacy | Response middleware and tests | Dynamic responses use `no-store`; CSP, anti-framing, no-referrer, permissions, MIME-sniffing, and HSTS headers are explicit |
| Abuse/cost guard | Application controls and tests | Two concurrent cloud-backed reviews and 30 review starts per rolling minute per runtime instance, with 429/503 retry guidance |
| Cost notification | Live budget and Bicep | $75 monthly resource-group budget; forecast alert at 80 percent and actual-cost alert at 100 percent; one notification contact configured |
| Recovery | Health check, timeout, and handled-error matrix | Always On, `/healthz`, 12-second provider timeout, partial-service degradation, and explicit manual-review fallback |

## Cost and shutdown ownership

The B1 App Service plan is the principal continuously running resource. Document
Intelligence, Azure OpenAI, and telemetry add usage-based charges. The $75 budget
is a notification threshold, not a spending cap or automatic shutdown control.
The repository owner is responsible for reviewing Azure cost alerts and removing
the review resource group with `azd down` after the evaluation window. Resource
removal remains an explicit, destructive action and is not automated.

## Residual risks and bounded decisions

| Residual risk | Prototype decision |
| --- | --- |
| The web app and AI service endpoints use public networking. | Accepted for a short-lived public review URL. A production design would evaluate authentication, private networking, edge protection, and agency network requirements. |
| Rate and concurrency controls are in-process and reset on restart; already-dispatched provider work may outlive an application timeout. | Appropriate as a demonstration cost guard, not represented as enterprise denial-of-service protection. Azure budget and model quota remain independent backstops. |
| Signature checks and bounded WebP decoding are not antivirus or content-disarm scanning. | Most accepted content is sent directly to the two configured Azure services; WebP is decoded and normalized in memory with Pillow before submission. Production malware-handling requirements need a separate decision. |
| Provider-side retention and data handling cannot be proven from application code. | Confirm the subscription's Azure AI data-handling terms, region, diagnostic settings, and agency privacy requirements before using real applicant material. Synthetic fixtures remain the evaluation default. |
| The public demonstration has no user authentication. | Deliberate for low-friction take-home review. It is not an authorization model for government operations. |
| Application Insights ingestion and query endpoints are public. | Local authentication is disabled and resource-scoped Azure authorization is required; private-link requirements remain outside this prototype. |

## Operator checklist

Before a reviewer session:

1. Confirm `/healthz` returns HTTP 200 and the home page includes the expected
   security and `no-store` headers.
2. Run the synthetic sample and one curated live image; do not use personal or
   real applicant information.
3. Confirm the Azure budget notifications remain enabled and the configured
   contact is current.
4. Review telemetry only for availability, latency, dependency, outcome, and
   bounded error-category signals.

After the evaluation window:

1. Confirm whether the public URL is still needed.
2. With explicit owner approval, run `azd down` and verify the review resource
   group is removed.
3. Retain only repository evidence and synthetic fixtures; do not export label
   content or telemetry containing unexpected sensitive data.
