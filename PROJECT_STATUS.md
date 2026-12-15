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
- A full dependency security scan. A clean Windows Python 3.11.9 install passed; the copied original `.venv` points to a different machine and was preserved unchanged. Verification used ignored `.tools/verification-venv`. Dedicated EC2 installation results are recorded below.
- PostgreSQL/Redis, Docker, Flutter, live streaming, production load/recovery and unattended cloud backup restoration.
- Starlette TestClient emits a deprecation warning about httpx; tests pass. A compatible test-client dependency update is still required for clean CI.

## Remaining boundaries

The full Phase 1 gate is **not complete**: PostgreSQL RLS, composite ownership constraints, MFA, password recovery, mobile token rotation and container validation remain. API tenant tests are not PostgreSQL RLS tests.

Local constraints: single API worker; in-process limits and two study slots; synchronous SQLite; bounded lists (100 datasets/runs/audit events, 200 strategies/users), no cursor pagination; private tenant per user, no sharing; instrument master requested per import; no durable job queue/recovery for interrupted studies.

Full indicators/options analytics, condition trees, complete SDK lifecycle, independent scanners, instrument/history revision catalog, contract/partial-fill simulation, paper trading, optimization, replay, live execution/risk/reconciliation, notifications, subscriptions, Flutter and production cloud architecture remain pending.

CSV provenance/calendar completeness is unverified. Index studies have no contract quantity, margin, tax, intrabar stops or verified brokerage model. Synthetic sessions are generated, not an exchange calendar. Keep results labeled accordingly.

The user's existing dedicated EC2 now hosts the private research release. No additional AWS resources, outbound invitation emails, paid services or real orders were created. Production readiness is not claimed.

## Source transfer preparation - 15 December 2026

Source was published to `uddraut/umeshraut.com` on `main` and cloned to the user's dedicated `ubuntu@13.232.164.76:/home/ubuntu/umeshraut`. Ignore rules exclude database sidecars, SSH/AWS configuration, private-key containers and local tools. The existing UMEX server was not accessed or modified.

## Dedicated EC2 research deployment - 15 December 2026

- Verified Ubuntu 26.04.1 LTS and actual instance type **t3.small** (the initial user description said t3.micro); no instance resize or new AWS resource was performed.
- Fresh Python 3.14.4 dependencies, `pip check`, all 19 backend tests in temporary databases, and Node.js 22.22.1 frontend typecheck/build passed on EC2.
- `umeshraut.service` runs one unprivileged loopback worker. SQLite state is isolated in `/var/lib/umeshraut`, at Alembic head `3a24bc5bafae`. The real owner was created through the setup API; no synthetic datasets or test accounts were inserted.
- User changed GoDaddy DNS. Authoritative DNS and Cloudflare resolver both returned `13.232.164.76`; external HTTP challenge access passed.
- Nginx HTTPS and a separate site password protect `https://umeshraut.com`. Certificate expiry: 15 March 2027. Ubuntu's packaged Certbot 4.0.0, renewal timer and Nginx deploy hook are active; renewal dry run including the deploy hook passed.
- External TLS verification passed: unauthenticated site 401, authenticated health 200 (`local_research`, live trading false), public bootstrap 403, owner login/me and secure HttpOnly SameSite cookie checks, portal HTML 200 and logout. Chrome desktop and 390px mobile-emulation render/login checks subsequently passed with no runtime errors or mobile horizontal overflow. Verification sessions were logged out. These checks targeted the verified AWS IP with hostname certificate validation, not the user's phone network.
- `ceo@umeshraut.com` is the owner login and certificate contact; an email inbox has not been provisioned and DNS has no MX record. Passwords are stored only in an ignored, restricted local credentials file.
- Both apex and `www` have valid TLS; `www` redirects to the apex. External redirect/TLS 1.2 checks and renewal dry run for both names passed. Automatic backup/restore, load/security acceptance, real Kite login and production architecture remain unverified or incomplete. Elastic IP assignment and security-group configuration were not changed.
- DNS propagation is still incomplete on the local Windows network: its normal resolver returned the old `119.18.54.14` address even after clearing the local cache, causing a certificate-name mismatch. External checks above targeted the verified new IP while validating TLS for `umeshraut.com`; authoritative DNS and Cloudflare already agree on the new address. Do not bypass certificate validation or enter credentials on the old site; wait for the resolver cache to expire.
- Google public DNS also resolved apex and `www` to the new server. The user reported a mobile secure-connection error; the exact phone URL/network and successful real-device access remain unconfirmed. A separate temporary Chrome profile on the PC maps only this domain to the verified IP while retaining TLS validation; this does not change phone DNS.
