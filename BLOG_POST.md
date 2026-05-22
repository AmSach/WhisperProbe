# WhisperProbe: Self-Hosted Network Diagnostics with One API

*Published on: 2026-05-22*

## The Problem

Every sysadmin has been there: the network is acting up, and you reach for a dozen different tools — `ping`, `traceroute`, `dig`, `curl`, a speedtest website — switching between terminals, parsing different output formats, rebuilding the same commands in your head.

What if there was just **one endpoint** for all of it?

## Enter WhisperProbe

WhisperProbe is a self-hosted network diagnostic probe with a clean REST API, real-time WebSocket stream, and an embedded web dashboard. It wraps standard Unix networking tools behind a consistent JSON interface.

```bash
pip install whisperprobe
whisperprobe --port 8472 --open
```

That's it. Now you have:

- `GET /probe/ping?target=8.8.8.8&count=4`
- `GET /probe/traceroute?target=github.com`
- `GET /probe/dig?target=github.com&record_type=A`
- `GET /probe/curl?url=https://api.github.com`
- `GET /probe/speed`
- `WS /ws/stream` — stream any test in real-time

## Architecture

Built with **FastAPI** for the async HTTP layer, **Uvicorn** for production serving, and plain subprocess wrappers around standard tools (`ping`, `traceroute`, `dig`, `curl`). The WebSocket endpoint lets you fan out multiple probes and stream results as they arrive — no polling.

The embedded dashboard is a single HTML file with vanilla JS. Zero frontend build step.

## Why Not Just Script It?

You could. But WhisperProbe gives you:
- A **shareable URL** for your team's diagnostic endpoint
- **WebSocket streaming** for real-time UX
- **HTML fallback** on every endpoint — open `/probe/ping?target=example.com&format=html` in a browser
- **WebSocket multiplexing** — one connection, multiple probe types
- **Speedtest** integration (even has a server location field!)

## Next Steps

I'm planning to add:
- `nmap` integration for port scanning
- Multi-target fan-out via WebSocket
- Prometheus metrics endpoint (`/metrics`)
- TLS certificate expiration checks

## Try It

```bash
pip install whisperprobe
whisperprobe --open
```

Full source + docs: [github.com/AmSach/WhisperProbe](https://github.com/AmSach/WhisperProbe)

---

*WhisperProbe is MIT licensed. Built as part of the AmSach GitHub maintenance routine.*