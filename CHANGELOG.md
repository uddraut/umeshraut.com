# Change log

## 2026-12-15 - Mobile access and www HTTPS follow-up

- Expanded the dedicated server certificate to apex and www; added canonical HTTPS redirect and updated the install guide. Both names resolve to the new IP on Google public DNS.
- Verified external www redirect, apex TLS 1.2, two-name renewal dry run and Chrome 390px mobile-emulation login/render/logout without overflow or runtime errors. The browser test helper was corrected to open mobile navigation before logout; no app change was needed.
- Local network DNS still cached the former server. Real-phone access remains unconfirmed pending the exact error screenshot; SSL validation was never disabled. No schema or application-code changes.

## 2026-12-15 - Dedicated EC2 research deployment

- Published source to GitHub and installed it on the user's separate Ubuntu 26.04.1/t3.small EC2. Preserved the existing UMEX server.
- Built frontend and passed all 19 temporary-database backend tests plus dependency consistency checks on Python 3.14.4/Node 22.22.1.
- Initialized the unchanged SQLite migration and real owner account; added one-worker systemd, private state, Nginx site password, Let's Encrypt HTTPS and tested renewal timer/hook.
- Verified user-updated DNS, external TLS/API login, secure cookies, protected bootstrap and logout. No test accounts or synthetic datasets added to deployment state; no schema or application-code change.
- Recorded remaining production, mailbox, www, backup/recovery and real broker verification gaps. Guide now uses the Ubuntu Certbot package actually installed.

## 2026-12-15 - New EC2 command guide

- Added docs/AWS_SETUP.md for the user's new `umeshraut.com` EC2 instance only: guarded checkout, dependencies, test/build commands, persistent state, single-worker systemd, private owner bootstrap, protected Nginx HTTPS, Certbot renewal and backed-up updates.
- Preserved the existing UMEX server and local runtime behavior. This is a command guide; no remote deployment or Linux service validation was performed. No schema or application-code change.

## 2026-12-15 - GitHub source transfer preparation

- Initialized the source repository on `main` for `uddraut/umeshraut.com`; preserved local configuration and runtime state.
- Expanded ignore rules for databases/sidecars, local tools, AWS/SSH configuration and private-key containers.
- Documented Linux checkout, fast-forward-only AWS updates and loopback access through an SSH tunnel; no cloud deployment or live activation performed.
- Verified 19 backend tests and `pip check` in a fresh Windows Python 3.11.9 environment; frontend typecheck/build passed. The copied original venv remains unchanged. Linux/AWS verification and the existing Starlette TestClient deprecation remain outstanding.

## 2026-12-15 — 0.1 local research application

- User confirmed a new build; implemented the first analysis workflow on the audited empty workspace.
- Added FastAPI, SQLAlchemy/Alembic local persistence, private identity/session/invitation flows and API access checks.
- Added encrypted Kite credential handling and read-only official authentication/historical adapter.
- Added validated datasets, EMA/RSI strategy plugins, immutable configurations, deterministic point studies and reports.
- Added responsive React/TypeScript terminal, Lightweight Charts, CSV export and research comparison.
- Added isolated backend and browser tests. Fixed chart resize instability and mobile overflow found during QA.
- Kept real orders unavailable; recorded PostgreSQL/MFA/workers/mobile/AWS and advanced quant work as pending.

## 2026-12-15 — Phase 0 review package

- Audited the empty `D:\umex` workspace without changing existing configuration.
- Defined modular architecture, identity/data/execution ownership boundaries and phase acceptance gates.
- Added database, security, API, strategy and deployment proposals.
- Added a local allowlisted architecture-document viewer; no application or trading features enabled.
