# ADR-001 — Reconstruct batch IDs from elapsed-time resets

**Status:** Accepted provisionally for this ordered V0.1 extract. **Date:** 2026-12-20.

## Context

The time-series CSV contains 113,935 rows but has no trustworthy 1–100 batch ID column. `Batch ID` has 47,361 unique values. Its `Batch reference(...)` field is binary. Elapsed time restarts at 0.2 h for each recorded run.

## Options

1. Trust source `Batch ID` — rejected (not a batch identifier).
2. Trust source `Batch reference` — rejected (only 0/1).
3. Infer transitions at decreases in `Time (h)` — **selected**, pending provenance verification.
4. Guess fixed batch length — rejected (batch lengths vary).

## Decision

Keep original row order. Define `derived_batch_id = 1 + cumulative_sum(Time(h).diff() < 0)`.

## Verification

99 decreases produce **100** runs. Every run starts at **0.2 h** and advances at **0.2 h** intervals. Statistics contains unique IDs **1–100**. The row-level fault reference is confined to runs **91–100**, matching the 10 fault batches in statistics.

## Consequences and limitations

- Deterministic only for this source ordering; re-sorting, truncation or concatenation may invalidate IDs.
- The run-to-statistics identity is **strongly supported but not independently verified against upstream source metadata**.
- Do not overwrite any source column. Future ingestion should preserve source hash, source index and derived ID separately.
- If a future file fails alignment checks, stop ingestion rather than silently assign plausible IDs.
