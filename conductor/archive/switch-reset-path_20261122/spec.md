# Spec — CDC rehearsal on the generic switch reset (all-Rust Stage A P0.4)

gluon renamed `user-switch-reset.sql` to `switch-reset.sql`, its slot now
`debezium_<current_database()>`, so every service can switch implementation.
`tests/integration/test_cdc_stack.py` rehearses the renamed file.

Acceptance: `test_cdc_stack.py` passes (still the user database, slot `debezium_user`).
