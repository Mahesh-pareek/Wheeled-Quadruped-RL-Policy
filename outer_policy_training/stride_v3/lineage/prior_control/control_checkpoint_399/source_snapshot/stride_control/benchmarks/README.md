# Historical training source

This directory preserves the implementation used by its parent training stage.
The experiment record lists original source hashes.

## 01 — Read in context

[Parent guide](../READING_GUIDE.md) identifies the training stage.

## 02 — Contents

| Entry | Purpose |
|---|---|
| [baseline_protocol.json](baseline_protocol.json) | Original protocol or experiment record. |
| [baseline_triage.csv](baseline_triage.csv) | Original benchmark measurements. |
| [feedback_sweep.csv](feedback_sweep.csv) | Original benchmark measurements. |
| [feedback_sweep_protocol.json](feedback_sweep_protocol.json) | Original protocol or experiment record. |

## 03 — Reproduction

Use the complete original release for historical training. Copy a snapshot
only into an isolated reproduction checkout. The old README may describe a
three-actor ancestor or an unpromoted experiment; it does not describe the
five-actor Stride release or today’s combined team policy.

## Notes

Original source and historical README bytes are preserved. Their relative
links refer to the original repository layout. The stage experiment record
lists exact source hashes. Parent guides explain missing artifacts and renames.
