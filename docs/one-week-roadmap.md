# One-week final-candidate roadmap

## Objective and freeze rule

Freeze a defensible GS-14/15 take-home no later than Friday, August 14, 2026.
August 15–16 are contingency only. The candidate freezes when no known,
specific, evidence-backed improvement remains in correctness, reviewer UX,
performance, accessibility, security, testing, publication, or documentation.

This does not claim that software can never be extended. Batch processing,
difficult-image correction, production controls, ATO, formal Section 508
certification, and FedRAMP work remain explicit future scope unless a core gate
exposes a release-blocking reason to revisit them.

## August 11: deployed truth and first-time-user audit

- Verify health and prove the contradictory ABV/proof correction is deployed.
- Run every curated correct, wrong, uncertain, warning, beverage, import, and
  layout label twice without dropping slow or failed attempts.
- Exercise the public page as a reviewer with no local context: examples,
  required input, missing-file error, result focus, narrow reflow, and console.
- Turn each concrete ambiguity or false-pass risk into code, tests, or a bounded
  limitation.

**Exit:** complete for the evidence matrix. Twenty of twenty live requests
produced the intended outcome; all ten measured warm requests were under five
seconds with a 4.478-second median. The first-screen clarity correction is
deployed and reverified.

## August 12: close defects and redeploy

- Complete the no-upload/required-field clarity change and regression coverage.
- Run all local quality, deterministic, error, evidence, fixture, and workspace
  gates from the isolated clone.
- Deploy the exact reviewed package and repeat desktop, 320-pixel, example,
  missing-file, security-header, health, and selected live-label checks.
- Record actual results and keep any provider variance visible.

**Exit:** no known critical correctness, recovery, or low-technical-comfort UX
defect; GitHub branch and Azure deployment contain the same reviewed behavior.
Completed ahead of schedule on August 11. Post-deployment selected-label checks
remained correct; a five-warm clean sample had a 4.468-second median with one
5.393-second provider outlier retained in the evidence.

## August 13: independent release audit

- Complete keyboard, reduced-motion, error-announcement, link, and native
  screen-reader checks where action-time approval is available.
- Recheck upload boundaries, privacy-safe telemetry, managed identity, role
  scope, retention, budget alerts, security headers, and no-apply IaC preview.
- Rehearse from only the deployed URL and employer-visible source package as a
  reviewer with no project history.
- Resolve every material defect; document formal or production-only boundaries.

**Exit:** no known high-impact accessibility, security, privacy, cost,
reproducibility, or reviewer-journey defect.

## August 14: publication and final-candidate freeze

- Re-run all release gates, selected live checks, Azure health, GitHub CI,
  ignored-secret review, and commit/deployment identity checks.
- Publish an employer-accessible project-only source repository after explicit
  repository-creation and visibility approval.
- Assemble the GS-14/15 evidence brief: problem framing, architecture, tradeoffs,
  measurements, limitations, runbook, deployed URL, and source link.
- Tag the final candidate by exact source commit and dated deployment evidence.

**Exit:** healthy deployed URL, employer-accessible source, green CI, practiced
demonstration, evidence package, and zero known specific release-blocking
improvement.

## August 15–16: contingency only

Use this buffer only for a verified defect, Azure/provider instability, native
accessibility correction, or employer-facing application packaging. Do not add
speculative scope.

## Publication decision gate

The current workspace repository is private and contains unrelated projects. An
employer-facing source link should use a clean project-only repository or an
intentionally shared private repository. Creating a repository or changing
visibility requires explicit owner approval; no personal workspace history or
unrelated project content may be exposed.

The project-only package is prepared with standalone CI and ignore rules. A
fresh Python 3.12 installation from its clean archive passed the executable
release gates, and archive rules omit internal agent/workspace metadata. The
remaining decision is authorization to create and publish the employer-facing
repository.

## Non-negotiable release gates

- No false automatic pass in any curated case.
- Exact statutory warning and contradictory quantity evidence remain
  deterministic and detectable.
- Missing, conflicting, or low-confidence evidence remains Human review.
- Every handled failure gives a useful next action and retains no submitted data.
- CI and clean-environment reproduction pass without Azure credentials.
- The public review URL is healthy and the three no-upload decision paths work.
- Performance evidence reports observed distributions and variability, not an SLA.
- No production, approval, ATO, Section 508 certification, or FedRAMP claim.
