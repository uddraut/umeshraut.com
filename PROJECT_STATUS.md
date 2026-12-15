# Actual project status

Updated: 15 December 2026. Release: 0.1 local research vertical slice.

The user confirmed there is no existing system to reuse and asked for a new build. Development proceeded with the agreed analysis-first workflow. Phase 0 remains in the original audit documents.

## Working locally

- FastAPI and built React/TypeScript portal at http://localhost:8000.
- SQLite persistence through SQLAlchemy and initial Alembic migration `3a24bc5bafae`.
- One-time loopback owner setup, scrypt passwords, hashed opaque sessions, admin invitations, one-use activation, suspension/revocation and research/trading/read-only roles.
- Owner/tenant-filtered private objects and CSV exports; per-user Kite credentials encrypted using Fernet.
- Official Kite login, session-bound callback nonce/replay protection, verification/expiry handling, NSE NIFTY lookup and historical adapter.
- Dataset library, generated sample and CSV ingestion; 80-10,000 candles, stable content hashes, OHLC/time validation and source labels.
- EMA crossover/RSI recovery plugins, versioned configs, deterministic next-open long/flat point studies, reports, outcomes, saved runs and CSV export.
- Responsive UI: research, library, history/comparison, broker/data, user management and audit history.
- Real order endpoint always rejects. No live order implementation or enabling switch.

## Verification results

- Backend suite: 19 tests passed on 15 December 2026 in a fresh isolated Python 3.11.9 environment; temporary databases and mock brokers only. `pip check` passed.
- Tested fresh temporary-database migration and idempotent upgrade, bootstrap/CSRF, login/logout, invitations, suspension, read-only access, tenant/object isolation, encrypted/redacted secrets, mocked callback/expiry, version pinning, deduplication, reproducibility, indicator fixtures, future-data independence, next-open fills, costs and invalid input.
- TypeScript check and Vite production build passed, including the GitHub transfer verification on 15 December 2026.
- Edge headless workflow passed: setup/login, sample data, charts, analysis, signals, assumptions, strategy saving, history, CSV download, mobile navigation, no mobile horizontal overflow, no browser runtime errors.
- Desktop and 390px mobile screenshots inspected. Chart resize instability and mobile grid overflow found in QA were fixed.
- HTTP health returned status=ok, mode=local_research, live_trading=false.
- npm installation audit reported zero vulnerabilities for installed frontend dependencies.
- Test data is separate: temporary databases or `.local/browser-qa`. No default/seeded account is inserted into the normal application database.

## Not verified

- Real Kite login, entitlement or historical download with the user's account; only mocked adapter/session behavior tested.
- Linux/AWS installation and a full dependency security scan. A clean Windows Python 3.11.9 install passed; the copied original `.venv` points to a different machine and was preserved unchanged. Verification used ignored `.tools/verification-venv`.
- PostgreSQL/Redis, Docker, AWS, Flutter, live streaming, production load/recovery.
- Starlette TestClient emits a deprecation warning about httpx; tests pass. A compatible test-client dependency update is still required for clean CI.

## Remaining boundaries

The full Phase 1 gate is **not complete**: PostgreSQL RLS, composite ownership constraints, MFA, password recovery, mobile token rotation and container validation remain. API tenant tests are not PostgreSQL RLS tests.

Local constraints: single API worker; in-process limits and two study slots; synchronous SQLite; bounded lists (100 datasets/runs/audit events, 200 strategies/users), no cursor pagination; private tenant per user, no sharing; instrument master requested per import; no durable job queue/recovery for interrupted studies.

Full indicators/options analytics, condition trees, complete SDK lifecycle, independent scanners, instrument/history revision catalog, contract/partial-fill simulation, paper trading, optimization, replay, live execution/risk/reconciliation, notifications, subscriptions, Flutter and cloud deployment remain pending.

CSV provenance/calendar completeness is unverified. Index studies have no contract quantity, margin, tax, intrabar stops or verified brokerage model. Synthetic sessions are generated, not an exchange calendar. Keep results labeled accordingly.

No AWS resources, outbound invitation emails, paid services or real orders were created. Production readiness is not claimed.

## Source transfer preparation - 15 December 2026

The user requested publication to `uddraut/umeshraut.com` and supplied a new dedicated AWS target: `ubuntu@13.232.164.76`, `/home/ubuntu/umeshraut`, `umeshraut.com`, Ubuntu 26.04 LTS/t3.micro. Git was initialized on `main`; the target repository was verified to have no refs before the first publication. Ignore rules also exclude database sidecars, SSH/AWS configuration, private-key containers and local tools. DEPLOYMENT_GUIDE.md describes loopback checkout/update instructions; docs/AWS_SETUP.md provides the requested new-server commands for dependencies, isolated tests, systemd, protected Nginx HTTPS, certificate renewal, backups and fast-forward updates. Linux/Nginx/systemd commands have not been executed here. No AWS checkout, migration, DNS change or service restart has been performed. The existing UMEX server must remain untouched.
