# Task and Release Readiness Checklist

- [ ] Task ID and requirement/story IDs are named in the change summary.
- [ ] Only the task's expected files/modules changed; no unrelated refactor.
- [ ] No application code is written while planning-only status remains.
- [ ] Acceptance checks are reproducible using synthetic data or mocks.
- [ ] Tests cover success, validation, authorization, failure, retry and privacy-sensitive paths as applicable.
- [ ] Formatting, static checks, tests, contract validation and secret/dependency review pass.
- [ ] Logs and test artifacts are redacted; no real personal data or secrets are committed.
- [ ] Documentation and task status reflect observed results only.
- [ ] Any new ambiguity or architecture deviation is recorded for review before dependent work.
- [ ] Phase security/privacy gate is satisfied before release or live data.
