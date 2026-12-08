#!/usr/bin/env python3
# Copyright © 2026 Josue Ivan Sanchez. All rights reserved.
"""KeepTheTunnelFlow — one page that shows whether every MCP tunnel/port is up.

Small server, Python standard library only, no dependencies.
Runs on the laptop (Windows). Binds the host in config.json (0.0.0.0 so the
phone can reach it on home Wi-Fi) — POST /api/restart therefore requires a
bearer token (KEEPTHETUNNELFLOW_TOKEN env var); GET / and GET /api/status
stay public (read-only status). See AUTH.md.

What it does:
  * Reads config.json (one entry per tunnel/port) at startup.
  * GET  /            -> the status page (index.html).
  * GET  /api/status  -> live check results for every entry as JSON.
  * POST /api/restart/<entry-id> -> runs ONLY the restart commands listed
    for that entry in config.json. It never runs anything else.

What it does NOT do:
  * It holds no secrets. Token FILES are referenced by path only in the
    config; the server reads one only at the moment it needs an
    authenticated /health probe, holds it in memory, and never logs it,
    never shows it in the UI, never writes it to disk.
  * It never creates a tunnel or share. It only reports status and runs
    the restart commands the config lists.
  * It never crashes because of one bad entry: a bad entry is skipped with
    a warning in the log and a banner in the UI.

Run:  python server.py        (then open http://127.0.0.1:8421)
      python server.py --port 8421 --host 127.0.0.1
"""
import argparse
import hmac
import json
import logging
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from logging.handlers import RotatingFileHandler
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "config.json"
INDEX_PATH = HERE / "index.html"
LOG_PATH = HERE / "keep-the-tunnel-flow.log"

# ---------------------------------------------------------------- auth guard
# Added Dec 7, 2026 — bearer-token auth on MUTATING endpoints only.
# The page binds 0.0.0.0 (so the phone can reach it on home Wi-Fi), which
# means anyone on the LAN could call POST /api/restart without this guard.
# GET / and GET /api/status stay public (read-only status).
# Token comes from the KEEPTHETUNNELFLOW_TOKEN env var — never from
# config.json, never in code, never logged. Generate one with:
#   python -c "import secrets; print(secrets.token_urlsafe(32))"
# Fail closed: if the env var is unset, main() refuses to start the
# server (see the check in main()). Clients send:
#   Authorization: Bearer <token>
# Comparison is hmac.compare_digest (constant time). The presented token
# is never logged.
AUTH_TOKEN = os.environ.get("KEEPTHETUNNELFLOW_TOKEN", "")

# ---------------------------------------------------------------- logging
logger = logging.getLogger("keep-the-tunnel-flow")
logger.setLevel(logging.INFO)
logger.addHandler(logging.StreamHandler(sys.stdout))
try:
    logger.addHandler(RotatingFileHandler(LOG_PATH, maxBytes=1_000_000,
                                         backupCount=1, encoding="utf-8"))
except OSError as exc:  # read-only folder etc: stdout logging still works
    print(f"warning: could not open log file {LOG_PATH}: {exc}", file=sys.stderr)
for handler in logger.handlers:
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S"))


def log(level, msg):
    getattr(logger, level, logger.info)(msg)


# ---------------------------------------------------------------- config
def load_config():
    """Load config.json. Returns (config dict, list of warnings). Never raises."""
    warnings = []
    try:
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"entries": []}, [f"config.json not found at {CONFIG_PATH}"]
    except json.JSONDecodeError as exc:
        return {"entries": []}, [f"config.json is not valid JSON: {exc}"]
    except OSError as exc:
        return {"entries": []}, [f"config.json could not be read: {exc}"]
    if not isinstance(raw, dict):
        return {"entries": []}, ["config.json must contain one JSON object"]
    entries = raw.get("entries")
    if not isinstance(entries, list):
        return raw, ["config.json has no 'entries' list"]
    good = []
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            warnings.append(f"entry #{i} is not an object — skipped")
            continue
        if not entry.get("id") or not entry.get("name"):
            warnings.append(f"entry #{i} has no id or name — skipped")
            continue
        if not isinstance(entry.get("check"), dict) and not entry.get("planned"):
            warnings.append(f"entry '{entry.get('id')}' has no check — "
                            "it will show as unknown")
        good.append(entry)
    raw["entries"] = good
    return raw, warnings


CONFIG, CONFIG_WARNINGS = load_config()
for warning in CONFIG_WARNINGS:
    log("warning", warning)
HOST = str(CONFIG.get("host", "127.0.0.1"))
PORT = int(CONFIG.get("port", 8421))
REFRESH_SECONDS = int(CONFIG.get("refresh_seconds", 30))
DEFAULT_TIMEOUT = int(CONFIG.get("check_timeout_seconds", 5))
PUBLIC_TIMEOUT = int(CONFIG.get("public_check_timeout_seconds", 10))
ADB_PATH = str(CONFIG.get("adb_path", "adb"))
ENTRIES = [e for e in CONFIG.get("entries", []) if e.get("enabled", True)]


def find_entry(entry_id):
    for entry in ENTRIES:
        if entry.get("id") == entry_id:
            return entry
    return None


# ---------------------------------------------------------------- checks
# Every check returns {"ok": bool, "detail": str, "latency_ms": int|None,
#                      "extra": dict} — and never raises.

def check_http(check):
    url = check.get("url", "")
    expect = int(check.get("expect_status", 200))
    timeout = float(check.get("timeout", PUBLIC_TIMEOUT))
    started = time.monotonic()
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            body = resp.read(512)
    except urllib.error.HTTPError as exc:
        status = exc.code
        body = b""
    except urllib.error.URLError as exc:
        ms = int((time.monotonic() - started) * 1000)
        reason = getattr(exc, "reason", exc)
        if isinstance(reason, ConnectionRefusedError):
            return {"ok": False, "detail": "not running (connection refused)",
                    "latency_ms": ms, "extra": {}}
        if isinstance(reason, socket.timeout) or "timed out" in str(reason):
            return {"ok": False, "detail": "no response (timed out)",
                    "latency_ms": ms, "extra": {}}
        if isinstance(reason, socket.gaierror) or "Name or service" in str(reason):
            return {"ok": False, "detail": "no network (DNS failed)",
                    "latency_ms": ms, "extra": {}}
        return {"ok": False, "detail": f"no response ({reason})",
                "latency_ms": ms, "extra": {}}
    except (TimeoutError, socket.timeout):
        ms = int((time.monotonic() - started) * 1000)
        return {"ok": False, "detail": "no response (timed out)",
                "latency_ms": ms, "extra": {}}
    except Exception as exc:  # a bad URL in the config, not a service failure
        ms = int((time.monotonic() - started) * 1000)
        return {"ok": False, "detail": f"check error: {exc}",
                "latency_ms": ms, "extra": {}}
    ms = int((time.monotonic() - started) * 1000)
    if status == expect:
        detail = f"HTTP {status}"
        extra = {}
        if expect == 200 and body:
            try:
                data = json.loads(body.decode("utf-8", "replace"))
                if isinstance(data, dict) and "models" in data:
                    extra["models"] = len(data["models"])
                    detail = f"HTTP 200 · {len(data['models'])} model(s)"
                elif isinstance(data, dict) and data.get("status") is True:
                    detail = "HTTP 200 · status ok"
            except (ValueError, UnicodeDecodeError):
                pass
        return {"ok": True, "detail": detail, "latency_ms": ms, "extra": extra}
    return {"ok": False, "detail": f"HTTP {status} (expected {expect})",
            "latency_ms": ms, "extra": {}}


def check_tcp(check):
    host = check.get("host", "127.0.0.1")
    port = int(check.get("port", 0))
    timeout = float(check.get("timeout", DEFAULT_TIMEOUT))
    started = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            pass
    except ConnectionRefusedError:
        ms = int((time.monotonic() - started) * 1000)
        return {"ok": False, "detail": "not running (connection refused)",
                "latency_ms": ms, "extra": {}}
    except (TimeoutError, socket.timeout):
        ms = int((time.monotonic() - started) * 1000)
        return {"ok": False, "detail": "no response (timed out)",
                "latency_ms": ms, "extra": {}}
    except OSError as exc:
        ms = int((time.monotonic() - started) * 1000)
        return {"ok": False, "detail": f"check error: {exc}",
                "latency_ms": ms, "extra": {}}
    ms = int((time.monotonic() - started) * 1000)
    return {"ok": True, "detail": f"port {port} accepting connections",
            "latency_ms": ms, "extra": {}}


def check_adb_reverse(check):
    forward = check.get("forward", "")
    timeout = float(check.get("timeout", 15))
    started = time.monotonic()
    try:
        proc = subprocess.run([ADB_PATH, "reverse", "--list"],
                              capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        ms = int((time.monotonic() - started) * 1000)
        return {"ok": False,
                "detail": "adb not found — set adb_path in config.json",
                "latency_ms": ms, "extra": {}}
    except subprocess.TimeoutExpired:
        ms = int((time.monotonic() - started) * 1000)
        return {"ok": False, "detail": "adb did not answer (timed out)",
                "latency_ms": ms, "extra": {}}
    except OSError as exc:
        ms = int((time.monotonic() - started) * 1000)
        return {"ok": False, "detail": f"adb error: {exc}",
                "latency_ms": ms, "extra": {}}
    ms = int((time.monotonic() - started) * 1000)
    if forward and forward in proc.stdout:
        return {"ok": True, "detail": f"forward {forward} is set",
                "latency_ms": ms, "extra": {}}
    return {"ok": False, "detail": f"forward {forward} is missing",
            "latency_ms": ms, "extra": {}}


def check_health(check):
    """Authenticated /health probe. Reads the bearer token from the token
    FILE named in the config (path only, never a value). The token is held
    in memory for this one call and never logged. Returns the live session
    count in extra when the endpoint answers. Informational: a failure here
    never marks the entry down on its own."""
    url = check.get("url", "")
    token_file = check.get("token_file", "")
    timeout = float(check.get("timeout", DEFAULT_TIMEOUT))
    started = time.monotonic()
    try:
        token = Path(token_file).read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return {"ok": False,
                "detail": "live session count unavailable (token file not found)",
                "latency_ms": None, "extra": {}}
    if not token:
        return {"ok": False,
                "detail": "live session count unavailable (token file empty)",
                "latency_ms": None, "extra": {}}
    try:
        req = urllib.request.Request(url, method="GET")
        req.add_header("Authorization", "Bearer " + token)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        ms = int((time.monotonic() - started) * 1000)
        return {"ok": False,
                "detail": f"live session count unavailable (HTTP {exc.code})",
                "latency_ms": ms, "extra": {}}
    except urllib.error.URLError as exc:
        ms = int((time.monotonic() - started) * 1000)
        reason = getattr(exc, "reason", exc)
        if isinstance(reason, ConnectionRefusedError):
            return {"ok": False,
                    "detail": "live session count unavailable (bridge not running)",
                    "latency_ms": ms, "extra": {}}
        return {"ok": False,
                "detail": f"live session count unavailable ({reason})",
                "latency_ms": ms, "extra": {}}
    except Exception as exc:
        ms = int((time.monotonic() - started) * 1000)
        return {"ok": False,
                "detail": f"live session count unavailable ({exc})",
                "latency_ms": ms, "extra": {}}
    ms = int((time.monotonic() - started) * 1000)
    sessions = data.get("sessions") if isinstance(data, dict) else None
    limit = data.get("limit") if isinstance(data, dict) else None
    if isinstance(sessions, int):
        detail = f"{sessions} active session(s)"
        if isinstance(limit, int):
            detail += f" / limit {limit}"
        return {"ok": True, "detail": detail, "latency_ms": ms,
                "extra": {"sessions": sessions, "limit": limit}}
    return {"ok": True, "detail": "health answered (no session count)",
            "latency_ms": ms, "extra": {}}


def check_command(check):
    """Run a laptop command from the config and use its exit code.
    Exit 0 = up, anything else = down. The last non-empty line of the
    command's output becomes the detail shown on the page.
    Same trust model as restart commands: the command comes from
    config.json only, never from the browser. Use it for probes that need
    a local script (for example, asking ADB whether a phone service is up).
    The command runs on every status refresh, so keep it fast and give it
    a timeout."""
    command = check.get("command", "")
    timeout = float(check.get("timeout", 30))
    started = time.monotonic()
    if not command:
        return {"ok": False, "detail": "no command configured",
                "latency_ms": None, "extra": {}}
    try:
        proc = subprocess.run(command, shell=True, capture_output=True,
                              text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        ms = int((time.monotonic() - started) * 1000)
        return {"ok": False,
                "detail": f"probe timed out after {timeout:g} s",
                "latency_ms": ms, "extra": {}}
    except OSError as exc:
        ms = int((time.monotonic() - started) * 1000)
        return {"ok": False, "detail": f"probe could not run: {exc}",
                "latency_ms": ms, "extra": {}}
    ms = int((time.monotonic() - started) * 1000)
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    detail = ""
    for line in reversed(out.splitlines()):
        if line.strip():
            detail = line.strip()
            break
    if not detail:
        for line in reversed(err.splitlines()):
            if line.strip():
                detail = line.strip()
                break
    if proc.returncode == 0:
        return {"ok": True, "detail": detail or "probe exited 0",
                "latency_ms": ms, "extra": {}}
    return {"ok": False,
            "detail": detail or f"probe exited {proc.returncode}",
            "latency_ms": ms, "extra": {}}


CHECKERS = {"http": check_http, "tcp": check_tcp,
            "adb_reverse": check_adb_reverse, "health": check_health,
            "command": check_command}


def run_check(check):
    """Run one check spec. Unknown types and bad specs become a clear
    'unknown' result instead of an exception."""
    if not isinstance(check, dict) or not check.get("type"):
        return {"ok": False, "detail": "no check configured",
                "latency_ms": None, "extra": {}}
    checker = CHECKERS.get(check["type"])
    if checker is None:
        return {"ok": False,
                "detail": f"unknown check type '{check['type']}'",
                "latency_ms": None, "extra": {}}
    try:
        return checker(check)
    except Exception as exc:  # a bug in one checker must not kill the round
        log("warning", f"check {check.get('type')} raised: {exc}")
        return {"ok": False, "detail": f"check error: {exc}",
                "latency_ms": None, "extra": {}}


def check_entry(entry):
    """Check one entry. Returns the entry's status object for the page."""
    checked_at = time.strftime("%Y-%m-%d %H:%M:%S")
    if entry.get("planned"):
        return {"id": entry["id"], "name": entry["name"],
                "host": entry.get("host", ""), "local": entry.get("local", ""),
                "public_url": entry.get("public_url"),
                "share": entry.get("share"),
                "status": "planned",
                "detail": "Not deployed yet.",
                "latency_ms": None, "checked_at": checked_at,
                "clients": {"source": "configured",
                            "list": entry.get("clients", [])},
                "restart_label": entry.get("restart_label", "Restart"),
                # Round 3 §4.4: the public status payload never echoes
                # restart_commands — only whether a restart exists. The
                # commands themselves stay in config.json on the laptop.
                "restartable": bool(entry.get("restart_commands")),
                "restart_note": entry.get("restart_note", ""),
                "notes": entry.get("notes", ""),
                "extra_checks": []}
    primary = run_check(entry.get("check", {}))
    extra_results = []
    live_sessions = None
    live_limit = None
    degraded = False
    for extra in entry.get("extra_checks", []) or []:
        result = run_check(extra)
        if extra.get("type") == "health":
            live_sessions = result["extra"].get("sessions")
            live_limit = result["extra"].get("limit")
        extra_results.append({"label": extra.get("label", extra.get("type", "")),
                              "status": "up" if result["ok"] else "down",
                              "detail": result["detail"]})
        if extra.get("affects_status", True) and not result["ok"]:
            degraded = True
    if not entry.get("check"):
        status, detail = "unknown", "No check configured for this entry."
    elif primary["ok"] and not degraded:
        status, detail = "up", primary["detail"]
    elif primary["ok"] and degraded:
        status = "degraded"
        failed = [e["label"] for e in extra_results if e["status"] == "down"]
        detail = primary["detail"] + " — but down: " + ", ".join(failed)
    else:
        status, detail = "down", primary["detail"]
    clients = {"source": "configured", "list": entry.get("clients", [])}
    if live_sessions is not None:
        clients = {"source": "live", "sessions": live_sessions,
                   "limit": live_limit, "list": entry.get("clients", [])}
    return {"id": entry["id"], "name": entry["name"],
            "host": entry.get("host", ""), "local": entry.get("local", ""),
            "public_url": entry.get("public_url"),
            "share": entry.get("share"), "status": status,
            "detail": detail, "latency_ms": primary.get("latency_ms"),
            "checked_at": checked_at, "clients": clients,
            "restart_label": entry.get("restart_label", "Restart"),
            # Round 3 §4.4: restart_commands is NOT echoed here (see above).
            "restartable": bool(entry.get("restart_commands")),
            "restart_note": entry.get("restart_note", ""),
            "notes": entry.get("notes", ""),
            "extra_checks": extra_results}


def status_snapshot():
    """Run every enabled entry's checks (in parallel) and build the JSON."""
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(check_entry, ENTRIES))
    live = [r for r in results if r["status"] != "planned"]
    if any(r["status"] == "down" for r in live):
        overall = "down"
    elif any(r["status"] == "degraded" for r in live):
        overall = "degraded"
    elif any(r["status"] == "unknown" for r in live):
        overall = "unknown"
    else:
        overall = "all_up"
    return {"program": "KeepTheTunnelFlow",
            "overall": overall,
            "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "refresh_seconds": REFRESH_SECONDS,
            "config_warnings": CONFIG_WARNINGS,
            "entries": results}


# ---------------------------------------------------------------- restart
def run_restart(entry):
    """Run the entry's restart commands, in order, from the config only.
    Returns (http_status, payload dict)."""
    commands = entry.get("restart_commands", []) or []
    if not commands:
        return 400, {"ok": False,
                     "error": "No restart command configured for this entry. "
                              "See its restart note on the page."}
    steps = []
    for command in commands:
        log("info", f"restart {entry['id']}: running configured command")
        try:
            proc = subprocess.run(command, shell=True, capture_output=True,
                                  text=True, timeout=90)
            out = (proc.stdout or "") + (proc.stderr or "")
            steps.append({"command": command, "exit_code": proc.returncode,
                          "output": out.strip()[-2000:]})
            if proc.returncode != 0:
                log("warning", f"restart {entry['id']}: command exited "
                               f"{proc.returncode}")
                break
        except subprocess.TimeoutExpired:
            steps.append({"command": command, "exit_code": None,
                          "output": "timed out after 90 s"})
            log("warning", f"restart {entry['id']}: command timed out")
            break
        except OSError as exc:
            steps.append({"command": command, "exit_code": None,
                          "output": f"could not start: {exc}"})
            break
    ok = all(s["exit_code"] == 0 for s in steps) and bool(steps)
    return (200 if ok else 500), {"ok": ok, "steps": steps}


# ---------------------------------------------------------------- http api
class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):  # keep stdout for our own log lines only
        pass

    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self):
        """Bearer-token check (constant time). Never logs the token."""
        auth = self.headers.get("Authorization") or ""
        scheme, _, presented = auth.partition(" ")
        return (scheme.lower() == "bearer"
                and hmac.compare_digest(presented.strip(), AUTH_TOKEN))

    def _require_auth(self):
        """Send 401 unless authorized. Returns True if authorized."""
        if self._authorized():
            return True
        body = b'{"error":"unauthorized"}'
        self.send_response(401)
        self.send_header("WWW-Authenticate", "Bearer")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        return False

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            try:
                body = INDEX_PATH.read_bytes()
            except OSError:
                self.send_response(500)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(b"index.html is missing next to server.py")
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/status":
            self._send_json(200, status_snapshot())
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self):
        # Mutating endpoints only — GET / and GET /api/status stay public.
        if self.path.split("?", 1)[0].startswith("/api/restart"):
            if not self._require_auth():
                log("warning", "unauthorized restart attempt from "
                               f"{self.client_address[0]}")
                return
        parts = self.path.strip("/").split("/")
        if len(parts) == 3 and parts[0] == "api" and parts[1] == "restart":
            entry = find_entry(parts[2])
            if entry is None:
                self._send_json(404, {"ok": False, "error": "unknown entry"})
                return
            if entry.get("planned"):
                self._send_json(400, {"ok": False,
                                      "error": "This entry is planned, not "
                                               "deployed — nothing to restart."})
                return
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)  # body is ignored; commands come from config
            status, payload = run_restart(entry)
            self._send_json(status, payload)
            return
        self._send_json(404, {"error": "not found"})


def main():
    parser = argparse.ArgumentParser(description="KeepTheTunnelFlow — "
                                                 "MCP tunnels and ports, one page.")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    # Auth guard: fail closed. Refuse to start without a token rather than
    # silently running unauthenticated on 0.0.0.0. See AUTH.md.
    if not AUTH_TOKEN:
        print("ERROR: KEEPTHETUNNELFLOW_TOKEN is not set — refusing to start "
              "unauthenticated. Set the env var in the launcher before "
              "starting the server (see AUTH.md). Generate one with:\n"
              '  python -c "import secrets; print(secrets.token_urlsafe(32))"',
              file=sys.stderr)
        sys.exit(78)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    log("info", f"KeepTheTunnelFlow listening on http://{args.host}:{args.port} "
                f"({len(ENTRIES)} entries, {len(CONFIG_WARNINGS)} config warning(s))")
    print(f"Open http://{args.host}:{args.port} in a browser. "
          "Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("info", "KeepTheTunnelFlow stopped.")
        server.shutdown()


if __name__ == "__main__":
    main()
