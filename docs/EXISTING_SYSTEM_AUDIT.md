# Existing-system audit and gap analysis

Audit date: 15 December 2026. Scope: `D:\umex` and the supplied master development prompt.

## Observed evidence

- Directory enumeration, including hidden entries, returned no files or subdirectories before this package was created.
- No application code, dependency manifests, database migrations, configuration, credentials, tests, Git metadata, or Kite integration exists in the inspected workspace.
- No `AGENTS.md` was found in `D:\` or `D:\umex` before initialization.
- Python 3.14.3 and Node.js v24.19.0 are available. npm resolves on PATH.
- Git and Docker do not resolve on PATH in this shell. This does not establish that they are absent elsewhere on the machine.
- No database server, Redis service, Flutter installation, external repository, or existing deployment was inspected or connected.
- The user's stated existing system may be in another directory. Its architecture, data, secrets, and reusable modules remain unknown.

No existing file was overwritten or deleted. No credential discovery outside the project was attempted. This audit cannot claim backward compatibility with an unseen system.

## Gap matrix

| Area | Inspected state | Proposed delivery | Phase |
| --- | --- | --- | --- |
| Identity / RBAC / tenant isolation | Absent | Invitations, sessions, policy checks, PostgreSQL RLS | 1 |
| Database / migrations / containers | Absent | PostgreSQL, Alembic, Redis, local Compose | 1 |
| Kite / credentials / instrument master | Absent | Broker port, encrypted vault, official login, adapters | 2 |
| Historical / streaming / candles | Absent | Validated ingestion, licensed access, session-aware bars | 2 |
| Indicators / SDK / signals / versions | Absent | Registries, immutable versions, shared causal runtime | 3 |
| Research / reports | Absent | Experiments, scanners, forward-return studies | 3 |
| Backtests / replay / optimization | Absent | Event engine, conservative fills, isolated workers | 4 |
| Assignment / user risk | Absent | Version-pinned assignment and independent user state | 5 |
| Paper portfolio / execution | Absent | Dedicated simulator with no broker placement dependency | 6 |
| Admin / user web apps | Absent | Shared React components and separately authorized routes | 7 |
| Flutter Android / iOS | Absent | Authenticated API and event clients | 8 |
| Live execution / reconciliation | Absent | Durable intents, risk gates, uncertain-order reconciliation | 9 |
| Billing / commercial access | Absent | Subscription entitlements; paid billing disabled | 5 / later |
| AWS / monitoring / recovery | Absent | Separate staging and production; explicit deployment approval | 10 |

## Assessment

A modular monolith is appropriate for the initial system: a single domain model and database simplify transactional consistency, while separate market-data, research, and execution processes isolate workload failures. A service split is justified only by measured scaling or isolation needs.

The highest-risk gaps are cross-user access control, causal backtesting, order uncertainty after network failure, broker authorization, and data provenance. Implement their contracts and tests before enabling execution.

The initial local review uses only Python's standard library. It does not establish compatibility of the proposed quantitative stack with the installed Python version. Dependency compatibility and exact version locks are Phase 1 acceptance work.
