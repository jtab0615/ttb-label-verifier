# TTB Label Verifier

TTB Label Verifier is a submission-ready take-home prototype for reviewing
alcohol label artwork against application data. It extracts label evidence,
compares common fields, and evaluates the federal government health warning
with deterministic rules. It is decision support for a human reviewer, not an
approval system.

## Current status

The single-label vertical slice, Azure extraction adapter, infrastructure, and
external review environment are live. Three curated examples let a reviewer
exercise Match, Mismatch, and Human review decisions without cloud credentials.
The August 11 ten-fixture matrix produced all 20 intended decisions and all 10
measured warm requests completed under five seconds. A later five-warm clean
sample remained correct with a 4.468-second median and one 5.393-second provider
outlier. On Thursday, August 13, 2026, a clean-clone deployment-alignment check
found the public review URL was still serving the older 46-pixel example-button
CSS from commit `f86ab34`; the reviewed branch head `1896116` was then redeployed
application-only, restoring the 48-pixel target-size contract and keeping the
selected live correctness checks green. A later unchanged-deployment drift check
kept `clean-equivalent` and `conflicting-abv-proof` correct while preserving a
6.008-second clean cold start as explicit evidence. Finalization commit `5f78ea1`
adds a malt-beverage common-field fixture and reproducible PNG, JPEG, WebP, and
PDF live upload coverage. The exact commit is deployed: all four formats return
the intended full Match with both Azure providers, although WebP's measured warm
request took 5.985 seconds. The project-only source is published for evaluator
review; native VoiceOver speech testing remains an explicitly documented limit,
not a claim of Section 508 certification.

Review environment: <https://ttb-label-nbdafljkb3gwi.azurewebsites.net/>

Public source: <https://github.com/jtab0615/ttb-label-verifier>

## Evaluator quick start

1. Open the review environment; no account or setup is required.
2. Select **Match example**, **Mismatch example**, and **Human review example**
   to see the three decision paths without uploading data.
3. Inspect the application and label evidence, plain-language reason, total
   comparison time, and individual provider timings for each result.
4. For a cloud-backed review, generate one of the eleven synthetic fixtures below
   and upload it with its declared application values.

For a seven-minute walkthrough, evidence to cite, failure fallback, and likely
questions, use the [reviewer demonstration runbook](docs/reviewer-runbook.md).

## Engineering at a glance

| Review question | Evidence-backed answer |
| --- | --- |
| Where does AI help? | Azure AI Document Intelligence reads exact text and layout while Azure OpenAI structures semantic fields; both run concurrently. |
| What makes the decision? | Auditable Python rules compare fields, quantities, and the statutory warning. AI does not issue the final status. |
| What happens when evidence is weak? | Missing, conflicting, or low-confidence evidence becomes **Needs human review**, never an automatic match. Completed evidence survives a single-provider timeout. |
| How is the Azure environment reproduced? | Azure Developer CLI and modular Bicep define App Service, both AI services, managed identity, scoped roles, monitoring, and budget alerts. |
| What is the current evidence floor? | 100 automated tests, 11 deterministic cases, 8 handled-error scenarios, live multi-layout checks, and a dated security/privacy/cost review. |
| How is uploaded data handled? | Files are validated and processed in memory; the prototype provisions no application database or object store and excludes submitted content from telemetry. |
| Does it meet five seconds? | The August 11 cross-fixture matrix completed 10/10 measured warm requests under five seconds with a 4.478-second median; a later five-warm clean sample completed 4/5 under five seconds with a 4.468-second median. The result is observed evidence, not an SLA. |
| Is this production or TTB approval? | No. It is a standalone decision-support prototype, not an approval, ATO, production, or FedRAMP claim. |

## Supported core workflow

- Enter application values for brand, class/type, alcohol content, net contents,
  producer, address, and optional country of origin.
- Upload one PNG, JPEG, WebP, or PDF label, or run the built-in Match, Mismatch,
  and Human review examples.
- Review field-level `Match`, `Needs human review`, `Mismatch`, and `Not assessed`
  outcomes with application and label evidence shown side by side.
- Validate the exact government-warning wording and supported formatting evidence.

Batch upload and difficult-image recovery are stretch goals.

## Prerequisites

- Python 3.11 or newer; the deployment image uses Python 3.12.
- Azure credentials only when Azure extraction mode is enabled.

## Install and run

Create and activate a project-local virtual environment, then install the
development dependencies needed for demo mode and the three no-upload examples:

Confirm that the interpreter used to create the virtual environment is Python
3.11 or newer. If your default `python` or `python3` is older, use any
installed 3.11+ interpreter instead, such as `python3.12`.

```bash
python -m venv .venv
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
python -m uvicorn app.main:app --reload
```

On Windows PowerShell, activate the environment with
`.\.venv\Scripts\Activate.ps1`. On macOS or Linux, use
`source .venv/bin/activate`.

Open `http://127.0.0.1:8000` and select **Match example**, **Mismatch example**,
or **Human review example**.

## Validate

GitHub Actions runs the same credential-free quality gates for TTB changes on
`main` and pull requests. The workflow uses Python 3.12, immutable action pins,
read-only repository permission, and no Azure credentials or deployment step.
If you started from the demo-only install above, add the Azure client packages
before running the full local gate. The automated suite imports the Azure
adapter module, but it still runs without live Azure credentials:

```bash
python -m pip install -e '.[azure,dev]'
```

Then run the equivalent local checks:

```bash
python -m pytest -q
python scripts/run_accuracy_review.py
python scripts/run_error_matrix.py
python scripts/check_runtime_config.py
python scripts/check_evidence_claims.py
python scripts/run_live_smoke.py \
  https://ttb-label-nbdafljkb3gwi.azurewebsites.net \
  --attempts 2 --fixture clean-equivalent \
  --upload-format png --upload-format jpeg \
  --upload-format webp --upload-format pdf
```

The live smoke command defaults to PNG and accepts repeatable `--upload-format`
values for PNG, JPEG, WebP, and PDF. It is intentionally manual because it uses
the deployed Azure services and should preserve provider variability as
evaluation evidence, not make ordinary source validation depend on cloud
availability or spend.

Build the employer-safe project-only publication bundle from the reviewed Git
content:

```bash
python scripts/build_publication_bundle.py
```

The command writes `build/publication/ttb-label-verifier-<shortsha>.zip`,
keeps the standalone GitHub Actions workflow, and fails if internal workspace
metadata such as `AGENTS.md` or `workspace.project.json` leaks into the archive.
The public repository is created from this validated archive so unrelated
workspace projects and private metadata are not included.

Generate all eleven privacy-safe visual fixtures for manual review or live upload:

```bash
python scripts/generate_sample_labels.py
```

The ignored `build/sample-labels/` output includes clean-equivalent, clear
mismatch, human-review, alternate-layout, wine, malt-beverage, imported-origin,
exact-warning mutation, and contradictory ABV/proof images. Use
`--case clean-equivalent` to generate only one case. These are synthetic
evaluation aids, not representative production data.

## Azure extraction

Set `TTB_EXTRACTION_MODE=azure` and provide the three non-secret Azure values in
`.env.example`. Local development may use ignored API keys. The deployed app
prefers its managed identity when keys are absent.

Azure AI Document Intelligence and Azure OpenAI run concurrently for image and
PDF uploads. Validated WebP content is converted in memory to PNG first because
that format is supported consistently by both configured Azure providers. The
OCR result supplies exact warning text and available font evidence; the vision
model supplies schema-constrained semantic fields. If one service fails, the
surviving evidence is returned conservatively for human review. If both fail,
the UI returns a bounded retry message.

Azure uses a native Python App Service deployment to avoid a workstation container
runtime. The tracked `Dockerfile` remains a reproducible container option; it runs
as an unprivileged user. Both hosts expose the health endpoint at `/healthz`.

## Configuration and data handling

Copy `.env.example` to `.env` for local settings. `.env`, `.local/`, generated
artifacts, virtual environments, caches, and logs are ignored by the workspace.

The prototype processes uploads in memory and does not intentionally retain
them. Telemetry must contain timing and error categories only, never images,
application values, or extracted label text. Uploads must also match their
declared PNG, JPEG, WebP, or PDF signature before any cloud call. WebP decoding
and normalization occur in memory without adding a persistence path. Dynamic
pages use `no-store` and explicit browser security headers; cloud-backed review
starts have bounded in-process rate and concurrency controls.

## Important limitations

- A `Match` means the supported comparisons succeeded; it does not mean TTB or
  legal approval.
- The prototype does not implement every beverage-specific labeling rule.
- Physical font size and characters per inch cannot be established from an
  arbitrary image without trustworthy scale metadata, so they are not assessed.
- AI and OCR can be wrong. Low-confidence or conflicting evidence is routed to
  human review.
- Azure deployment does not itself establish production, ATO, or FedRAMP readiness.

See [architecture](docs/architecture.md), [evaluation](docs/evaluation.md),
[Azure deployment](docs/deployment.md), [reviewer runbook](docs/reviewer-runbook.md),
[final evidence brief](docs/final-evidence-brief.md),
[requirements evidence](docs/requirements-evidence.md),
[one-week final-candidate roadmap](docs/one-week-roadmap.md), [threat model](docs/threat-model.md),
[security, privacy, cost, and operations review](docs/security-privacy-cost-review.md),
and [project progress](docs/project-progress.md).
