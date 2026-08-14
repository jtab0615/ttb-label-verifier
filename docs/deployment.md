# Azure deployment

The review environment is deployed with Azure Developer CLI and Bicep. It creates
one Basic Azure App Service plan, Azure AI Document Intelligence, an Azure OpenAI
`gpt-5-mini` deployment, managed identity, and short-retention observability
resources. Uploaded labels remain in application memory and no storage account or
database is provisioned.

Application telemetry uses the same user-assigned managed identity with the
least-privilege Monitoring Metrics Publisher role. Local Application Insights
authentication is disabled. The application exports request traces and only its
bounded operational logs: timing, outcome, provider name, and error category.
Uploaded images, OCR text, and application field values are never intentionally
logged. Failed telemetry is not persisted to local offline storage, and a
telemetry initialization failure does not make the review app unavailable.

The web app sends dynamic responses with `Cache-Control: no-store` and explicit
browser security headers. Before any cloud call, it enforces an allowlisted media
type, matching file signature, and 10 MB size limit. Cloud-backed work is bounded
to two concurrent reviews and 30 starts per rolling minute per runtime instance.
Those in-process limits are demonstration safeguards, not enterprise edge or
denial-of-service protection.

Document Intelligence and Azure OpenAI share one bounded review deadline but
complete independently. If one finishes before the deadline, its evidence and
timing are retained while unresolved fields remain in human review and the page
discloses **Partial cloud evidence**. If neither finishes, the request returns the
handled timeout state. Document Intelligence also receives explicit connection,
read, and poller deadlines so a stalled long-running operation does not erase a
completed model result.

## Deploy

Authenticate and deploy from this project directory:

```bash
azd auth login
azd env new ttb-review
azd env set AZURE_LOCATION westus3
azd env set AZURE_BUDGET_CONTACT_EMAIL reviewer@example.gov
azd up
```

The deployment uses one Basic B1 Linux worker with Always On enabled for a
responsive review demonstration. Azure AI use is consumption based. The model
deployment is Global Standard with a small 10-thousand-token-per-minute capacity
allocation; that is a quota limit, not a reservation or guaranteed spend.
`requirements.txt` mirrors the runtime dependencies for App Service's Oryx
builder; `pyproject.toml` remains the authoritative local package definition.
The semantic extractor uses low-detail image input because Document Intelligence
is the authoritative OCR path; this reduces model latency and image-token cost.
It also uses minimal reasoning for schema-constrained extraction. The OpenAI
`verbosity` hint is intentionally omitted because the live Azure Responses
endpoint rejects that otherwise documented parameter.

The semantic prompt explicitly distinguishes the consumer-facing brand from the
business named after phrases such as `distilled and bottled by`. A measured
high-detail experiment reduced latency reliability without eliminating field
drift, so low detail remains the evidence-backed default.

A $75 monthly resource-group budget sends forecast alerts at 80 percent and an
actual-cost alert at 100 percent. Azure budgets notify; they do not stop or cap
resources automatically.

## Validate and operate

After deployment, confirm `/healthz`, the synthetic sample, and one synthetic
label upload. Run `python scripts/run_live_smoke.py <url> --attempts 2` for a
quick smoke check or `--attempts 11` for ten measured warm requests. Use
`azd monitor --overview` for Azure health and metrics. Logs must contain only
timing, outcome, and bounded error-category data.

Also verify that the home page returns `Cache-Control: no-store`,
`Content-Security-Policy`, `Strict-Transport-Security`, and
`X-Content-Type-Options: nosniff`. The dated
[security, privacy, cost, and operations review](security-privacy-cost-review.md)
records the live configuration evidence and remaining prototype risks.

## Remove the review environment

When the reviewer no longer needs the URL, `azd down` removes the resource group
after an interactive confirmation. This is destructive and should be run only
with explicit approval.

This prototype is not an authorization to operate, a production system, or a
claim of FedRAMP readiness.
