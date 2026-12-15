# Local startup and future deployment

For the user's dedicated `ubuntu@13.232.164.76` instance, `/home/ubuntu/umeshraut` checkout and `umeshraut.com` domain, use [the EC2/Nginx/SSL guide](docs/AWS_SETUP.md). This private research installation is running and verified as recorded in PROJECT_STATUS.md. Use the update section for future pulls; do not rerun fresh setup. The existing UMEX server is outside this scope.

Run `start-umex.cmd` from the repository root, or:

```powershell
.\.venv\Scripts\python.exe scripts/run.py
```

Open http://localhost:8000. The launcher applies Alembic then starts one Uvicorn worker on 127.0.0.1. It requires the built `user_web_portal/dist`. Ctrl+C stops it. Real orders are unavailable.

PowerShell scripts are disabled on this machine. Use the Python launcher or `.cmd` file; no execution-policy change is needed. The `.ps1` alternatives are for environments that already permit scripts.

## Configuration and state

Process environment: `UMEX_STATE_DIR` (default `.local`), `UMEX_DATABASE_URL` (default SQLite), `UMEX_BASE_URL` (default `http://localhost:8000`). `.env.example` is documentation; `.env` is not automatically loaded.

Database, key and QA artifacts are ignored by Git. Back up database and credential key together. Use the authenticated UI to enter broker secrets. Access logs are disabled because the broker callback carries a short-lived request token.

A PostgreSQL URL alone does not make this production-ready: driver, migrations, roles, RLS and integration tests remain future work. Single worker only: research slots, identity locks and rate limits are process-local.

## Test environment

`scripts/run.py --qa` uses port 8001 and `.local/browser-qa`, separate from user data. The browser test uses installed Edge headlessly. Stop the QA server when testing finishes.

The architecture viewer remains independently available through `python scripts/serve_review.py --port 8765`; it is not the research application.

## GitHub and an existing AWS server

Source repository: https://github.com/uddraut/umeshraut.com, branch `main`.
Runtime databases, credential keys, `.env` files, local tools and build outputs are excluded from Git. A clone contains source only: install dependencies and build the portal on the destination. Keep the database and its encryption key together when transferring existing state; never commit either.

These commands are for a separate tunnel-only development checkout on an **existing** Linux server with Git, Python 3.11 (including venv support), and a compatible Node.js/npm installation. They are not the update procedure for the dedicated HTTPS deployment above. No AWS resources, public web service, DNS, TLS or security-group rules are created by this procedure.

### First checkout

Connect using the server's existing SSH access, then choose a new directory:

```bash
git clone --branch main https://github.com/uddraut/umeshraut.com.git "$HOME/umex"
cd "$HOME/umex"
git log -1 --oneline
python3.11 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python -m pip check
cd user_web_portal
npm ci
npm run build
cd ..
.venv/bin/python -m unittest backend.tests.test_core -v
```

Run each step only after the preceding step succeeds. If `$HOME/umex` already exists, inspect it and use the update procedure below; do not delete it or clone over it. Tests use a temporary database and mock broker, and do not seed the normal database.

For a new development installation, start `.venv/bin/python scripts/run.py` in the foreground. The launcher applies migrations and binds to `127.0.0.1:8000` with one worker. Open another terminal on your own computer and forward the port using your actual SSH username and host:

```bash
ssh -N -L 8000:127.0.0.1:8000 SSH_USER@AWS_HOST
```

Then open http://localhost:8000 on your computer. Local port 8000 must be free. Create your owner account through this tunnel. Keep `UMEX_BASE_URL=http://localhost:8000` for this workflow. No inbound public port 8000 is needed. Stop the foreground application with Ctrl+C.

### Update an existing checkout

From the existing project directory, inspect the repository first:

```bash
git remote get-url origin
git branch --show-current
git status --short
git log -1 --oneline
```

Confirm that `origin` is this repository, the branch is `main`, and status is clean. Stop if there are local changes, a different project or unrelated history; do not reset or force-pull. Record the current commit for rollback. If the application is running, stop it using its existing process/service procedure and back up the SQLite database **and** credential key together outside the checkout before updating. Preserve all existing `UMEX_*` environment settings and state paths; `.env` is not automatically loaded.

```bash
git pull --ff-only origin main
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python -m pip check
cd user_web_portal
npm ci
npm run build
cd ..
.venv/bin/python -m unittest backend.tests.test_core -v
git log -1 --oneline
```

Proceed only when every step succeeds. Compare the displayed commit with GitHub. Restart using the previously configured environment and single-worker launcher, then check `http://127.0.0.1:8000/api/v1/health` on the server. Expect `status=ok`, `mode=local_research`, and `live_trading=false`. A successful pull alone does not install dependencies, build assets, apply migrations or restart a running process. This release has no tested automated cloud rollback or restore procedure.

## Future AWS Mumbai production deployment

Separate staging/production and research/execution workers; private PostgreSQL/Redis; HTTPS; approved static egress where applicable; Secrets Manager/KMS; protected S3 archives; CloudWatch; least-privilege IAM; backups/restore drills.

Before production provisioning, complete isolation/identity, dependency checks, durable queues, capacity/recovery targets and deployment artifacts. Explicit approval is required for paid provisioning. Staging uses synthetic data/mock brokers; production/live activation needs its separate approvals and owner consent. The current dedicated EC2 is a private research installation, not this production architecture.
