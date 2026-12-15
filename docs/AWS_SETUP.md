# New EC2 setup for umeshraut.com

Installed and verified 15 December 2026 on **only** `ubuntu@13.232.164.76` (`ec2-13-232-164-76.ap-south-1.compute.amazonaws.com`), project `/home/ubuntu/umeshraut`, region `ap-south-1`. Observed Ubuntu 26.04.1 LTS and t3.small (initially described as t3.micro). DNS, build/19 tests, HTTPS/owner login and Certbot renewal dry run passed; see PROJECT_STATUS.md. This server is already configured: use section 6 for updates, not fresh-install sections. Do not run these commands on the existing UMEX server.

This deploys the current research application behind HTTPS and an additional site password. SQLite and one API worker remain development constraints; production isolation, recovery/load testing and live trading are not provided. Use this as a private research deployment. Stop on any failed command; do not continue to publication after failed tests.

## 1. DNS, security group and SSH

Set the **A record for `umeshraut.com` to `13.232.164.76`** and **CNAME `www` to `umeshraut.com`** in its existing DNS provider. Any AAAA record must also reach this instance; remove a stale AAAA record. Both hostnames are covered by TLS; `www` redirects to the apex. Avoid changing records for the existing UMEX service.

In this instance's security group allow TCP **22 from your own public IP**, and **80/443 from the internet**. Keep port 8000 closed. These are the [AWS web-server/SSH rule recommendations](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/security-group-rules-reference.html). A stop/start can change an automatically assigned EC2 public address; recheck DNS after such a change. No new paid resources are provisioned here.

On your computer, replace only the local key-file path:

```powershell
ssh -i "C:\path\to\your-ec2-key.pem" ubuntu@13.232.164.76
```

Use EC2 Instance Connect instead if that is your established access method. Keep the key on your computer.

Run the remaining Bash commands **inside this new server's SSH session**, as `ubuntu`. Verify the instance before making changes. The metadata token is not printed:

```bash
set -euo pipefail
test "$(id -un)" = ubuntu
UMESHRAUT_IMDS_TOKEN=$(curl -fsS --connect-timeout 3 --max-time 5 -X PUT \
  -H 'X-aws-ec2-metadata-token-ttl-seconds: 60' \
  http://169.254.169.254/latest/api/token)
test "$(curl -fsS --connect-timeout 3 --max-time 5 \
  -H "X-aws-ec2-metadata-token: $UMESHRAUT_IMDS_TOKEN" \
  http://169.254.169.254/latest/meta-data/public-ipv4)" = 13.232.164.76
unset UMESHRAUT_IMDS_TOKEN
cat /etc/os-release
df -h /
free -h
```

If metadata access is disabled, verify this session against the instance in the AWS console before proceeding. An error with `set -e` may close the shell; reconnect and investigate before running later sections.

## 2. Install dependencies and clone

```bash
sudo apt-get update
sudo apt-get install -y git curl ca-certificates python3 python3-venv python3-dev \
  build-essential libffi-dev libssl-dev nodejs npm nginx apache2-utils dnsutils certbot
python3 --version
node --version
npm --version
dig +short A umeshraut.com
dig +short AAAA umeshraut.com
```

The A result must include `13.232.164.76` and no other unintended server. Vite requires Node `^20.19.0 || >=22.12.0`; the `--engine-strict` install below stops if the Ubuntu package is incompatible. Windows verification used Python 3.11.9 and Node 24.19.0; the Ubuntu package combination must pass the tests below.

On the 1 GiB t3.micro, add build headroom if there is no swap. This needs at least 2 GiB of free disk space and creates a new file only:

```bash
if [ -z "$(swapon --show=NAME --noheadings)" ]; then
  sudo test ! -e /swapfile-umeshraut
  sudo fallocate -l 2G /swapfile-umeshraut
  sudo chmod 600 /swapfile-umeshraut
  sudo mkswap /swapfile-umeshraut
  sudo swapon /swapfile-umeshraut
  if ! grep -q '^/swapfile-umeshraut ' /etc/fstab; then
    printf '%s\n' '/swapfile-umeshraut none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
  fi
fi
```

Create an empty project directory if absent, or fast-forward an existing clean checkout of this exact repository. Never overwrite an unrelated or modified directory:

```bash
test ! -L /home/ubuntu/umeshraut
mkdir -p /home/ubuntu/umeshraut
cd /home/ubuntu/umeshraut
if [ -d .git ]; then
  test "$(git remote get-url origin)" = https://github.com/uddraut/umeshraut.com.git
  test "$(git branch --show-current)" = main
  test -z "$(git status --porcelain)"
  git pull --ff-only origin main
elif [ -z "$(find . -mindepth 1 -maxdepth 1 -print -quit)" ]; then
  git clone --branch main https://github.com/uddraut/umeshraut.com.git .
else
  printf '%s\n' 'Directory is not an empty directory or the expected Git checkout. Stop.' >&2
  exit 1
fi
git log -1 --oneline
test ! -e .venv
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python -m pip check
cd user_web_portal
npm ci --engine-strict
npm run build
cd ..
UMEX_BASE_URL=http://localhost:8000 .venv/bin/python -m unittest backend.tests.test_core -v
```

Expected: **19 tests pass**. They use temporary databases and mocked brokers, not the installation's application data. The known Starlette/httpx deprecation warning is recorded in PROJECT_STATUS.md. If `.venv` already exists, this fresh-install block deliberately stops; inspect it and use the update section instead of deleting it.

## 3. Create this application's service

The following names must be unused. If any exist, stop and inspect them; these commands are not a replacement for an existing installation:

```bash
for target in /etc/umeshraut.env /etc/systemd/system/umeshraut.service \
  /etc/nginx/sites-available/umeshraut.com /etc/nginx/sites-enabled/umeshraut.com \
  /etc/nginx/umeshraut.htpasswd /var/lib/umeshraut; do
  sudo test ! -e "$target"
  sudo test ! -L "$target"
done
sudo install -d -o ubuntu -g ubuntu -m 0700 /var/lib/umeshraut
sudo install -m 0600 /dev/null /etc/umeshraut.env
sudo tee /etc/umeshraut.env >/dev/null <<'ENV'
UMEX_BASE_URL=https://umeshraut.com
UMEX_STATE_DIR=/var/lib/umeshraut
UMEX_DATABASE_URL=sqlite:////var/lib/umeshraut/umex.db
PYTHONDONTWRITEBYTECODE=1
PYTHONUNBUFFERED=1
ENV
sudo tee /etc/systemd/system/umeshraut.service >/dev/null <<'UNIT'
[Unit]
Description=umeshraut.com private research application
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=ubuntu
Group=ubuntu
WorkingDirectory=/home/ubuntu/umeshraut
EnvironmentFile=/etc/umeshraut.env
ExecStartPre=/home/ubuntu/umeshraut/.venv/bin/python -m alembic -c backend/alembic.ini upgrade head
ExecStart=/home/ubuntu/umeshraut/.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1 --proxy-headers --forwarded-allow-ips 127.0.0.1 --no-access-log
Restart=on-failure
RestartSec=5
TimeoutStopSec=120
UMask=0077
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths=/var/lib/umeshraut
RestrictSUIDSGID=true

[Install]
WantedBy=multi-user.target
UNIT
sudo systemd-analyze verify /etc/systemd/system/umeshraut.service
sudo systemctl daemon-reload
sudo systemctl enable --now umeshraut.service
sudo systemctl status umeshraut.service --no-pager
curl --fail --retry 10 --retry-connrefused --retry-delay 2 http://127.0.0.1:8000/api/v1/health
```

Expect `status=ok`, `mode=local_research`, `live_trading=false`. The service uses the unprivileged `ubuntu` account with privilege elevation disabled, read-only source/home, and writes limited to its state directory plus private temporary storage. Its working directory is the requested checkout. No existing service is edited or stopped.

Create the owner from the SSH terminal while the app is still reachable only on loopback. Password input is hidden and never passed on the command line. This calls the existing local setup API; it does not seed an account or bypass its validation:

```bash
cd /home/ubuntu/umeshraut
.venv/bin/python -c '
import getpass, json, urllib.request, urllib.error
base = "http://127.0.0.1:8000/api/v1/auth/"
with urllib.request.urlopen(base + "setup-status", timeout=10) as response:
    if not json.load(response)["setup_required"]:
        raise SystemExit("Owner already exists; use the existing account.")
name = input("Owner name: ").strip()
email = input("Owner email: ").strip()
password = getpass.getpass("New owner password (12+ characters): ")
if password != getpass.getpass("Repeat password: "):
    raise SystemExit("Passwords do not match; nothing changed.")
request = urllib.request.Request(base + "setup",
    data=json.dumps(dict(name=name, email=email, password=password)).encode(),
    headers={"Content-Type": "application/json", "X-UMEX-Request": "1", "Origin": "https://umeshraut.com"},
    method="POST")
try:
    with urllib.request.urlopen(request, timeout=30) as response:
        print("Owner created. Sign in through HTTPS after the remaining setup.")
except urllib.error.HTTPError as error:
    raise SystemExit("Owner setup failed with HTTP " + str(error.code))
'
```

## 4. Configure Nginx and obtain SSL

First serve only the certificate challenge over HTTP. Application traffic is not proxied before TLS exists. The dedicated site does not disable or overwrite Nginx's other sites. This follows Ubuntu's [site-file configuration model](https://ubuntu.com/server/docs/how-to/web-services/configure-nginx/).

```bash
sudo install -d -m 0755 /var/www/umeshraut-acme
sudo tee /etc/nginx/sites-available/umeshraut.com >/dev/null <<'NGINX'
server {
    listen 80;
    server_name umeshraut.com www.umeshraut.com;
    access_log off;
    error_log /dev/null;
    location ^~ /.well-known/acme-challenge/ {
        root /var/www/umeshraut-acme;
        try_files $uri =404;
    }
    location / { return 404; }
}
NGINX
sudo ln -s /etc/nginx/sites-available/umeshraut.com /etc/nginx/sites-enabled/umeshraut.com
sudo nginx -t
sudo systemctl enable --now nginx
sudo systemctl reload nginx
sudo certbot certonly --webroot -w /var/www/umeshraut-acme \
  --cert-name umeshraut.com -d umeshraut.com -d www.umeshraut.com
```

Certbot asks for an email address and agreement to its terms. Proceed only after issuance succeeds. [Certbot's webroot mode](https://eff-certbot.readthedocs.io/en/stable/using.html#webroot) obtains a certificate without rewriting other Nginx sites. If UFW is already active, allow `OpenSSH` and `Nginx Full` before using this website; this guide does not turn on or reset a firewall. Port 80 must remain reachable for HTTP certificate renewal.

Create an additional site password interactively. It is separate from your app account and keeps this research build private. The existence check prevents replacing a password file on a rerun:

```bash
sudo test ! -e /etc/nginx/umeshraut.htpasswd
sudo htpasswd -cB /etc/nginx/umeshraut.htpasswd siteowner
sudo chown root:www-data /etc/nginx/umeshraut.htpasswd
sudo chmod 0640 /etc/nginx/umeshraut.htpasswd
sudo cp -p /etc/nginx/sites-available/umeshraut.com "/etc/nginx/sites-available/umeshraut.com.http-backup-$(date -u +%Y%m%dT%H%M%SZ)"
sudo tee /etc/nginx/sites-available/umeshraut.com >/dev/null <<'NGINX'
server {
    listen 80;
    server_name umeshraut.com www.umeshraut.com;
    access_log off;
    error_log /dev/null;
    location ^~ /.well-known/acme-challenge/ {
        root /var/www/umeshraut-acme;
        try_files $uri =404;
    }
    location / { return 301 https://umeshraut.com$request_uri; }
}
server {
    listen 443 ssl;
    server_name umeshraut.com;
    ssl_certificate /etc/letsencrypt/live/umeshraut.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/umeshraut.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    access_log off;
    error_log /dev/null;
    client_max_body_size 4000000;
    auth_basic "Private research";
    auth_basic_user_file /etc/nginx/umeshraut.htpasswd;

    location = /api/v1/auth/setup { return 403; }
    location = /api/v1/auth/setup/ { return 403; }
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host umeshraut.com;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto https;
        proxy_set_header Forwarded "";
        proxy_set_header Authorization "";
        proxy_set_header Connection "";
        proxy_read_timeout 180s;
        proxy_send_timeout 180s;
    }
}
server {
    listen 443 ssl;
    server_name www.umeshraut.com;
    ssl_certificate /etc/letsencrypt/live/umeshraut.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/umeshraut.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    access_log off;
    error_log /dev/null;
    return 301 https://umeshraut.com$request_uri;
}
NGINX
sudo nginx -t
sudo systemctl reload nginx
```

[Nginx Basic Auth](https://nginx.org/en/docs/http/ngx_http_auth_basic_module.html) protects application requests. The [proxy headers](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_set_header) overwrite client-supplied forwarding values; the application trusts only its loopback proxy. Request access/error logs for this virtual host are disabled because broker callbacks contain short-lived tokens. Do not enable URL logging for those callbacks.

## 5. Check HTTPS and renewal

```bash
sudo systemctl is-active umeshraut.service nginx
sudo ss -ltnp 'sport = :8000'
curl -sS -o /dev/null -w '%{http_code}\n' https://umeshraut.com/
curl --fail --user siteowner https://umeshraut.com/api/v1/health
curl -sS -o /dev/null -w '%{http_code}\n' -X POST https://umeshraut.com/api/v1/auth/setup
sudo install -d -m 0755 /etc/letsencrypt/renewal-hooks/deploy
sudo test ! -e /etc/letsencrypt/renewal-hooks/deploy/umeshraut-nginx
sudo tee /etc/letsencrypt/renewal-hooks/deploy/umeshraut-nginx >/dev/null <<'HOOK'
#!/bin/sh
set -eu
/usr/sbin/nginx -t
/usr/bin/systemctl reload nginx
HOOK
sudo chmod 0755 /etc/letsencrypt/renewal-hooks/deploy/umeshraut-nginx
sudo systemctl enable --now certbot.timer
sudo certbot renew --cert-name umeshraut.com --dry-run --run-deploy-hooks
systemctl list-timers --all | grep -i certbot
```

Expect port 8000 on **127.0.0.1 only**, HTTPS without a site password returning **401**, authenticated health returning the research-mode JSON, and public setup returning **403**. `curl --user siteowner` prompts without exposing the password. The renewal timer and deploy hook keep Nginx using renewed certificates; [Certbot documents renewal and deploy hooks](https://eff-certbot.readthedocs.io/en/stable/using.html#renewing-certificates). A dry run alone does not prove an unattended production renewal or backup restore.

Open **https://umeshraut.com**. Enter the site password, then your owner account. Real Kite access remains unverified; if using it, set its callback to `https://umeshraut.com/api/v1/brokers/kite/callback` and retain the research-only boundary. No broker order capability is enabled.

## 6. Future GitHub pulls on this new server

Do not rerun the fresh-install sections. Preserve `/etc/umeshraut.env`, the site password, TLS configuration, and `/var/lib/umeshraut` (database **and** `credential.key`). Stop this service before a consistent backup or migration. Backups stay outside Git:

```bash
set -euo pipefail
cd /home/ubuntu/umeshraut
test "$(git remote get-url origin)" = https://github.com/uddraut/umeshraut.com.git
test "$(git branch --show-current)" = main
test -z "$(git status --porcelain)"
UMESHRAUT_PREVIOUS_COMMIT=$(git rev-parse HEAD)
sudo systemctl stop umeshraut.service
sudo install -d -m 0700 /var/backups/umeshraut
UMESHRAUT_BACKUP="/var/backups/umeshraut/$(date -u +%Y%m%dT%H%M%SZ)"
sudo install -d -m 0700 "$UMESHRAUT_BACKUP"
sudo tar -C /var/lib -czf "$UMESHRAUT_BACKUP/state.tar.gz" umeshraut
sudo cp -p /etc/umeshraut.env /etc/systemd/system/umeshraut.service \
  /etc/nginx/sites-available/umeshraut.com /etc/nginx/umeshraut.htpasswd "$UMESHRAUT_BACKUP/"
printf '%s\n' "$UMESHRAUT_PREVIOUS_COMMIT" | sudo tee "$UMESHRAUT_BACKUP/commit.txt" >/dev/null
git pull --ff-only origin main
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python -m pip check
cd user_web_portal
npm ci --engine-strict
npm run build
cd ..
UMEX_BASE_URL=http://localhost:8000 .venv/bin/python -m unittest backend.tests.test_core -v
sudo systemctl start umeshraut.service
curl --fail --retry 10 --retry-connrefused --retry-delay 2 http://127.0.0.1:8000/api/v1/health
git log -1 --oneline
```

If a step fails, leave the service stopped and inspect the failure. Do not force-pull, regenerate the key, replace the database, or blindly downgrade code across a migration. The recorded commit and stopped-state backup support a reviewed recovery; restoration and cloud availability have not been tested. For this service's startup diagnostics use `sudo journalctl -u umeshraut.service -n 50 --no-pager`, and avoid sharing logs without checking for sensitive values.
