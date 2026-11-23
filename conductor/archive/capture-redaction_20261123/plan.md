# Plan — capture redaction: no laptop paths in the all-Rust captures

## Phase 1
- [x] Task: failing test: no home path under `contracts/` but `/Users/<user>` `33a231b` (red: 6 stdout.log; first draft wrongly green, its allow-pattern fixed)
- [x] Task: the six `capture.sh` redact `stdout.log`; the six captures redacted `33a231b` (421 unit passed, ruff, mypy clean)

## Review
- /conductor:review (prompting off): plan met, test red then green, no findings. `sed -i ''` is BSD-only, as the laptop-only capture scripts already are.
