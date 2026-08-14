# Prototype threat model

## Assets

- Uploaded label artwork and application values
- Azure service credentials and managed identities
- Model/OCR outputs
- Availability and cost budget of the public demonstration

## Primary risks and controls

| Risk | Prototype control |
| --- | --- |
| Sensitive upload retention | Process in memory; no database or object storage |
| Content leaked through logs | Log timings, result counts, and error categories only |
| Malicious or oversized file | Allowlisted media types, matching file signatures, 10 MB limit, no local document parser, provider timeouts |
| Prompt injection in label text | Treat label content as untrusted data; no tools or actions available to the model |
| Hallucinated field | Reconcile with OCR evidence; route conflicts or low confidence to review |
| Incorrect automatic pass | Conservative status precedence and curated false-pass tests |
| Slow or partially unavailable provider | Independent shared deadline; retain only completed evidence; confidence cap and explicit human-review notice for partial results |
| Browser retention or embedding | Dynamic-response `no-store`, restrictive CSP, anti-framing, no-referrer, and permissions headers |
| Public endpoint abuse | Request-size limit, two concurrent reviews, 30 starts per rolling minute per instance, provider quota, and Azure budget alerts |
| Secret exposure | Managed identity in Azure; local secrets only in ignored `.env` |

The public networking, in-process abuse controls, lack of authentication, and
absence of antivirus scanning are accepted prototype limitations. See the
[dated security, privacy, cost, and operations review](security-privacy-cost-review.md)
for live evidence, cost ownership, and residual-risk decisions.

## Explicit exclusions

This is not a production security assessment, privacy impact assessment,
authorization package, or FedRAMP determination.
