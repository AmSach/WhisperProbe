"""WhisperProbe FastAPI server."""

import argparse
import json
import os
import webbrowser
from pathlib import Path

from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .tools import (
    get_available_tools,
    run_ping,
    run_traceroute,
    run_dig,
    run_curl,
    run_speedtest,
)


app = FastAPI(title="WhisperProbe", version=__version__)

STATIC_DIR = Path(__file__).parent.parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

HTML_MODE = False


@app.get("/health")
def health():
    return JSONResponse({
        "status": "ok",
        "version": __version__,
        "tools": get_available_tools(),
    })


@app.get("/probe/ping")
def probe_ping(
    target: str = Query(..., description="Target host or IP"),
    count: int = Query(4, ge=1, le=100, description="Number of packets"),
    timeout: int = Query(10, ge=1, le=60, description="Timeout in seconds"),
    format: str = Query("json", description="json or html"),
):
    result = run_ping(target, count=count, timeout=timeout)
    if format == "html" or HTML_MODE:
        return HTMLResponse(content=_ping_html(result))
    return JSONResponse(result)


@app.get("/probe/traceroute")
def probe_traceroute(
    target: str = Query(..., description="Target host"),
    max_hops: int = Query(30, ge=1, le=64, description="Max hops"),
    timeout: int = Query(30, ge=1, le=120, description="Timeout in seconds"),
    format: str = Query("json", description="json or html"),
):
    result = run_traceroute(target, max_hops=max_hops, timeout=timeout)
    if format == "html" or HTML_MODE:
        return HTMLResponse(content=_traceroute_html(result))
    return JSONResponse(result)


@app.get("/probe/dig")
def probe_dig(
    target: str = Query(..., description="DNS name"),
    record_type: str = Query("A", description="Record type (A, AAAA, MX, TXT, CNAME)"),
    server: str = Query(None, description="DNS server"),
    format: str = Query("json", description="json or html"),
):
    result = run_dig(target, record_type=record_type, server=server or None)
    if format == "html" or HTML_MODE:
        return HTMLResponse(content=_dig_html(result))
    return JSONResponse(result)


@app.get("/probe/curl")
def probe_curl(
    url: str = Query(..., description="URL to check"),
    method: str = Query("GET", description="HTTP method"),
    timeout: int = Query(30, ge=1, le=120, description="Timeout in seconds"),
    format: str = Query("json", description="json or html"),
):
    result = run_curl(url, method=method, timeout=timeout)
    if format == "html" or HTML_MODE:
        return HTMLResponse(content=_curl_html(result))
    return JSONResponse(result)


@app.get("/probe/speed")
def probe_speed(
    format: str = Query("json", description="json or html"),
):
    result = run_speedtest()
    if format == "html" or HTML_MODE:
        return HTMLResponse(content=_speed_html(result))
    return JSONResponse(result)


@app.get("/")
def index():
    html_path = STATIC_DIR / "dashboard.html"
    if html_path.exists():
        return HTMLResponse(content=html_path.read_text())
    return HTMLResponse(content=_DEFAULT_DASHBOARD)


@app.websocket("/ws/stream")
async def ws_stream(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            msg = await websocket.receive_text()
            try:
                data = json.loads(msg)
                cmd_type = data.get("type")
                params = data.get("params", {})
                result = {"id": data.get("id"), "success": True}

                if cmd_type == "ping":
                    result.update(run_ping(**params))
                elif cmd_type == "traceroute":
                    result.update(run_traceroute(**params))
                elif cmd_type == "dig":
                    result.update(run_dig(**params))
                elif cmd_type == "curl":
                    result.update(run_curl(**params))
                elif cmd_type == "speed":
                    result.update(run_speedtest())
                else:
                    result["success"] = False
                    result["error"] = f"Unknown type: {cmd_type}"

                await websocket.send_json(result)
            except json.JSONDecodeError:
                await websocket.send_json({"error": "Invalid JSON", "success": False})
    except WebSocketDisconnect:
        pass


# ── HTML formatters ──────────────────────────────────────────────────────────

def _ping_html(r: dict) -> str:
    if not r.get("success", False):
        return f"<p style='color:red'>Error: {r.get('error', 'unknown')}</p>"
    return f"""
    <h3>Ping: {r['target']}</h3>
    <p>Sent: {r['packets_sent']} | Received: {r['packets_received']} | Loss: {r['packet_loss']}%</p>
    <p>RTT: min={r['min_rtt_ms']}ms avg={r['avg_rtt_ms']}ms max={r['max_rtt_ms']}ms</p>
    <pre>{json.dumps(r['results'], indent=2)}</pre>
    """


def _traceroute_html(r: dict) -> str:
    if not r.get("success", False):
        return f"<p style='color:red'>Error: {r.get('error', 'unknown')}</p>"
    rows = "".join(
        f"<tr><td>{h['hop']}</td><td>{h.get('ip','*')}</td>"
        f"<td>{h.get('hostname','-')}</td><td>{h.get('rtt_ms','*')}ms</td></tr>"
        for h in r.get("hops", [])
    )
    return f"""
    <h3>Traceroute: {r['target']}</h3>
    <table border='1' cellpadding='4'><tr><th>Hop</th><th>IP</th><th>Hostname</th><th>RTT</th></tr>{rows}</table>
    """


def _dig_html(r: dict) -> str:
    if not r.get("success", False):
        return f"<p style='color:red'>Error: {r.get('error', 'unknown')}</p>"
    answers = "<br>".join(r.get("answers", []) or ["(no results)"])
    return f"<h3>DIG: {r['target']} ({r['record_type']})</h3><p>Query time: {r['query_time_ms']}ms</p><p>Answers: {answers}</p>"


def _curl_html(r: dict) -> str:
    if not r.get("success", False):
        return f"<p style='color:red'>Error: {r.get('error', 'unknown')}</p>"
    color = "green" if r["status_code"] < 400 else "red"
    return f"""
    <h3>CURL: {r['url']}</h3>
    <p>Status: <span style='color:{color}'>{r['status_code']}</span> | Time: {r['response_time_ms']}ms</p>
    <pre style='background:#f5f5f5;padding:8px'>{r.get('body_preview','')}</pre>
    """


def _speed_html(r: dict) -> str:
    if not r.get("success", False):
        return f"<p style='color:red'>Error: {r.get('error', 'unknown')}</p>"
    srv = r.get("server", {})
    return f"""
    <h3>Speed Test</h3>
    <p>Download: <b>{r['download_mbps']} Mbps</b></p>
    <p>Upload: <b>{r['upload_mbps']} Mbps</b></p>
    <p>Ping: {r['ping_ms']}ms</p>
    <p>Server: {srv.get('name','?')} ({srv.get('location','?')})</p>
    """


_DEFAULT_DASHBOARD = """<!DOCTYPE html>
<html><head><title>WhisperProbe</title>
<style>
body{font-family:system-ui;max-width:800px;margin:2rem auto;padding:0 1rem;background:#0f0f14;color:#e0e0e0}
h1{color:#7dd3fc}
label{display:block;margin:.5rem 0 .2rem}
input,select,button{padding:.5rem;border-radius:6px;border:1px solid #333;background:#1a1a24;color:#e0e0e0}
button{background:#7dd3fc;color:#000;font-weight:bold;cursor:pointer;border:none}
button:hover{background:#38bdf8}
pre{background:#1a1a24;padding:1rem;border-radius:8px;overflow-x:auto;max-height:400px}
#result{margin-top:1rem}
.status{color:#86efac}
.error{color:#f87171}
</style></head>
<body>
<h1>WhisperProbe</h1>
<label>Test Type
<select id="type"><option value="ping">Ping</option><option value="traceroute">Traceroute</option>
<option value="dig">DNS Lookup</option><option value="curl">HTTP Check</option><option value="speed">Speed Test</option></select>
</label>
<label>Target / URL <input id="target" placeholder="e.g. 8.8.8.8 or github.com" size="40"></label>
<button onclick="runTest()">Run Test</button>
<div id="result"></div>
<script>
async function runTest() {
  const t = document.getElementById('type').value;
  const target = document.getElementById('target').value;
  const params = t === 'speed' ? {} : { target: target || '8.8.8.8' };
  document.getElementById('result').innerHTML = '<p class="status">Running...</p>';
  try {
    const r = await fetch('/probe/' + t + '?format=html&' + new URLSearchParams(params));
    const html = await r.text();
    document.getElementById('result').innerHTML = html;
  } catch(e) { document.getElementById('result').innerHTML = '<p class="error">Error: ' + e + '</p>'; }
}
</script></body></html>"""


def main():
    parser = argparse.ArgumentParser(description="WhisperProbe")
    parser.add_argument("--port", "-p", type=int, default=8472)
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--open", action="store_true", help="Open browser on startup")
    args = parser.parse_args()

    if args.open:
        webbrowser.open(f"http://localhost:{args.port}/")

    import uvicorn
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()