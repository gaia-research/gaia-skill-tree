# Steward PR-maintenance TLS tests: hermetic against inherited CA overrides

Date: 2026-12-06. Umbrella: #2668. Replaces the approved part of #2669, which was closed by founder decision.

## What / why

`HttpsTransport` deliberately refuses `SSL_CERT_FILE` / `SSL_CERT_DIR` trust overrides. Boxes behind a TLS-inspecting proxy export one, so three Steward PR-maintenance tests failed there for environmental reasons. The tests now clear the CA override variables (via `monkeypatch.delenv`) except the one under test.

Only this isolation is carried over. The PyPI publication gate and the suite-root validator parts of #2669 were vetoed and are not included.

## Changes

- `tests/steward/prmaintenance/test_executor.py`: clear `SSL_CERT_FILE`, `SSL_CERT_DIR`, `REQUESTS_CA_BUNDLE` in the redirect/retry transport test.
- `tests/steward/prmaintenance/test_r19_review_regressions.py`: clear the SSL overrides in the TLS-override refusal test and the invalid-route test.
- `tests/steward/prmaintenance/test_readiness_safeguards.py`: the untrusted-certificate test cleared only `SSL_CERT_FILE`; it now also clears `SSL_CERT_DIR` and `REQUESTS_CA_BUNDLE` (third file, reviewer nit).
- `executor.py` is unchanged; the security behavior is unchanged.

## Verification (env had `SSL_CERT_FILE=/root/.ccr/ca-bundle.crt` inherited)

- Branch: `python -m pytest -q tests/steward/prmaintenance` gave 415 passed, 2 warnings.
- origin/main, same env: `python -m pytest -q <both test files> -k "https_mutation_transport or ssl_trust or invalid_route"` gave 3 failed, 1 passed (redirect/retry test, `ssl_trust...[SSL_CERT_DIR]`, invalid-route test).
- `git diff origin/main --stat`: the two test files plus this handover only.

## Observed flake (pre-existing)

`test_trusted_certificate_sends_one_bearer_request_and_ignores_proxy_environment` in `test_readiness_safeguards.py` was seen to fail once under load only. It is pre-existing, not caused by this change, and passes in isolation.

## Review

Independent review on the exact HEAD is pending.
