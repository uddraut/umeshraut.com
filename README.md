# UMEX Quant Platform

A working local NIFTY strategy research application: FastAPI, React/TypeScript, TradingView Lightweight Charts, SQLAlchemy and Alembic. This is the first research release, not the completed production platform.

## Open the application

**http://localhost:8000**

The dedicated private research installation is also available at **https://umeshraut.com**, behind a separate site password and app login. See [actual deployment verification and remaining limits](PROJECT_STATUS.md#dedicated-ec2-research-deployment---15-december-2026). Credentials are not included in this repository.

To restart, double-click `start-umex.cmd`, or run from the repository root:

```powershell
.\.venv\Scripts\python.exe scripts/run.py
```

The launcher applies migrations and binds only to 127.0.0.1. Stop it with Ctrl+C. HTTP access logs are disabled so broker callback tokens do not enter those logs. Windows execution policy is unchanged. The architecture viewer remains a separate tool at port 8765.

## First use

1. Create your owner account on the first screen. There is no default username/password.
2. Choose **Load sample dataset** to test the workflow immediately. It is clearly labeled synthetic, not market history.
3. Select EMA crossover or RSI recovery, configure parameters, then choose **Run analysis**.
4. Inspect the chart, point-based metrics, trade ledger, signal outcomes and assumptions. Export trades to CSV.
5. Save a named strategy; later saves create new versions. Experiment history stores original data/config hashes and results.
6. For real historical data, open **Broker & data**. Set the displayed callback URL in your Kite application, save your API key/secret in the form, then use **Continue to Kite login**. After official authentication, import a completed date range. Do not paste credentials into chat.

Kite callback: `http://localhost:8000/api/v1/brokers/kite/callback`. Use the same localhost origin when signing in and returning from Kite. Historical-data entitlement is required. The real broker flow has not been tested with your account.

## Implemented

- Owner bootstrap, password hashing, revocable sessions, admin invitations, activation, suspension and basic roles.
- Private per-user datasets, broker settings, strategies, runs, exports and audit history; API isolation tests.
- Encrypted Kite credentials, session-bound official login, callback replay rejection, expiry handling, read-only historical adapter and instrument lookup.
- Generated sample and validated timezone-aware CSV imports; content-hashed historical datasets.
- Causal EMA/RSI calculations, strategy registry, immutable versions and deterministic long/flat index studies.
- Next-open fills, configurable point costs/slippage, close-evaluated stops/targets, net points, drawdown, win rate, profit factor, forward outcomes and CSV exports.
- Responsive research terminal, strategy library, experiment comparison, broker/data management and owner controls.

## Scope and limitations

This release studies NIFTY **spot index points**. It does not simulate executable futures/options contracts, lots, margins, taxes or account P&L. Signal/chart timestamps identify candle openings; decisions use completed candles and simulated fills use the next eligible open. Forward outcomes are a separate post-analysis step. The final open position is closed at dataset end.

Live feeds, paper execution, live order placement, full no-code condition trees, Python uploads, optimization, replay, Flutter apps and production cloud architecture remain pending. Real orders cannot be enabled by a UI switch or environment setting.

SQLite, synchronous database sessions, bounded in-process research and local rate limits are development choices. PostgreSQL RLS, composite tenant constraints, durable workers, MFA/password recovery, production secrets and security/load acceptance remain required. Keep this build private and run one API worker. The requested [new-server setup](docs/AWS_SETUP.md) retains loopback binding behind a password-protected HTTPS proxy; it does not make this a production trading platform.

## Installation on another development machine

Use compatible Python and Node.js runtimes (tested here: Python 3.14.3, Node.js 24.19.0). Create a fresh environment, install dependencies and build:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Set-Location user_web_portal
npm.cmd ci
npm.cmd run build
Set-Location ..
.\.venv\Scripts\python.exe scripts/run.py
```

The initial local environment reused installed Python packages through `--system-site-packages`. Fresh isolated Windows Python 3.11.9 and EC2 Python 3.14.4 installations passed all 19 backend tests and `pip check`; the EC2 frontend build passed with Node.js 22.22.1. Recreate the environment when moving machines; an existing `.venv` may contain absolute paths to its original Python installation. Frontend dependencies are locked. Python direct requirements are pinned; a complete dependency lock/security audit remains pending.

For the dedicated `umeshraut.com` server, follow [the complete new EC2/Nginx/SSL commands](docs/AWS_SETUP.md). For a tunnel-only development checkout, use [the GitHub/AWS checkout instructions](DEPLOYMENT_GUIDE.md#github-and-an-existing-aws-server). The API remains bound to loopback in both cases.

## Verification

```powershell
.\.venv\Scripts\python.exe -m unittest backend.tests.test_core -v
Set-Location user_web_portal
npm.cmd run build
```

For browser tests, start `.\.venv\Scripts\python.exe scripts/run.py --qa` from the root in another terminal, then run `node tests/workflow.mjs` in `user_web_portal`. This uses installed Microsoft Edge headlessly and a separate QA database.

Local data, encryption key and QA artifacts stay in ignored `.local/`. Preserve the database **and** credential key together for local backups. No real credentials are committed.

Read [project status](PROJECT_STATUS.md), [roadmap](DEVELOPMENT_PLAN.md), [API](API_DOCUMENTATION.md), [security](SECURITY.md), [architecture](ARCHITECTURE.md), [database design](DATABASE_SCHEMA.md), [strategy development](STRATEGY_DEVELOPMENT_GUIDE.md), and [deployment](DEPLOYMENT_GUIDE.md).
