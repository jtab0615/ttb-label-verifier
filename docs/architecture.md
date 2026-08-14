# Architecture

## Decision-support boundary

The application supports a compliance agent by extracting evidence and applying
repeatable comparisons. It does not approve a label. Uncertain, conflicting, or
unsupported checks are made visible to the reviewer instead of being converted
into a pass.

## Runtime flow

1. The FastAPI application validates an in-memory upload and application fields.
2. Azure AI Document Intelligence extracts text, geometry, confidence, and
   supported font evidence.
3. Azure OpenAI returns semantic fields through a strict schema.
4. The application reconciles the sources. Conflicts become human-review results.
5. Pure deterministic code compares fields and validates the warning.
6. The UI renders application values, label evidence, and reasons.

The Azure extraction operations run concurrently. The browser communicates
only with the application; it does not call model providers directly.

## Deployment shape

The deployment is one native Python application on a Basic Azure App Service plan
with Always On enabled to avoid demonstration cold starts. A user-assigned managed
identity provides Azure service access. The prototype has no database or object
storage. App Service was selected after the new subscription rejected Azure
Container Registry remote-build tasks; it preserves the review experience without
requiring a reviewer workstation container runtime.

Infrastructure is declared with Bicep and Azure Developer CLI. The review
environment uses a user-assigned managed identity for cognitive-service access,
with local authentication disabled on those services. The
application emits privacy-safe timing, status, and error-category logs to standard
output. Log Analytics and Application Insights are provisioned for platform health;
application-level Azure Monitor request, dependency, and privacy-bounded event
instrumentation is enabled through managed identity and has been verified live.

See [Azure deployment](deployment.md) for the resource shape and operator commands.

## Architectural decisions

- [ADR 0001: Hybrid extraction with deterministic decisions](decisions/0001-hybrid-deterministic-verification.md)
