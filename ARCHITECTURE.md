# Target architecture and local implementation

The user authorized a new build. Release 0.1 implements a bounded local research workflow; the architecture below remains the production target, not a list of completed capabilities. See PROJECT_STATUS.md for actual coverage.

## Local implementation decisions — 15 December 2026

- FastAPI serves the built React portal and `/api/v1` on one loopback origin. The dedicated EC2 deployment adds a password-protected Nginx HTTPS proxy; it is not a hosted Sites application.
- SQLAlchemy synchronous request-scoped sessions and SQLite support immediate local use while Docker/PostgreSQL are unavailable. This is a documented deviation from the async/PostgreSQL production target; RLS is not claimed.
- Alembic owns schema creation. Runtime state is under ignored `.local/` and API queries enforce tenant plus owner filters. Each invited user receives a separate tenant.
- Research runs execute in bounded request threads (two slots, at most 10,000 bars). Dedicated durable workers remain a future migration; incomplete in-flight runs are not recovered after process failure.
- Read-only Kite data adapter has no order methods. Sample/CSV/Kite historical data paths all feed the same strategy registry and index-study engine.
- Scrypt is the implemented password KDF. Browser sessions are opaque and revocable. Fernet protects stored broker credentials using a local key file; cloud key management remains future work.
- Initial web work was brought forward to make the research workflow reviewable end to end. This does not complete every acceptance criterion of Phases 1–7.

## Decisions

- Domain access follow-up: the certificate covers both `umeshraut.com` and `www.umeshraut.com`; Nginx redirects www HTTPS and both HTTP hostnames to the canonical apex. Authentication cookies and broker callback origin stay on the apex. DNS-cache workarounds are confined to a separate local browser profile and do not disable certificate validation.

- Source transfer (15 December 2026): publish the local research source to `uddraut/umeshraut.com` on `main`. Existing-server checkout instructions retain SQLite, one loopback API worker and SSH-tunnel access. Git does not transport user state or credential keys. This introduces no production deployment or runtime architecture change.
- Dedicated EC2 deployment (15 December 2026): a separate `umeshraut.service` uses `/var/lib/umeshraut` for persistent state and `/home/ubuntu/umeshraut` for code. Nginx terminates HTTPS, gates the research site with Basic Auth, overwrites forwarded client headers, and blocks public owner bootstrap. Owner setup ran through the loopback API inside SSH. Ubuntu-packaged Certbot uses webroot renewal with a tested Nginx reload hook. Installation, API access and renewal dry run passed; this retains SQLite and one worker and does not satisfy production isolation or recovery gates. The existing UMEX server was excluded.

- One FastAPI modular monolith with independently deployed ingestion, research, and execution workers. Domain packages own their tables and expose explicit services; adapters must not embed strategy rules.
- PostgreSQL is the source of truth. Evaluate and pin a compatible TimescaleDB extension during the data phase. Redis carries ephemeral cache, rate counters, and worker notifications, never the only durable order record.
- Start with one personal tenant per user; support future organizations through memberships. Tenant-scoped resources also carry an owner user where private. Membership alone never grants access to another member's private resources.
- React/TypeScript admin and user applications share UI and API packages. Flutter is a separate server-backed client. A browser/mobile device never owns an execution loop.
- Live execution and commercial billing are disabled by default and fail closed. Phase 1 exposes neither broker order submission nor a switch that can enable it.
- Use one SQLAlchemy asynchronous session per request or concurrent worker task, with explicit transaction boundaries. See [SQLAlchemy async concurrency guidance](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html).
- CPU-intensive research runs in separate processes. Network callbacks enqueue normalized events and do not run a backtest inline.
- Runtime/dependency versions are selected and locked after installation and integration checks; no compatibility claim is made from installed Python alone.

## Proposed structure

Use `D:\umex` as the repository root, without a redundant nested project folder. Create packages when their phase starts; the following is a proposal, not a directory inventory.

```text
umex/
  backend/
    app/
      core/ config/ api/ database/ utils/
      authentication/ authorization/ user_management/ tenant_management/
      broker_accounts/ broker_adapters/ session_management/
      instruments/ market_data/ candle_engine/
      indicators/ market_structure/ options_analytics/
      strategy_engine/ strategy_builder/ strategy_registry/
      strategy_versioning/ strategy_assignment/ signal_engine/
      research/ backtesting/ market_replay/ optimization/
      paper_trading/ execution_engine/ order_management/
      risk_management/ portfolio/ analytics/
      subscriptions/ billing/ notifications/ audit_logs/ monitoring/
      workers/ main.py
    migrations/ tests/ requirements.txt Dockerfile
  admin_panel/
  user_web_portal/
  packages/ui/ packages/api-client/
  mobile_app/
  research_lab/notebooks/ experiments/ custom_strategies/ reports/
  data/historical/ instruments/ exports/
  infrastructure/docker/ nginx/ aws/ monitoring/ deployment/
  scripts/ tests/ docs/
  docker-compose.yml .env.example .gitignore
  README.md AGENTS.md ARCHITECTURE.md DEVELOPMENT_PLAN.md
  PROJECT_STATUS.md API_DOCUMENTATION.md DATABASE_SCHEMA.md
  STRATEGY_DEVELOPMENT_GUIDE.md DEPLOYMENT_GUIDE.md SECURITY.md CHANGELOG.md
```

## Module dependency diagram

Arrows indicate calls or delivery of events. The Strategy SDK depends on ports, not the concrete broker implementation.

```mermaid
flowchart TD
    Web[React admin and user clients] --> API[FastAPI /api/v1]
    Mobile[Flutter client] --> API
    API --> Access[Authentication, RBAC, tenant and owner checks]
    Access --> Registry[Versioned strategies and assignments]
    Access --> Jobs[Research job service]
    Access --> Portfolio[Orders and portfolio queries]
    Broker[Kite / external data adapters] --> Data[Instrument catalog and validated data]
    Data --> Bus[Normalized closed-bar / tick events]
    Bus --> Strategy[Strategy SDK and safe rule interpreter]
    Registry --> Strategy
    Strategy --> Signals[Versioned signals]
    Jobs --> Research[Isolated research workers]
    Research --> Strategy
    Signals --> Risk[Per-user assignment, consent and risk gates]
    Risk --> Paper[Paper execution adapter]
    Risk --> Intent[Durable live intent and transactional outbox]
    Intent --> Queue[Per-account serialized execution worker]
    Queue --> Live[Broker execution adapter]
    Live --> Reconcile[Order and position reconciliation]
    Reconcile --> Portfolio
    Paper --> Portfolio
    Access --> DB[(PostgreSQL and tenant RLS)]
    Data --> DB
    Intent --> DB
    Portfolio --> DB
    Research --> Archive[(Versioned Parquet archive / future S3)]
```

## Data and job contracts

Events carry event UUID, schema version, tenant/owner where private, correlation ID, source timestamp, ingestion timestamp, source identifier, and quality flags. Shared market events require a data-entitlement check on subscription and export.

The API transaction stores a job or order intent and an outbox record together. Workers claim durable work with leases; acknowledgements and checkpoints are stored transactionally. Delivery is at least once, with deduplication by database uniqueness and consumer idempotency. Redis notification loss must not lose work.

Execution workers serialize by broker account; risk reservations and submission decisions occur under transactional locking. Separate queue budgets and connection pools prevent research from starving order reconciliation. Expired leases on uncertain submissions lead to reconciliation, never automatic resubmission.

Order states: created -> risk_checked -> queued -> submitting -> acknowledged -> partially_filled -> filled; rejected and canceled are terminal alternatives. A submitting request whose result is unknown enters reconciliation_required. Store every transition with a monotonic sequence and broker event identity; deduplicate postbacks. Out-of-order events cannot regress terminal state.

## Market data correctness

Store UTC-aware timestamps and preserve source time. Build bars against versioned Asia/Kolkata exchange sessions and holidays. Finalized bars become visible to strategies only after their close; late corrections create a new data version. Track gaps, duplicates, stale feeds and unavailable fields explicitly.

Persist instrument and lot-size effective dates, corporate actions, expiry metadata, and point-in-time index membership. Weekly/monthly/custom bars are derived from eligible sessions. Never substitute zero for unavailable volume or use NIFTY spot as a traded-volume source.

Kite's documented historical endpoints and continuous-contract facility do not establish access to a complete expired-options archive. Model unavailable history explicitly and require an entitled external provider when needed. See [Kite historical data documentation](https://kite.trade/docs/connect/v3/historical/).

## Strategy and execution boundaries

All modes share the same closed-event strategy runtime. Inject data provider, clock, portfolio, and execution ports. Backtests use only knowledge available at each event; research forward returns are computed in a separate post-signal analysis pass.

Strategies are immutable once versioned. Assignments pin a version hash, parameters, and risk configuration. Editing a draft creates a new version; deployment and rollback are explicit audited operations.

Custom Python code runs only in developer-authorized isolated workers, with resource limits, restricted network and no broker secrets. No-code JSON uses a typed AST with bounded depth and a whitelist of operators; no eval, dynamic imports, or arbitrary execution.

Kill controls are separate commands for signals, entries, cancel-pending, and exit-positions. A global entry block never pretends to have canceled or flattened positions. Broker-authorized exits require a separate configured procedure.
