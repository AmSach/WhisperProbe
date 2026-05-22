"""WhisperProbe network diagnostic tools."""

import asyncio
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from typing import Any, Optional


def _check_tool(name: str) -> bool:
    return shutil.which(name) is not None


PING_PATH = shutil.which("ping") or "ping"
TRACEROUTE_PATH = shutil.which("traceroute") or shutil.which("traceroute6") or "traceroute"
DIG_PATH = shutil.which("dig") or "dig"
CURL_PATH = shutil.which("curl") or "curl"


@dataclass
class PingResult:
    target: str
    packets_sent: int
    packets_received: int
    packet_loss: float
    min_rtt_ms: Optional[float]
    avg_rtt_ms: Optional[float]
    max_rtt_ms: Optional[float]
    results: list[dict]


def run_ping(target: str, count: int = 4, timeout: int = 10) -> dict[str, Any]:
    try:
        proc = subprocess.run(
            [PING_PATH, "-c", str(count), "-W", str(timeout), target],
            capture_output=True,
            text=True,
            timeout=timeout + 5,
        )
        output = proc.stdout

        packets_sent = packets_received = 0
        packet_loss = 0.0
        min_rtt = avg_rtt = max_rtt = None

        m_sent = re.search(r"(\d+) packets transmitted", output)
        m_recv = re.search(r"(\d+) received", output)
        m_loss = re.search(r"(\d+(?:\.\d+)?)% packet loss", output)
        if m_sent:
            packets_sent = int(m_sent.group(1))
        if m_recv:
            packets_received = int(m_recv.group(1))
        if m_loss:
            packet_loss = float(m_loss.group(1))

        m_rtt = re.search(
            r"rtt min/avg/max/mdev = ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)",
            output,
        )
        if m_rtt:
            min_rtt = float(m_rtt.group(1))
            avg_rtt = float(m_rtt.group(2))
            max_rtt = float(m_rtt.group(3))

        results = []
        for line in output.splitlines():
            m_seq = re.search(r"seq=(\d+).*time=([\d.]+)", line)
            if m_seq:
                results.append({
                    "seq": int(m_seq.group(1)),
                    "time_ms": float(m_seq.group(2)),
                })

        return {
            "target": target,
            "packets_sent": packets_sent,
            "packets_received": packets_received,
            "packet_loss": packet_loss,
            "min_rtt_ms": min_rtt,
            "avg_rtt_ms": avg_rtt,
            "max_rtt_ms": max_rtt,
            "results": results,
            "success": True,
        }
    except Exception as e:
        return {
            "target": target,
            "success": False,
            "error": str(e),
        }


@dataclass
class TracerouteHop:
    hop: int
    ip: Optional[str]
    hostname: Optional[str]
    rtt_ms: Optional[float]


def run_traceroute(target: str, max_hops: int = 30, timeout: int = 30) -> dict[str, Any]:
    cmd = [TRACEROUTE_PATH, "-m", str(max_hops), "-w", str(timeout // max_hops), target]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout + 5,
        )
        output = proc.stdout
        hops = []
        for line in output.splitlines():
            m = re.match(r"\s*(\d+)\s+(.+)", line)
            if not m:
                continue
            hop_num = int(m.group(1))
            rest = m.group(2).strip()

            ip = hostname = None
            rtt = None

            ip_match = re.search(r"\(([^)]+)\)", rest)
            if ip_match:
                ip = ip_match.group(1)
            rtt_match = re.search(r"([\d.]+)\s*ms", rest)
            if rtt_match:
                rtt = float(rtt_match.group(1))

            host_match = re.search(r"^([\w.-]+)", rest)
            if host_match and not host_match.group(1).isdigit():
                hostname = host_match.group(1)

            hops.append({
                "hop": hop_num,
                "ip": ip,
                "hostname": hostname,
                "rtt_ms": rtt,
            })

        return {"target": target, "hops": hops, "success": True}
    except Exception as e:
        return {"target": target, "success": False, "error": str(e)}


def run_dig(target: str, record_type: str = "A", server: Optional[str] = None) -> dict[str, Any]:
    cmd = [DIG_PATH, target, record_type, "+short"]
    if server:
        cmd.extend(["@", server])
    try:
        start = time.time()
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        elapsed_ms = (time.time() - start) * 1000
        answers = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
        return {
            "target": target,
            "record_type": record_type,
            "answers": answers,
            "query_time_ms": round(elapsed_ms, 2),
            "success": True,
        }
    except Exception as e:
        return {"target": target, "record_type": record_type, "success": False, "error": str(e)}


def run_curl(url: str, method: str = "GET", timeout: int = 30, headers: Optional[dict] = None) -> dict[str, Any]:
    try:
        start = time.time()
        cmd = [CURL_PATH, "-s", "-w", "\\n%{http_code}\\n%{time_total}", "-X", method, url]
        if headers:
            for k, v in headers.items():
                cmd += ["-H", f"{k}: {v}"]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        elapsed_ms = (time.time() - start) * 1000

        lines = proc.stdout.splitlines()
        if len(lines) >= 2:
            body = "\n".join(lines[:-2])
            status_code = int(lines[-2])
        else:
            body = proc.stdout
            status_code = 0

        header_match = re.findall(r"([^\r\n:]+): ([^\r\n]+)", proc.stderr[:2000])
        headers_dict = dict(header_match)

        return {
            "url": url,
            "method": method,
            "status_code": status_code,
            "response_time_ms": round(elapsed_ms, 2),
            "headers": headers_dict,
            "body_preview": body[:500],
            "success": True,
        }
    except Exception as e:
        return {"url": url, "method": method, "success": False, "error": str(e)}


def run_speedtest() -> dict[str, Any]:
    try:
        import speedtest
        st = speedtest.Speedtest()
        st.get_best_server()
        download_mbps = st.download() / 1_000_000
        upload_mbps = st.upload() / 1_000_000
        ping_ms = st.results.ping
        server = st.results.server
        return {
            "download_mbps": round(download_mbps, 2),
            "upload_mbps": round(upload_mbps, 2),
            "ping_ms": ping_ms,
            "server": {
                "name": server.get("name", "unknown"),
                "location": f"{server.get('country', '')} {server.get('sponsor', '')}".strip(),
            },
            "success": True,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_available_tools() -> dict[str, bool]:
    return {
        "ping": _check_tool("ping"),
        "traceroute": _check_tool("traceroute") or _check_tool("traceroute6"),
        "dig": _check_tool("dig"),
        "curl": _check_tool("curl"),
        "speedtest": True,
    }