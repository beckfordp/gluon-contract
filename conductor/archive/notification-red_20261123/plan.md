# Plan — notification-service RED

- [x] Capture callees in notification_support; three topic modules; docs module `64f466b`
- [x] behaviours.md: NOTIF-D1/D2, F31 wording `64f466b`
- [x] Scala reference run (76/76); CI 493 passed, 95%; red evidence against
      notification-service-rs `9e9db81`: 24 functional red "not yet implemented", 2 docs
      "answered 404" (verify-port PASS) `64f466b`

## Review
Plan compliance yes; style per neighbouring modules; new unit test for
`HttpStub.forget_requests`; catalogue CLI test re-pointed (F16 now has a check). No findings.
