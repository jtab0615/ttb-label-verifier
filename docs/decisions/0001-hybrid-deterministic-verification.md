# ADR 0001: Hybrid extraction with deterministic decisions

- Status: accepted
- Date: 2026-07-30

## Context

Label review requires both visual judgment and exact, reproducible checks. A
language model alone cannot reliably prove exact punctuation or formatting, while
plain OCR alone cannot always identify which decorative text is the brand or type.

## Decision

Use Azure AI Document Intelligence for transcription, geometry, and font evidence;
use Azure OpenAI for schema-constrained semantic extraction; and make final field
and warning decisions in deterministic application code.

Source disagreement or insufficient evidence routes the field to human review.

## Consequences

- The decision logic is fast, testable, and explainable.
- Two extraction services add configuration and cost, but they can run concurrently.
- Exact text checks remain bounded by OCR accuracy.
- Physical font size stays explicitly out of scope without trustworthy scale data.
