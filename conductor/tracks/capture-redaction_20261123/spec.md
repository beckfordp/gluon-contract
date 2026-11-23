# Spec — capture redaction: no laptop paths in the all-Rust captures

## Overview
The six all-Rust Stage A captures (`contracts/<service>/capture.sh`: cart, catalog,
inventory, order, payment, fulfilment) write the JVM's `stdout.log` as is, so it holds
the laptop's home path; the older capture scripts replace it (`/Users/<user>/<path-to>/gluon`,
gluon bin/sandbox-export's CAPTURE_EDITS). gluon's sandbox export refuses them (private-data
scan; all-Rust Stage B, B6).

## Requirements
- Each of the six `capture.sh` redacts `stdout.log` once the service stops: the gluon
  checkout → `/Users/<user>/<path-to>/gluon`, then `$HOME` → `/Users/<user>`.
- The six committed captures redacted the same way (paths only; nothing else changes).
- A unit test: no file under `contracts/` names a home directory but the placeholder.

## Acceptance
- The test red before, green after; the unit suite, ruff and mypy green.
- gluon's `bin/sandbox-export --no-plans` finds none of these files.

## Out of scope
- Recapturing; changing what is captured.
