# WhisperProbe — Self-Hosted Network Diagnostic Probe

<div align="center">

**Your Network, Diagnosed via Sound.**

*A self-hosted network diagnostic probe with a REST API, real-time WebSocket stream, and embedded dashboard. Wraps standard tools (ping, traceroute, dig, curl, speedtest) behind a clean API.*

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/AmSach/WhisperProbe)](https://github.com/AmSach/WhisperProbe/stargazers)

</div>

---

## Why WhisperProbe?

When networks break, you need answers fast. WhisperProbe gives you a single endpoint to run ping, traceroute, DNS lookups, HTTP checks, and speed tests — returning clean JSON, streaming results via WebSocket, with a built-in dashboard.

- **One API** — `/probe/ping`, `/probe/traceroute`, `/probe/dig`, `/probe/curl`, `/probe/speed`
- **WebSocket stream** — Real-time output as commands run
- **Embedded dashboard** — Web UI at `/` for human-readable results
- **JSON-first** — Machine-parseable by default, HTML by request
- **Self-hosted** — No cloud dependency, runs on any machine with Python 3.10+

## Install

```bash
pip install whisperprobe
whisperprobe --port 8472
```

Or from source:

```bash
git clone https://github.com/AmSach/WhisperProbe.git
cd WhisperProbe
pip install -e .
whisperprobe --port 8472
```

**Requirements:** Python 3.10+, `requests`, `fastapi`, `uvicorn`, `httpx`, `speedtest-cli`

## API Reference

All endpoints return JSON by default. Add `?format=html` for browser-friendly output.

### Health

```
GET /health
```
Returns `{ "status": "ok", "tools": { "ping": true, ... } }`

### Ping

```
GET /probe/ping?target=8.8.8.8&count=4
```
```json
{
  "target": "8.8.8.8",
  "packets_sent": 4,
  "packets_received": 4,
  "packet_loss": 0.0,
  "min_rtt_ms": 12.4,
  "avg_rtt_ms": 14.2,
  "max_rtt_ms": 16.1,
  "results": [
    { "seq": 0, "time_ms": 12.4 },
    { "seq": 1, "time_ms": 14.1 },
    ...
  ]
}
```

### Traceroute

```
GET /probe/traceroute?target=google.com&max_hops=30
```
```json
{
  "target": "google.com",
  "hops": [
    { "hop": 1, "ip": "192.168.1.1", "hostname": "router.local", "rtt_ms": 2.1 },
    { "hop": 2, "ip": "72.14.215.85", "hostname": "unknown", "rtt_ms": 10.3 },
    ...
  ]
}
```

### DNS Lookup

```
GET /probe/dig?target=github.com&record_type=A
```
```json
{
  "target": "github.com",
  "record_type": "A",
  "answers": ["140.82.121.3"],
  "query_time_ms": 8.2
}
```

### HTTP Check

```
GET /probe/curl?url=https://api.github.com&method=GET&timeout=10
```
```json
{
  "url": "https://api.github.com",
  "status_code": 200,
  "response_time_ms": 234.5,
  "headers": { "content-type": "application/json", ... },
  "body_preview": "{\"current_user_url\": \"https://api.github.com/user\"..."
}
```

### Speed Test

```
GET /probe/speed
```
```json
{
  "download_mbps": 94.3,
  "upload_mbps": 38.7,
  "ping_ms": 12.4,
  "server": { "name": "Comcast", "location": "San Jose, CA" }
}
```

### WebSocket Stream

```
WS /ws/stream
```
Send: `{ "id": "1", "type": "ping", "params": { "target": "8.8.8.8", "count": 4 } }`
Receive: streamed JSON lines as results arrive

## Architecture

```
whisperprobe/
├── core/
│   ├── __init__.py
│   ├── server.py          # FastAPI app, routes
│   ├── tools.py           # ping, traceroute, dig, curl, speed wrappers
│   └── ws.py              # WebSocket handler
├── static/
│   └── dashboard.html     # Embedded web dashboard
├── tests/
│   └── test_tools.py      # Unit tests for each tool
├── requirements.txt
├── setup.py
└── README.md
```

## Dashboard

The embedded dashboard at `/` provides:
- Target input + test type selector
- Live results display
- History of recent probes (session memory)
- Copy-as-cURL / Copy-as-JSON buttons

## License

MIT — AmSach 2026