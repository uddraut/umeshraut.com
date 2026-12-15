import csv
import io
import secrets
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from threading import Lock, BoundedSemaphore
from urllib.parse import urlencode

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from . import config
from .broker import KiteDataAdapter, TokenException
from .database import Audit, BrokerAccount, Dataset, Invitation, LoginSession, ResearchRun, SessionLocal, StrategyVersion, Tenant, User, audit, engine, get_db, now, owned_query, uid
from .market_data import content_hash, parse_csv, sample_bars
from .research import run_study
from .schemas import AcceptInvite, BrokerKeys, Credentials, CSVImport, HistoryRequest, Invite, RunRequest, SaveStrategy, Setup
from .security import admin, current_user, decrypt, digest, encrypt, limiter, password_hash, password_valid, writer

identity_lock = Lock()
strategy_lock = Lock()
research_slots = BoundedSemaphore(2)


@asynccontextmanager
async def lifespan(app):
    # Startup checks schema; migrations are an explicit launcher step.
    with engine.connect() as connection:
        connection.execute(text("SELECT id FROM users LIMIT 1"))
    yield


app = FastAPI(title="UMEX Quant Research API", version="0.1.0", lifespan=lifespan, docs_url="/api/docs", redoc_url=None)


@app.middleware("http")
async def boundaries(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        if request.headers.get("x-umex-request") != "1" or (request.headers.get("origin") and request.headers["origin"] not in config.ALLOWED_ORIGINS):
            return JSONResponse({"detail": "Request origin or CSRF header is invalid."}, status_code=403)
        try:
            size = int(request.headers.get("content-length", "0"))
        except ValueError:
            return JSONResponse({"detail": "Invalid request size."}, status_code=400)
        if size > 4_000_000:
            return JSONResponse({"detail": "Request exceeds 4 MB."}, status_code=413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api/") else "no-cache"
    if not request.url.path.startswith(("/api/docs", "/openapi")):
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request, error):
    # Pydantic's default 'input' field could echo a submitted secret.
    return JSONResponse(status_code=422, content={"detail": "; ".join(f"{'.'.join(str(x) for x in item['loc'][1:])}: {item['msg']}" for item in error.errors())})


@app.exception_handler(Exception)
async def unexpected_error(request, error):
    return JSONResponse(status_code=500, content={"detail": "The operation could not be completed. Please retry or check the local service."})


def public_user(user):
    return {"id": user.id, "umex_id": f"UMEX-{user.serial:06}", "name": user.name, "email": user.email, "role": user.role, "active": user.active}


def sign_in(response, db, user):
    token = secrets.token_urlsafe(48)
    db.add(LoginSession(token_hash=digest(token), user_id=user.id, expires_at=time.time()+8*3600))
    db.execute(delete(LoginSession).where(LoginSession.expires_at < time.time()))
    audit(db, user, "auth.login")
    db.commit()
    response.set_cookie("umex_session", token, httponly=True, secure=config.COOKIE_SECURE, samesite="lax", max_age=8*3600, path="/")
    return public_user(user)


def new_user(db, name, email, password, role):
    tenant = Tenant(name=f"{name}'s workspace")
    db.add(tenant)
    db.flush()
    serial = (db.scalar(select(func.max(User.serial))) or 0)+1
    user = User(serial=serial, tenant_id=tenant.id, name=name, email=email, password_hash=password_hash(password), role=role)
    db.add(user)
    db.flush()
    return user


@app.get("/api/v1/health")
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "mode": "local_research", "live_trading": False, "version": "0.1.0"}


@app.get("/api/v1/auth/setup-status")
def setup_status(db: Session = Depends(get_db)):
    return {"setup_required": db.scalar(select(func.count(User.id))) == 0}


@app.post("/api/v1/auth/setup")
def setup(body: Setup, request: Request, response: Response, db: Session = Depends(get_db)):
    if request.client.host not in {"127.0.0.1", "::1", "testclient"}:
        raise HTTPException(403, "Initial setup is available only on the local computer.")
    limiter.check(("setup", request.client.host), limit=5)
    with identity_lock:
        if db.scalar(select(func.count(User.id))):
            raise HTTPException(409, "Owner is already configured. Please sign in.")
        user = new_user(db, body.name, body.email, body.password, "super_admin")
        audit(db, user, "auth.owner_created")
        return sign_in(response, db, user)


@app.post("/api/v1/auth/login")
def login(body: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
    limiter.check(("login", request.client.host))
    user = db.scalar(select(User).where(User.email == body.email))
    # Equal-cost hash when an email does not exist.
    valid = password_valid(body.password, user.password_hash) if user else bool(password_hash(body.password)) and False
    if not valid or not user.active:
        raise HTTPException(401, "Invalid email or password, or account unavailable.")
    return sign_in(response, db, user)


@app.get("/api/v1/auth/me")
def me(user=Depends(current_user)):
    return public_user(user)


@app.post("/api/v1/auth/logout")
def logout(request: Request, response: Response, user=Depends(current_user), db: Session = Depends(get_db)):
    db.execute(delete(LoginSession).where(LoginSession.token_hash == digest(request.cookies.get("umex_session", ""))))
    audit(db, user, "auth.logout")
    db.commit()
    response.delete_cookie("umex_session", path="/")
    return {"ok": True}


@app.get("/api/v1/admin/users")
def users(user=Depends(admin), db: Session = Depends(get_db)):
    return [public_user(item) for item in db.scalars(select(User).order_by(User.serial).limit(200))]


@app.post("/api/v1/admin/invitations")
def invite(body: Invite, user=Depends(admin), db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == body.email)):
        raise HTTPException(409, "An account with this email already exists.")
    token = secrets.token_urlsafe(40)
    db.add(Invitation(token_hash=digest(token), email=body.email, name=body.name, role=body.role, expires_at=time.time()+24*3600))
    audit(db, user, "auth.invitation_created")
    db.commit()
    return {"invite_url": f"{config.BASE_URL}/#invite={token}", "expires_in_hours": 24}


@app.post("/api/v1/auth/accept-invitation")
def accept_invitation(body: AcceptInvite, request: Request, response: Response, db: Session = Depends(get_db)):
    limiter.check(("invite", request.client.host))
    with identity_lock:
        invite = db.get(Invitation, digest(body.token))
        if not invite or invite.consumed or invite.expires_at < time.time():
            raise HTTPException(400, "Invitation is invalid or expired.")
        if db.scalar(select(User).where(User.email == invite.email)):
            raise HTTPException(409, "An account already exists. Please sign in.")
        user = new_user(db, invite.name, invite.email, body.password, invite.role)
        invite.consumed = True
        audit(db, user, "auth.invitation_accepted")
        return sign_in(response, db, user)


@app.post("/api/v1/admin/users/{user_id}/toggle-active")
def toggle_user(user_id: str, user=Depends(admin), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "User not found.")
    if target.id == user.id or target.role == "super_admin":
        raise HTTPException(403, "The owner account cannot be suspended here.")
    target.active = not target.active
    db.execute(delete(LoginSession).where(LoginSession.user_id == target.id))
    audit(db, user, "auth.user_status_changed", target.id)
    db.commit()
    return public_user(target)


def private_object(db, model, user, object_id):
    item = db.scalar(owned_query(model, user).where(model.id == object_id))
    if not item:
        raise HTTPException(404, "Item not found.")
    return item


def broker_account(db, user):
    return db.scalar(owned_query(BrokerAccount, user))


@app.get("/api/v1/brokers/kite")
def broker_status(user=Depends(current_user), db: Session = Depends(get_db)):
    account = broker_account(db, user)
    return {"configured": account is not None, "connected": bool(account and account.connected), "connected_at": account.connected_at if account else None, "broker_user_id": account.broker_user_id if account else None, "callback_url": f"{config.BASE_URL}/api/v1/brokers/kite/callback", "note": "Stored connection state; use Verify session to check broker availability."}


@app.post("/api/v1/brokers/kite/credentials")
def broker_credentials(body: BrokerKeys, user=Depends(writer), db: Session = Depends(get_db)):
    account = broker_account(db, user)
    if not account:
        account = BrokerAccount(tenant_id=user.tenant_id, owner_id=user.id)
        db.add(account)
    account.encrypted_credentials = encrypt(body.model_dump())
    account.connected = False
    account.broker_user_id = None
    account.connected_at = None
    account.state_hash = None
    account.login_session_hash = None
    audit(db, user, "broker.credentials_saved")
    db.commit()
    return {"ok": True}


@app.post("/api/v1/brokers/kite/login")
def broker_login(request: Request, user=Depends(writer), db: Session = Depends(get_db)):
    account = broker_account(db, user)
    if not account:
        raise HTTPException(400, "Save your Kite application credentials first.")
    state = secrets.token_urlsafe(40)
    account.state_hash = digest(state)
    account.state_expires = time.time()+600
    account.login_session_hash = digest(request.cookies.get("umex_session", ""))
    keys = decrypt(account.encrypted_credentials)
    db.commit()
    redirect_params = urlencode({"state": state})
    login_url = KiteDataAdapter(keys).client.login_url() + "&" + urlencode({"redirect_params": redirect_params})
    return {"login_url": login_url}


@app.get("/api/v1/brokers/kite/callback")
def broker_callback(request: Request, state: str = "", request_token: str = "", user=Depends(current_user), db: Session = Depends(get_db)):
    account = broker_account(db, user)
    if not account or not state or not request_token or len(request_token) > 500 or account.state_hash != digest(state) or account.state_expires < time.time() or account.login_session_hash != digest(request.cookies.get("umex_session", "")):
        raise HTTPException(400, "Broker login expired or could not be verified. Start again from Connections.")
    account.state_hash = None
    account.login_session_hash = None
    db.commit()  # Consume before network call, including failed exchanges.
    keys = decrypt(account.encrypted_credentials)
    try:
        session = KiteDataAdapter(keys).client.generate_session(request_token, api_secret=keys["api_secret"])
    except Exception:
        return RedirectResponse("/?broker=failed", status_code=303)
    keys["access_token"] = session["access_token"]
    account.encrypted_credentials = encrypt(keys)
    account.connected = True
    account.connected_at = now()
    account.broker_user_id = session.get("user_id")
    audit(db, user, "broker.connected")
    db.commit()
    return RedirectResponse("/?broker=connected", status_code=303)


def call_broker(db, user, operation):
    account = broker_account(db, user)
    if not account or not account.connected:
        raise HTTPException(409, "Connect and authenticate your Kite account first.")
    limiter.check(("kite", user.id), limit=6)
    try:
        return operation(KiteDataAdapter(decrypt(account.encrypted_credentials)))
    except TokenException:
        account.connected = False
        keys = decrypt(account.encrypted_credentials)
        keys.pop("access_token", None)
        account.encrypted_credentials = encrypt(keys)
        audit(db, user, "broker.session_expired")
        db.commit()
        raise HTTPException(409, "Kite session expired. Reconnect through the official login.") from None
    except Exception:
        raise HTTPException(502, "Kite request failed. Check your connection, API entitlement and selected date range; no automatic retry was made.") from None


@app.post("/api/v1/brokers/kite/verify")
def verify_broker(user=Depends(writer), db: Session = Depends(get_db)):
    call_broker(db, user, lambda adapter: adapter.profile())
    return {"ok": True}


@app.delete("/api/v1/brokers/kite")
def remove_broker(user=Depends(writer), db: Session = Depends(get_db)):
    account = broker_account(db, user)
    if account:
        db.delete(account)
        audit(db, user, "broker.local_credentials_removed")
        db.commit()
    return {"ok": True, "note": "Local credentials removed; broker-side sessions were not revoked."}


def dataset_summary(item):
    return {"id": item.id, "name": item.name, "source": item.source, "instrument": item.instrument, "interval": item.interval, "count": len(item.bars), "start": item.bars[0]["time"], "end": item.bars[-1]["time"], "content_hash": item.content_hash, "created_at": item.created_at}


def save_dataset(db, user, name, source, interval, bars):
    digest_value = content_hash(bars)
    existing = db.scalar(owned_query(Dataset, user).where(Dataset.content_hash == digest_value, Dataset.source == source, Dataset.interval == interval))
    if existing:
        return dataset_summary(existing)
    item = Dataset(tenant_id=user.tenant_id, owner_id=user.id, name=name, source=source, interval=interval, content_hash=digest_value, bars=bars)
    db.add(item)
    audit(db, user, "data.imported", source)
    db.commit()
    return dataset_summary(item)


@app.get("/api/v1/datasets")
def datasets(user=Depends(current_user), db: Session = Depends(get_db)):
    return [dataset_summary(item) for item in db.scalars(owned_query(Dataset, user).order_by(Dataset.created_at.desc()).limit(100))]


@app.get("/api/v1/datasets/{dataset_id}")
def dataset(dataset_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    item = private_object(db, Dataset, user, dataset_id)
    return {**dataset_summary(item), "bars": item.bars}


@app.post("/api/v1/datasets/sample")
def sample(user=Depends(writer), db: Session = Depends(get_db)):
    return save_dataset(db, user, "NIFTY-style synthetic sample", "synthetic", "5minute", sample_bars())


@app.post("/api/v1/datasets/import")
def import_csv(body: CSVImport, user=Depends(writer), db: Session = Depends(get_db)):
    try:
        bars = parse_csv(body.csv)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None
    return save_dataset(db, user, body.name, "csv_unverified", body.interval, bars)


@app.post("/api/v1/datasets/kite")
def import_kite(body: HistoryRequest, user=Depends(writer), db: Session = Depends(get_db)):
    bars = call_broker(db, user, lambda adapter: adapter.historical(body.start, body.end, body.interval))
    return save_dataset(db, user, f"NIFTY 50 · {body.start} — {body.end}", "kite_historical", body.interval, bars)


@app.get("/api/v1/strategies")
def strategies(user=Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": x.id, "name": x.name, "family_id": x.family_id, "version": x.version, "config": x.config, "config_hash": x.config_hash, "created_at": x.created_at} for x in db.scalars(owned_query(StrategyVersion, user).order_by(StrategyVersion.created_at.desc()).limit(200))]


@app.post("/api/v1/strategies")
def save_strategy(body: SaveStrategy, user=Depends(writer), db: Session = Depends(get_db)):
    with strategy_lock:
        parent = private_object(db, StrategyVersion, user, body.parent_id) if body.parent_id else None
        family = parent.family_id if parent else uid()
        version = (db.scalar(select(func.max(StrategyVersion.version)).where(StrategyVersion.family_id == family)) or 0)+1
        strategy = StrategyVersion(tenant_id=user.tenant_id, owner_id=user.id, name=body.name, family_id=family, version=version, config=body.config.model_dump(), config_hash=content_hash(body.config.model_dump()))
        db.add(strategy)
        audit(db, user, "strategy.version_created", family)
        db.commit()
    return {"id": strategy.id, "version": strategy.version}


@app.post("/api/v1/research/runs")
def run(body: RunRequest, user=Depends(writer), db: Session = Depends(get_db)):
    dataset = private_object(db, Dataset, user, body.dataset_id)
    settings = body.config.model_dump()
    name = "EMA crossover" if settings["kind"] == "ema_cross" else "RSI recovery"
    if body.strategy_version_id:
        strategy = private_object(db, StrategyVersion, user, body.strategy_version_id)
        if strategy.config != settings:
            raise HTTPException(409, "Settings differ from this saved strategy. Save a new version or run as an unsaved experiment.")
        name = f"{strategy.name} · v{strategy.version}"
    if not research_slots.acquire(blocking=False):
        raise HTTPException(429, "Both local research slots are busy. Try again shortly.")
    try:
        result = run_study(dataset.bars, settings)
    finally:
        research_slots.release()
    result["source"] = dataset.source
    result["dataset_name"] = dataset.name
    item = ResearchRun(tenant_id=user.tenant_id, owner_id=user.id, dataset_id=dataset.id, strategy_version_id=body.strategy_version_id, name=name, config=settings, result=result)
    db.add(item)
    audit(db, user, "research.completed", dataset.id)
    db.commit()
    return {"id": item.id, "name": item.name, "dataset_id": item.dataset_id, "config": item.config, "result": result, "created_at": item.created_at}


@app.get("/api/v1/research/runs")
def runs(user=Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": x.id, "name": x.name, "dataset_id": x.dataset_id, "config": x.config, "created_at": x.created_at, "metrics": x.result["metrics"], "source": x.result["source"]} for x in db.scalars(owned_query(ResearchRun, user).order_by(ResearchRun.created_at.desc()).limit(100))]


@app.get("/api/v1/research/runs/{run_id}")
def get_run(run_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    item = private_object(db, ResearchRun, user, run_id)
    return {"id": item.id, "name": item.name, "dataset_id": item.dataset_id, "config": item.config, "result": item.result, "created_at": item.created_at}


@app.get("/api/v1/research/runs/{run_id}/export")
def export_run(run_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    item = private_object(db, ResearchRun, user, run_id)
    output = io.StringIO(newline="")
    fields = ["entry_time", "exit_time", "entry_price", "exit_price", "gross_points", "net_points", "cost_points", "bars_held", "reason", "mfe_points", "mae_points"]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for trade in item.result["trades"]:
        row = dict(trade)
        for key in ("entry_time", "exit_time"):
            row[key] = datetime.fromtimestamp(row[key], timezone.utc).isoformat()
        writer.writerow(row)
    return Response(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="umex-{item.id}.csv"'})


@app.get("/api/v1/audit")
def audit_history(user=Depends(current_user), db: Session = Depends(get_db)):
    return [{"action": x.action, "detail": x.detail, "created_at": x.created_at} for x in db.scalars(owned_query(Audit, user).order_by(Audit.created_at.desc()).limit(100))]


@app.post("/api/v1/execution/orders")
def live_disabled(user=Depends(current_user)):
    raise HTTPException(403, "Live execution is not implemented and cannot be enabled in this research build.")


if (config.WEB_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=config.WEB_DIST / "assets"), name="assets")


@app.get("/")
def index():
    if not (config.WEB_DIST / "index.html").exists():
        return JSONResponse({"detail": "Build the React frontend with npm run build in user_web_portal."}, status_code=503)
    return FileResponse(config.WEB_DIST / "index.html")
