# Missing information and review decisions

Update, 15 December 2026: the user confirmed there is no existing system to reuse and instructed a new build. Architecture-review blocking and old-system-path questions are resolved for the local analysis-first release. A working implementation now exists; see PROJECT_STATUS.md. The questions below are retained as future milestone inputs, not a request to resend credentials or approve already-authorized local work.

No credentials are needed for Phase 0. Do not paste secrets into chat or commit them to files tracked by Git.

## Reviewable defaults

1. Repository root: `D:\umex`; modular monolith and isolated workers.
2. Personal tenant per user, with owner checks even if organizational memberships are introduced.
3. PostgreSQL identity/operational storage; Redis ephemeral coordination; Timescale evaluation during Phase 2.
4. Revocable browser sessions, scoped mobile tokens, admin-controlled invitations and no public registration.
5. Local-only development with mock data and disabled live trading/billing.
6. Phase 1 delivers foundation APIs and secure identity, with web/mobile and trading features following their listed phases.

## Information needed by phase

| Input | Needed when | Safe handling / effect if absent |
| --- | --- | --- |
| Path or repository of the stated existing system | Before Phase 1 if it should be reused | Provide location only; audit it before changing this design |
| Architecture review and any changed defaults | Before Phase 1 | Required sequence in the supplied master prompt |
| Git/Docker availability or approved local alternatives | Phase 1 setup | Current PATH cannot resolve them; don't claim container validation until available |
| Initial admin identity and email delivery approach | Phase 1 | Password entered locally via bootstrap; local mail sink initially |
| Whether users ever share an organization | Phase 1 model confirmation | Default is private personal tenancy; shared access needs explicit policy |
| MFA policy and account recovery process | Phase 1 security | Privileged accounts first; recovery must be audited |
| Kite application entitlement and configured redirect URL | Phase 2 | API key/secret entered in protected local settings, never returned to clients |
| Market data usage rights and provider coverage | Phase 2 | No redistribution or expired-options availability assumed |
| Instrument universe/history coverage and data vendor | Phase 2 | Begin with NIFTY-focused instruments as specified; show gaps |
| Cost, slippage, lot/expiry and margin model sources | Phase 4 | Version configurable assumptions; do not label approximate costs as verified |
| Research reference strategies and validation fixtures | Phase 3–4 | Synthetic fixtures until provided; no performance promises |
| User capital/risk limits and emergency exit policy | Phase 5–9 | No live entry without configured limits and consent |
| Broker/compliance approvals and data-license evidence | Before live/commercial use | Store evidence references; independently verify applicability |
| Expected users, symbols, tick rates, storage and SLOs | Before load-test/deployment acceptance | Measure first; avoid unsupported capacity claims |
| AWS account, budget, domain, recovery targets | Phase 10 | Mumbai region; no provisioning or charges without explicit approval |
| Mobile signing and push-provider setup | Phase 8 | Store secrets in secure tooling, not source control |

The only immediate review decision is whether to proceed with the proposed Phase 1 foundation, and whether an existing system at another path must be audited first. Broker and AWS secrets are not an immediate prerequisite.
