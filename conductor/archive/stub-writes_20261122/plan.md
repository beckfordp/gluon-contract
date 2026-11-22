# Plan — harness stubs answer writes (gluon all-Rust Stage A P0.3)

Spec: [spec.md](./spec.md).

## Phase 1: Writes

- [x] Task 1.1: unit tests red (6 failed), then `HttpStub` writes, `StubRequest.body`
- [x] Task 1.2: `ServiceProfile.writes`, `stub_writes`, the harness wires it
- [x] Task: Conductor - User Manual Verification 'Phase 1' (Protocol in workflow.md): `scripts/ci.sh` 470 passed, 95.50%

## Archive (2026-11-22)

Done (`df96a97`). Reviewed: no findings (GETs keep their answers; writes share the
scripted path). 470 passed, 95.50%.
