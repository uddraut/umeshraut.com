# UMEX working rules

Read PROJECT_STATUS.md, ARCHITECTURE.md and DEVELOPMENT_PLAN.md before implementation. The architecture review was delivered and the user subsequently instructed a new build. The local analysis-first release is authorized; do not repeat the architecture approval or existing-system-path question. Preserve explicit user authorizations.

Current release uses SQLite and a single local API worker as a documented development deviation. Do not imply that PostgreSQL RLS, production readiness, native mobile, live orders or AWS deployment are complete. Do not seed test accounts into the normal application database; use temporary tests or the separate QA launcher.

Preserve existing working behavior and secrets. Never print credentials or overwrite local configuration. Do not implement all phases in one unverified pass. Create modules only when they have a concrete responsibility and tests.

Enforce tenant and object ownership at API, database and worker boundaries. Use decimal-safe financial values and versioned, causal data. Share strategy logic through ports; never hardcode strategies into execution. Never use unrestricted eval or execute arbitrary Python in the trading process.

Keep live trading and billing disabled by default. Paper/test adapters cannot place broker orders. Unknown submissions require reconciliation, not blind retries. Separate entry blocking, signal stopping, canceling and closing positions.

Use synthetic data and mock brokers in tests. Never display synthetic data as live. Obtain explicit approval before destructive changes, paid deployments or live activation.

For each phase, update status, roadmap, architectural decisions, schema and change log; run relevant tests and record actual results and unresolved failures. Do not label incomplete or untested work production-ready.
