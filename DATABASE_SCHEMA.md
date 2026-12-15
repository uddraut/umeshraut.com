# Database architecture proposal

The entity catalog below is the target logical design. The implemented local subset is recorded here; it must not be confused with complete production isolation.

## Implemented local schema

Source transfer update (15 December 2026): no schema changes or new migrations. Database files, SQLite sidecars and credential keys are excluded from Git. Existing-server updates must preserve the configured state location and back up the database and key together before migrations. The dedicated EC2 SQLite database was initialized at existing Alembic head `3a24bc5bafae`.

The dedicated EC2 installation places SQLite state in `/var/lib/umeshraut` outside `/home/ubuntu/umeshraut`; it did not transfer or modify the existing UMEX server's database. The initial migration remains unchanged. The real owner was created through the loopback setup API, with no test accounts or synthetic datasets added to this database. Backend verification used temporary databases.

Alembic revision `3a24bc5bafae` creates tenants, users, user_sessions, invitations, broker_accounts, datasets, strategy_versions, research_runs and audit_logs in SQLite. UUID IDs are internal; users also have a unique integer serial rendered as UMEX-000001. Tenant/owner indexes and ordinary foreign keys are present. Each account owns a separate tenant.

Credential ciphertext is stored in broker_accounts. Dataset bars, strategy parameters and reports are JSON; report point totals are decimal strings while chart/indicator values are floating point. Dataset/config hashes preserve experiment provenance. Timestamps are UTC ISO strings or epoch-second candle-open times in this development schema.

Composite ownership foreign keys, PostgreSQL RLS, time-series partitions, normalized candle storage, SQL NUMERIC ledgers, database sequences for concurrent user allocation, retention and production backups are not implemented. API object/tenant checks are tested. Schema evolution must preserve existing user data through new revisions; do not rewrite the initial revision after use.

## Conventions and isolation

Use UUID primary keys and separate sequence-backed public IDs such as UMEX-000001; sequence gaps are valid and IDs are never reused. Store money and price in fixed-precision NUMERIC, quantity in instrument-appropriate integer/decimal fields, and UTC timestamps in timestamptz. Serialize decimal values as strings at the API boundary.

Tenant-owned rows contain `tenant_id NOT NULL`; private rows also contain `owner_user_id`. Use `(tenant_id, id)` unique constraints and matching composite foreign keys so a child cannot reference a parent from another tenant. Membership grants platform access, not blanket access to private portfolios.

The application uses a non-owner, non-superuser database role without BYPASSRLS. Enable and force RLS on private tables, with USING and WITH CHECK policies. Set authenticated tenant/user context transaction-locally; never take it from request JSON. Missing context denies access. Separate audited admin workflows use narrowly scoped functions/roles rather than a universal bypass.

Test connection-pool reuse, background workers, exports, joins, bulk inserts, and administrative paths. PostgreSQL table owners and privileged roles can bypass ordinary RLS, so role selection is part of acceptance, not just adding a tenant column. [PostgreSQL RLS documentation](https://www.postgresql.org/docs/current/ddl-rowsecurity.html).

## Entities and relationships

| Domain | Entities | Key relationships / constraints |
| --- | --- | --- |
| Identity | tenants, tenant_memberships, users, roles, permissions, user_roles, role_permissions | Unique normalized email and UMEX ID; membership unique tenant/user; scoped role assignment |
| Sessions | user_sessions, invitations, password_reset_tokens, mfa_factors | Token hashes only, expiry, consumed/revoked timestamps; MFA encrypted, never broker TOTP |
| Broker | broker_accounts, broker_credentials, broker_sessions | Owner and tenant FKs; encrypted payload, key version, expiry and connection state |
| Instruments | instruments, instrument_versions, exchange_sessions, index_memberships, corporate_actions | Stable internal IDs separate broker tokens; effective-from/to ranges |
| Market data | market_ticks, market_candles, option_chain_snapshots, data_versions, data_entitlements | Provenance, license scope, quality flags, immutable version references |
| Indicators | indicators | Registry key, implementation version, parameter schema |
| Strategy | strategies, strategy_versions, strategy_parameters | Unique strategy/version; source and config hashes; lifecycle and approval history |
| Deployment | user_strategies, strategy_deployments, strategy_runtime_state | Version pinned; per-user params, execution mode and state; optimistic revision |
| Signals | signals | Unique runtime/version/instrument/event/decision; indicator snapshot and causal reason |
| Research | research_experiments, research_signal_outcomes, research_jobs | Dataset hash, code ref, seed, job lease; MFE/MAE and forward windows separate from signals |
| Backtesting | backtest_runs, backtest_trades, backtest_metrics | Run owns trades and metrics; dataset/cost/calendar/runtime versions immutable |
| Optimization | optimization_runs, optimization_trials | Trial parameters, parent study, train/test windows, score and reproducibility metadata |
| Paper | paper_orders, paper_trades, paper_positions, paper_portfolios | Explicit simulation-only ledgers; no broker order FK or routing |
| Execution | order_intents, orders, order_events, trades, positions, portfolios | Unique tenant/account/idempotency key; broker order identity unique per account |
| Risk | risk_limits, risk_events, risk_reservations, user_consents | Level/scope, effective dates, policy version; expiring atomic capital reservations |
| Commercial | subscriptions, subscription_plans, payments | Entitlements, expiry; unique external payment event ID; disabled until configured |
| Operations | notifications, audit_logs, system_events, outbox_events, consumer_receipts | Actor, correlation, event sequence; outbox claim/lease and unique dedupe keys |

Global instrument metadata and published strategy catalogs are distinct from private rows. Shared data access still requires explicit entitlement; licensing may require broker-account-scoped copies.

## Market storage

Candles use `(instrument_id, source_id, interval, open_time, data_version_id)` uniqueness. Validate high >= low and OHLC bounds, nonnegative available volume/OI, and session alignment. Avoid rewriting a dataset already referenced by a backtest.

Partition high-volume ticks and snapshots by event time; decide chunk size after measuring ingest and retention. Timescale hypertable unique keys must be compatible with partition keys. Keep operational entities as ordinary relational tables. Parquet manifests include schema, content hashes, coverage, adjustments, provider, and licensing scope.

Indexes start with `(tenant_id, owner_user_id, created_at DESC, id)` on user history, `(account_id, status, updated_at)` on reconciliation work, `(state, available_at)` on jobs/outbox, and `(instrument_id, interval, open_time)` on candles. Review query plans before adding broad indexes.

## Migration and retention plan

Phase 1: tenants/memberships, users/RBAC, invitations, sessions, resets, audit and operational tables. Phase 2: encrypted broker store, instruments and data provenance. Phase 3: strategies/signals/research. Later phases add their owned tables through reviewed Alembic migrations.

Use expand/migrate/contract for destructive schema evolution, with explicit approval and backups before any data loss. Migration tests cover a fresh database and upgrade from the previous release using the actual application role.

Proposed local development retention: 7 days for synthetic raw ticks, 30 days for transient diagnostics. Production retention for market data, audit, financial records, and backups remains an approval item based on licensing and obligations. No automatic deletion of financial/audit data until that policy is approved. Verify backup restoration before claiming recoverability.
