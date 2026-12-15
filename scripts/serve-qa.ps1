$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$env:UMEX_STATE_DIR = Join-Path $projectRoot '.local\browser-qa'
$env:UMEX_DATABASE_URL = 'sqlite:///' + (Join-Path $env:UMEX_STATE_DIR 'qa.db')
$env:UMEX_BASE_URL = 'http://127.0.0.1:8001'
& '.\.venv\Scripts\python.exe' -m alembic -c backend/alembic.ini upgrade head
if ($LASTEXITCODE -ne 0) { throw 'QA migration failed.' }
& '.\.venv\Scripts\python.exe' -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001 --no-access-log
