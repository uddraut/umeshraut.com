# Security architecture proposal

This document separates the current local implementation from the production security target below.

## Implemented local controls

- Loopback binding; one-time owner setup; no default account; scrypt salted passwords (N=32768, r=8, p=1).
- Hashed opaque 8-hour sessions; HttpOnly/SameSite=Lax cookies; Secure when the configured base URL uses HTTPS; logout and suspension revoke sessions.
- Custom request header plus Origin validation for mutations. Admin-created invitation tokens are hashed, expire in 24 hours and are consumed once. No email is sent automatically.
- Super Admin, research, trading and read-only permission checks. Private-resource queries filter tenant and owner. API tests verify cross-user reads, writes, runs and exports are denied.
- Broker credentials/access tokens encrypted with Fernet; the ignored `.local/credential.key` must be protected with OS file permissions and backed up with the database. It is not a cloud vault.
- Official Kite login with a one-time, session-bound nonce; no broker password/TOTP collection; secrets omitted from responses/audits/validation errors. Launcher disables access logs to avoid callback-token logging.
- No broker order adapter; live submission endpoint always rejects. No AWS deployment or public network listener.

## Unimplemented production controls

PostgreSQL RLS/composite constraints, privilege-separated admin support paths, MFA/recovery/reset, rotating mobile refresh tokens, Redis/distributed limits, deployment HTTPS, encrypted backups, independent immutable audit archive, secret key rotation/KMS and isolated custom-code workers remain pending. Use one local API worker only. The requirements below describe these future controls; they are not claimed as completed.

## Authentication and authorization

Registration is admin-controlled. Bootstrap the first Super Admin with a local one-time CLI flow; never ship default passwords. Invitations and password resets use cryptographically random, single-use, short-lived tokens, storing only hashes. Responses avoid account enumeration and all authentication endpoints are rate limited.

Use Argon2id password hashing with calibrated cost. Prefer revocable opaque sessions for the browser, stored in Secure/HttpOnly/SameSite cookies under production HTTPS. Apply CSRF tokens and Origin validation to cookie-authenticated mutations. Mobile uses short-lived bearer access tokens and rotating hashed refresh tokens stored in the OS secure store. Detect refresh reuse, revoke the session family, and invalidate sessions on suspension/password reset.

MFA enrollment/challenge is an explicit deliverable, starting with privileged accounts; distinguish a schema provision from completed MFA. Never collect a broker password or broker TOTP seed. UMEX account MFA secrets, if introduced, require their own encryption and recovery process.

| Role | Baseline permissions |
| --- | --- |
| Super Admin | Platform administration, role assignment, global entry block, audited scoped support access |
| Admin | User invitations/status and operational monitoring within granted scope; no Super Admin escalation |
| Research User | Own datasets/experiments/strategies as entitled; no live execution |
| Trading User | Own approved assignments, broker account, portfolio and consent controls |
| Read-Only User | Authorized read views only; no mutations or execution |

Every endpoint requires both operation permission and object ownership/scope. Frontend hiding is not authorization. Admin status never reveals plaintext broker credentials. Enforce equivalent checks in workers, WebSockets, report downloads and exports; unauthorized object IDs return non-revealing errors.

## Broker secrets

Only the backend completes official broker authentication. Verify a single-use OAuth/login state nonce bound to the user session and reject replayed callbacks. Encrypt API secrets/access tokens with authenticated encryption and key versions; keep encryption keys outside the database. Development keys are local ignored secrets; AWS uses Secrets Manager/KMS after approved provisioning. Redact tokens, callback request tokens, cookies, passwords and connection strings from logs.

Kite requires server-side handling of app secrets; the mobile/browser client must not contain the API secret. [Official Kite documentation](https://kite.trade/docs/connect/v3/).

## Trading safety boundaries

Live permission requires configured environment, approved immutable strategy, owner consent, valid broker session, applicable compliance evidence, data entitlement and freshness, market-session validity, and all platform/user/strategy/order risk checks. Configuration alone cannot bypass these gates.

Checks include daily/trade loss, capital/margin reservation, exposure, open positions, quantity/lot size, trade count, consecutive losses, stop loss, duplicate signal, price deviation, connectivity and stale data. Missing inputs fail closed. Risk-reducing exits use a separate validated route; an entry block must not silently disable authorized exits.

Paper and test adapters have no live order capability. Live acceptance tests use mock brokers and block order endpoints at the network boundary. Unknown submissions reconcile against broker records before any permitted retry.

## Operations

Validate schemas, cap uploads/query ranges, limit JSON rule depth, constrain CORS to configured origins, and use least-privilege service identities. Disable API debug tracebacks in production. Use TLS, private database/Redis networks, dependency scans, encrypted backups and restoration drills.

Audit security and execution mutations with actor, tenant, object, timestamp, reason and correlation ID. Restrict audit modification and export to an independently protected archive when deployed; a normal database table alone is not tamper-proof.

Threat tests must cover tenant ID spoofing, object ID enumeration, privilege escalation, CSRF, refresh replay, expired/suspended sessions, broker callback replay, secret leakage, worker scope confusion, queue duplication and uncertain order recovery.

Compliance control fields record verification evidence, verifier, approval scope, expiry, broker/venue rules and applicable rate limits. This proposal makes no legal determination. Commercial live trading remains disabled until independently verified requirements are satisfied.
