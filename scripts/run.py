"""Start the local application without changing PowerShell execution policy."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
os.chdir(root)
sys.path.insert(0, str(root))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--qa', action='store_true', help='Use isolated browser-test data and port 8001')
args = parser.parse_args()
port = 8001 if args.qa else 8000
if args.qa:
    state = root / '.local' / 'browser-qa'
    os.environ['UMEX_STATE_DIR'] = str(state)
    os.environ['UMEX_DATABASE_URL'] = f'sqlite:///{state / "qa.db"}'
    os.environ['UMEX_BASE_URL'] = 'http://127.0.0.1:8001'
subprocess.run([sys.executable, '-m', 'alembic', '-c', 'backend/alembic.ini', 'upgrade', 'head'], check=True)
import uvicorn
print(f'UMEX Quant: http://localhost:{port}', flush=True)
print('Local research only. Live orders disabled. Press Ctrl+C to stop.', flush=True)
uvicorn.run('backend.app.main:app', host='127.0.0.1', port=port, access_log=False)
