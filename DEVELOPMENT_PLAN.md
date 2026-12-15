# Phase-wise development roadmap and acceptance criteria

## Active delivery update — 15 December 2026

The user authorized a new system, replacing the missing-existing-system assumption. The first working release brings a narrow analysis workflow forward: local identity + Kite historical adapter + strategy registry + index-point study + React reports. These pieces are implemented and tested as a vertical slice; the original full phase gates below remain unmet where listed in PROJECT_STATUS.md.

Next priorities are: validate the real Kite connection with the user's account; harden and migrate identity/data isolation to PostgreSQL with database constraints/RLS; add independent research workers and richer strategy definitions; then paper execution and mobile clients. Native Flutter, live execution and paid AWS deployment are not part of the completed local release.

No phase is accepted solely because files or UI screens exist. Each phase requires tests, actual results, updated status, documented decisions, and remaining gaps. The architecture review is the entry gate for Phase 1 under the supplied master prompt.

Source/deployment update (15 December 2026): source is published to `uddraut/umeshraut.com` (`main`) and deployed on the user's dedicated EC2 at `https://umeshraut.com`, with Nginx site authentication, TLS, single-worker systemd and separate SQLite state. Fresh Windows Python 3.11.9 and EC2 Python 3.14.4 environments passed 19 backend tests and `pip check`; frontend typecheck/build passed on both. DNS, external HTTPS/owner login, blocked public bootstrap and certificate renewal dry run passed. The existing UMEX server was excluded. This completes the requested private research installation, not Phase 10 production acceptance: recovery/load/security work, PostgreSQL and durable workers remain pending. No new paid infrastructure or live activation was performed.

Access follow-up: apex/www TLS and canonical redirects are verified, including a successful two-name renewal dry run. Desktop and mobile-emulation Chrome checks passed; the user's real-phone access is still awaiting confirmation because a secure-connection error was reported during DNS propagation.

| Phase | Deliverables | Acceptance gate |
| --- | --- | --- |
| 0 — Audit | Inventory, gaps, architecture, DB/security design, roadmap, missing inputs, local review | Evidence-backed empty-workspace report; all nine requested review topics; localhost responds; architecture reviewed before implementation |
| 1 — Foundation | FastAPI, PostgreSQL, Alembic, sessions, invitations, RBAC, tenants, basic admin APIs, local containers | Clean installation/migration; bootstrap/invite/login/logout/reset work; suspended sessions revoked; tenant tests pass against PostgreSQL RLS; docs and lockfiles reproducible |
| 2 — Broker/data | Broker ports, official Kite auth, encryption, instrument history, downloads, ticks, bars, health | Mock broker contract tests; no secret leakage; gap/dedup/correction tests; reconnect and stale-data tests; source/license visible; no order placement |
| 3 — Quant research | Indicator registry, SDK, safe JSON rules, versions, scanner, experiments, exports | Reference indicator fixtures; causality tests; JSON schema validation; separate post-signal outcomes; adding a strategy needs no core edits |
| 4 — Backtesting | Event simulator, cost/margin models, reports, replay, optimization workers | Repeated run yields identical artifacts; next-event execution; fees/slippage and ambiguous stop/target rules tested; OOS separation; cancellation/checkpoint/restart tests |
| 5 — User strategies | Version-pinned assignments, risk settings, consent records, lifecycle, subscription entitlements | Two users run one strategy with isolated capital/state; unauthorized transition rejected; version edits do not mutate deployments; expiry blocks new access safely |
| 6 — Paper trading | Virtual ledgers, fills, portfolio, reports | Full signal-to-order-to-ledger integration; restart reconciliation; fees and decimal accounting verified; broker placement impossible |
| 7 — Web apps | React admin and portal, builder, research/trading views, charts/tables | Tested real API flows, role-aware routes, responsive layouts, accessibility checks; all mock/replay data labeled; no inert controls presented as functional |
| 8 — Mobile | Flutter Android/iOS clients for auth, research, trading monitoring, push | Android/iOS builds and device flows; secure token storage; authenticated reconnect; background/closed app does not stop server workers |
| 9 — Live infrastructure | Durable intents, serialized queues, risk gates, orders/positions, reconciliation, emergency controls | Mock-broker integration, duplicate/partial/reject/uncertain submission/restart tests; per-user failures isolated; compliance and explicit live consent still required |
| 10 — AWS | Staging/production IaC, TLS, monitoring, backup, CI/CD, load tests | Approved provisioning only; private DB/Redis; restore drill, measured SLO/load results, rollback rehearsal; production deployment separately approved |

## Phase 1 implementation sequence after review

1. Validate a supported Python/dependency combination and Docker/Git availability; create isolated environment and exact lockfiles. Use synthetic fixtures only.
2. Scaffold the modular backend, settings validation, structured redacted logging, error envelope and `/api/v1` routes. Keep health liveness separate from dependency readiness.
3. Provision a local PostgreSQL/Redis Compose network without public DB ports. Create Alembic identity/RBAC/session/audit migrations and separate migration/application roles.
4. Implement tenant/owner-scoped repositories and RLS before adding user-owned features. Build two-user cross-tenant fixtures and pooled-connection tests.
5. Implement local admin bootstrap, invitations, password setup/login/reset, revocation, role restrictions and rate limits. Use a local delivery sink for invitation emails until a provider is configured; no outbound messages without authorization.
6. Add basic admin/user APIs, cursor pagination and API documentation. Record MFA as a dedicated implementation item if not complete; never claim full Phase 1 security acceptance while required controls remain missing.
7. Run automated unit/API/PostgreSQL integration/migration tests and dependency checks; document failures and remediation. Update this roadmap and status before offering the running application link.

Phase 1 excludes market feeds, broker order submission, complete dashboards, backtests, Flutter binaries, billing and AWS deployment. Their phase gates above remain explicit.

## Cross-cutting acceptance

- No secrets in repository, responses, client bundles, exceptions or test artifacts.
- Cross-user access denied for reads, writes, joins, exports, background jobs and event subscriptions; verify at API and database layers.
- Financial values are decimal-safe and every simulation records versions, parameters, seed, execution assumptions and costs.
- Market replay and synthetic data always show mode and provenance. No fabricated live quotes.
- Reconnection resumes from durable sequence/checkpoint or explicitly requests resynchronization.
- Production latency/throughput targets and retention budgets must be agreed before load-test acceptance; never claim scalability from architecture alone.
- Track unresolved defects; do not mark a phase production-ready on an untested machine or unavailable service.

## Dependencies and sequencing

Foundation precedes broker/market data and strategy ownership. Research precedes backtesting; assignment and risk precede paper/live execution. Web work may start incrementally against completed authenticated APIs, but Phase 7 acceptance requires end-to-end workflows. Mobile follows stable API contracts. Live activation and paid infrastructure always have separate explicit authorization gates.
