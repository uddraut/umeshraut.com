# Running local API

Base: `http://localhost:8000/api/v1`. OpenAPI UI: `http://localhost:8000/api/docs`.

Business routes require an opaque `umex_session` cookie. Mutations require `X-UMEX-Request: 1`; browser Origin must match the allowlist when present. React handles these headers. OpenAPI clients must add the header manually. Mobile bearer authentication is not implemented.

| Method/path | Behavior |
| --- | --- |
| GET /health | Database reachability, local mode, live disabled |
| GET /auth/setup-status | One-time owner setup availability |
| POST /auth/setup | Loopback-only owner; name/email/password |
| POST /auth/login, /auth/logout | Create/revoke session |
| GET /auth/me | Public profile, role, UMEX ID |
| POST /auth/accept-invitation | One-use token + password |
| GET /admin/users | Super Admin account list, max 200 |
| POST /admin/invitations | Name/email/role; returns activation URL once |
| POST /admin/users/{id}/toggle-active | Suspend/reactivate non-owner and revoke sessions |
| GET /brokers/kite | Status, never secrets |
| POST /brokers/kite/credentials | Encrypt API key/secret; replace local connection |
| POST /brokers/kite/login | Nonce-bound official login URL |
| GET /brokers/kite/callback | Consume nonce and exchange official request token |
| POST /brokers/kite/verify | Verify session using broker profile |
| DELETE /brokers/kite | Remove local credentials, not broker-side revocation |
| GET /datasets, /datasets/{id} | Private summaries, max 100, or candles |
| POST /datasets/sample | Create/reuse generated synthetic dataset |
| POST /datasets/import | JSON name/interval/csv; validate and store |
| POST /datasets/kite | start/end/interval; import historical NIFTY |
| GET /strategies | Private versions, max 200 |
| POST /strategies | name/config/optional parent_id; immutable new version |
| POST /research/runs | dataset_id/config/optional strategy_version_id |
| GET /research/runs, /research/runs/{id} | Private summaries, max 100, or full result |
| GET /research/runs/{id}/export | Trade CSV |
| GET /audit | Latest 100 own events |
| POST /execution/orders | Always 403; no real orders |

Read-only users cannot create data, strategies, runs, broker keys or invitations. Admin status does not grant access to other users' private research or broker values. Invisible object IDs return 404.

History ends before today in Asia/Kolkata. Intraday range <=31 days; daily <=2,000. Datasets need 80-10,000 ascending unique candles with valid OHLC bounds. CSV requires explicit timezone and sessions before today; calendar completeness remains unverified.

Point results are decimal strings; chart/indicator values are floats. Candle/signal `time` is candle-open UTC epoch seconds, displayed in IST. Closed-bar decisions fill at the next open. Result metadata includes timestamp basis, engine version, data/config hashes.

Errors use redacted `detail`; 401 authentication, 403 permission, 404 invisible object, 409 state/version conflict, 422 validation, 429 local rate/capacity, 502 broker failure. WebSockets, durable jobs, cursor pagination, mobile tokens and live order idempotency are future contracts.
