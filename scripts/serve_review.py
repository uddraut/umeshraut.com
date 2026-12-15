"""Loopback-only, dependency-free viewer for the Phase 0 review documents."""

from argparse import ArgumentParser
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS = {
    "README.md": "Start here",
    "docs/EXISTING_SYSTEM_AUDIT.md": "01 / Existing-system audit",
    "ARCHITECTURE.md": "02 / Architecture & dependencies",
    "DATABASE_SCHEMA.md": "03 / Database design",
    "SECURITY.md": "04 / Security design",
    "DEVELOPMENT_PLAN.md": "05 / Roadmap & acceptance",
    "docs/REVIEW_DECISIONS.md": "06 / Review decisions",
    "PROJECT_STATUS.md": "07 / Actual project status",
    "API_DOCUMENTATION.md": "08 / API contracts",
    "STRATEGY_DEVELOPMENT_GUIDE.md": "09 / Strategy SDK",
    "DEPLOYMENT_GUIDE.md": "10 / Local startup & deployment",
    "CHANGELOG.md": "Change log",
}

STYLE = """
:root{color-scheme:dark;font-family:Segoe UI,Arial,sans-serif;background:#0c111b;color:#dce5f2}
*{box-sizing:border-box}body{margin:0}header{padding:24px 32px;border-bottom:1px solid #273347;display:flex;justify-content:space-between;align-items:center;gap:16px}
.brand{font-size:23px;font-weight:700;letter-spacing:2px}.brand span{color:#68dbc4}.sub{color:#93a4bd;font-size:12px;margin-top:6px;letter-spacing:1px}
.badge{font-size:12px;border:1px solid #715d2b;color:#efd18d;padding:8px 12px;border-radius:5px}
.layout{display:grid;grid-template-columns:265px minmax(0,1fr);max-width:1600px;margin:auto}
nav{padding:25px 16px;border-right:1px solid #273347}nav a{display:block;text-decoration:none;color:#9eafc5;font-size:13px;line-height:1.5;padding:12px;border-radius:5px;margin-bottom:4px}
nav a:hover,nav a.active{background:#192638;color:#7ee2ce}main{padding:30px 40px;min-width:0}
.notice{border-left:3px solid #e5b95e;background:#1f201e;color:#d5c7a8;padding:16px;font-size:13px;line-height:1.7;margin-bottom:28px}
.eyebrow{color:#6dd8c3;font-size:11px;letter-spacing:2px;text-transform:uppercase}h1{font-weight:600;font-size:26px;margin:10px 0 24px}
pre{font-family:Consolas,monospace;font-size:14px;line-height:1.85;white-space:pre-wrap;overflow-wrap:anywhere;margin:0;color:#bdcadd}
footer{font-size:12px;line-height:1.6;color:#8495ad;padding:30px 0;border-top:1px solid #273347;margin-top:28px}
@media(max-width:800px){header{padding:20px;align-items:flex-start;flex-direction:column}.layout{grid-template-columns:1fr}nav{border-right:0;border-bottom:1px solid #273347;display:flex;overflow-x:auto;padding:12px}nav a{flex:0 0 auto;margin:0}main{padding:24px 20px}pre{font-size:12px}}
"""


def render(document: str) -> bytes:
    navigation = "".join(
        f'<a class="{"active" if name == document else ""}" href="/?doc={escape(name, quote=True)}">{escape(label)}</a>'
        for name, label in DOCUMENTS.items()
    )
    content = escape((ROOT / document).read_text(encoding="utf-8"))
    title = escape(DOCUMENTS[document])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · UMEX Quant</title><style>{STYLE}</style></head>
<body><header><div><div class="brand"><span>U</span>MEX</div><div class="sub">QUANT PLATFORM / ARCHITECTURE REVIEW</div></div><div class="badge">PHASE 0 · LOCAL DOCUMENT REVIEW</div></header>
<div class="layout"><nav aria-label="Review documents">{navigation}</nav><main>
<div class="notice">Architecture proposal only. Trading application, broker connections and live market data are not implemented. The supplied master prompt requires architecture review before Phase 1.</div>
<div class="eyebrow">Research · Strategy · Execution</div><h1>{title}</h1>
<pre>{content}</pre><footer>15 December 2026 · Local review workspace<br>Documents are displayed as plain Markdown. Mermaid diagrams remain source text.</footer>
</main></div></body></html>""".encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.respond()

    def do_HEAD(self):
        self.respond(head=True)

    def respond(self, head=False):
        request = urlsplit(self.path)
        if request.path != "/":
            self.send_error(404, "Document not found")
            return
        document = parse_qs(request.query).get("doc", ["README.md"])[0]
        if document not in DOCUMENTS:
            self.send_error(404, "Document not found")
            return
        try:
            body = render(document)
        except OSError:
            self.send_error(503, "Review document unavailable")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        if not head:
            self.wfile.write(body)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError:
        parser.exit(1, f"Cannot bind localhost port {args.port}; choose an unused --port.\n")
    print(f"UMEX architecture review: http://localhost:{args.port}", flush=True)
    print("Document viewer only; no trading application is running.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
