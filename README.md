# KeepTheTunnelFlow

One page that shows whether every MCP tunnel and port is up or down. It
runs on the laptop, binds `0.0.0.0:8421` (see "Bind address" below — the
phone reaches it on home Wi-Fi), and never publishes anything.

> **What changed — Round 4 (Dec 7, 2026):** the Restart buttons now ask
> for the restart token on first use (inline masked password field,
> stored per-tab) and send it as a `Bearer` header — see "Restart
> buttons" and `AUTH.md`. The README previously said the page binds
> `127.0.0.1` only; that was stale — the code has always bound
> `0.0.0.0` (see "Bind address").

It is **not** Mission Control. Mission Control is the full panel (services,
projects library, logs, controls). This program does one job: tunnels and ports,
live status, and the exact command to restart each one.

> **What changed — Round 5 (Dec 7, 2026):** the "Run it" section below
> now leads with the `.ps1` launcher and the token setup (the old
> `.bat`-first wording sent the operator into an exit-78 fail-closed
> loop). `AUTH.md` is authoritative for the token, the ACL, the deploy
> sequence, the Drive zip replacement, and the token lifecycle.

> **What changed — Round 6 (Dec 7, 2026):** the legacy `.bat`
> launcher was **deleted** (Round 6 research §3). It loaded no token,
> so the server exited 78 under it, and documentation as the only
> control had already failed three times on this file — including the
> guardian README's watchdog example, which pointed `--start-command`
> at the `.bat` (fixed in the same change to the `.ps1` PowerShell
> invocation). Only the `.ps1` launcher remains. See `AUTH.md`
> "What changed — Round 6" for the still-pending laptop-side delete,
> Drive zip rebuild, and user message.

> **What changed — Round 7, Build 2 (Dec 7, 2026):** the launcher
> gained a `-NoPrompt` switch (guards all three `Read-Host` calls)
> for watchdog / scheduled-task launches, and the watchdog now
> restarts by fire-and-verify instead of waiting for a server that
> runs forever — see `AUTH.md` "What changed — Round 7" and the
> scheduled-task checklist below. Double-click with no flags is
> unchanged.

## Deploy plan (Round 7, Dec 7, 2026)

Session 1 of the five-session deploy programme. The full plan —
one-line rollback, 30-minute watch window, smoke → soak → promote
gates, pre–Session 1 prep checklist, session order, and the
dependency matrix — is in `AUTH.md`, "Round 7 — Session 1 deploy
plan", which is the central deploy doc. In short: **rollback** is
stop the server, restore `server.py` + `config.json` from the
pre-deploy backup (or the pinned Drive zip version), restart via
the `.ps1` launcher, re-run the curl triple expecting the
pre-deploy shape; **watch window** is 30 minutes with the operator
available; any smoke failure is rollback, not "give it five more
minutes". **No deploys on Dec 8.** Do not start Session 2
(MobileMCP) in the same sitting unless Session 1's triple is green
and the watch window has elapsed.

## Run it (on the laptop)

**Start it with the `.ps1` launcher — never with plain `python server.py`,
and never lead with the `.bat`.** The server refuses to start without
the bearer token (exit 78), and only the `.ps1` launcher loads the
token file. First-time setup, in order (full procedure in `AUTH.md`,
"Deploy sequence"):

1. **Token.** Generate one (`python -c "import secrets;
   print(secrets.token_urlsafe(32))"`), save it in the password manager
   first, then put it in the token file
   `$env:USERPROFILE\KeepTheTunnelFlow-Token.ps1` (one line:
   `$env:KEEPTHETUNNELFLOW_TOKEN = "<token>"`) and apply the ACL in
   `AUTH.md` (user-only ACL is the recommended default — no elevation
   needed anywhere).
2. **Start.** From a PowerShell terminal in this folder:

   ```powershell
   cd C:\Users\famil\Documents\Codex\keep-the-tunnel-flow
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start-keep-the-tunnel-flow.ps1
   ```

   Or double-click `start-keep-the-tunnel-flow.ps1`. It must print the
   listening line and stay running. If it exits 78, the token file is
   missing, unreadable (ACL/elevation), or empty — fix that, never
   bypass the guard.

Then open <http://127.0.0.1:8421> in a browser on the laptop, or
`http://<laptop-IP>:8421` from the phone on home Wi-Fi. Press Ctrl+C in the terminal to stop.
Python 3.12 is already on the laptop (installed for Open WebUI). No other
dependencies — the server uses only the Python standard library.

### Scheduled task (deploy step 6) — the checklist

The server task is a forever-server, so its settings must be set
explicitly, not left at defaults (full procedure in `AUTH.md`,
"Deploy sequence" step 6):

- **Action:** `powershell.exe -NoProfile -NonInteractive
  -ExecutionPolicy Bypass -File
  C:\Users\famil\Documents\Codex\keep-the-tunnel-flow\start-keep-the-tunnel-flow.ps1
  -NoPrompt` (the `-NoPrompt` switch stops the launcher hanging on
  `Read-Host` with no console; `-NonInteractive` is belt-and-braces).
- **ExecutionTimeLimit `PT0S`** — a task left at defaults is killed
  after 72 hours. **MultipleInstances `IgnoreNew`** — never
  `Parallel`, or two servers fight over port 8421.
- **"Run whether user is logged on or not"** (LogonType Password,
  per the Round 3 decision). **No short "stop after" limit.**
- While running, Last Run Result `0x41301` is expected (running,
  not an error). Stop the task from Task Scheduler and confirm the
  server actually stops — if it survives the stop, that is an open
  follow-up (explicit stop script), not something fixed here; see
  `AUTH.md` "What changed — Round 7".

**Do NOT start it with the `.bat`.** `start-keep-the-tunnel-flow.bat`
just runs `python server.py` with no token loading — it does not
dot-source the token file, so the server exits 78 and the page stays
down. The same applies to any scheduled task or watchdog: its action
must be the `.ps1` launcher, never the `.bat`. (The `.bat` launcher was
deleted Dec 7, 2026 — it loaded no token, so the server exited 78 under
it; use the `.ps1` only. The warning stays as belt-and-braces for any
old laptop copy of the `.bat`.)

The page refreshes itself every 30 seconds. The Refresh button checks now.

## What it shows

One card per entry in `config.json`:

- **Status** — UP / DOWN / DEGRADED / UNKNOWN / PLANNED, with a one-line detail
  and how long the check took.
- **Host & clients** — the machine and local address it runs on, and who uses it.
  Clients are marked **LIVE** when the number comes from a real check
  (the bridge `/health` session count) or **CONFIGURED** when it is the known
  list from `config.json` (the service does not report its clients live).
- **Public URL and zrok share name** (when there is one), or "local only".
- **Restart** — a button that runs the entry's restart command(s) from
  `config.json` (the page no longer prints the commands — see `AUTH.md`).
  Phone-side services (Alexa MCP) show the instruction instead: tap the
  widget on the phone.

## How each entry is checked

| Entry | Check | UP means |
|---|---|---|
| Alexa MCP | GET `https://my-service.shares.zrok.io/mcp`, no token | HTTP **401** (401 = tunnel up + server up + auth working) |
| Phone-control bridge | Same public `/mcp` probe, expect 401; plus local TCP `:8081` and authenticated `/health` for the live session count | HTTP 401 and the local port answers |
| MobileMCP hub | TCP connect to `127.0.0.1:17692`, plus `adb reverse --list` contains `tcp:17692` | Port answers and the forward is set |
| Shizuku (Shizako) | `command` check — runs `check-shizuku.ps1` via ADB: device connected, Shizako process alive (`pidof`), Shizuku service in `dumpsys` | All three pass (best-effort — see below) |
| Ollama | GET `http://127.0.0.1:11434/api/tags` | HTTP 200 (model count shown) |
| Open WebUI | GET `http://localhost:8080/health` | HTTP 200 |
| Laptop-control bridge | Same shape as the phone bridge (`:8082`, share `laptop-control`) | PLANNED — not deployed yet, shown grey, not counted in the overall status |

Error wording tells you *what* failed, not just that it failed:

- **not running (connection refused)** — the service is down on that machine.
- **no response (timed out)** — it did not answer in time (slow, or the phone is asleep).
- **no network (DNS failed)** — the laptop cannot reach the internet / the name.
- **HTTP 502 / 503** — the tunnel answers but the service behind it does not.

A single failed probe marks the card DOWN — this is a simple board, not a
flapping detector. If a card flips on one slow probe, press Refresh.

## Restart buttons

A restart button runs **only** the commands listed for that entry in
`config.json`. It never runs anything typed into the browser. The page no
longer shows the commands themselves (they stay in `config.json` on the
laptop — see `AUTH.md`, "Status payload audit"). Long-running services
are started detached (with `start`), so the button returns instead of
hanging. Output (truncated) shows under the button.

**Restarts need the token (see `AUTH.md`).** The first time you click
Restart in a tab, the page asks for the restart token in a masked
password field and keeps it in that tab only (`sessionStorage` — closing
the tab forgets it). Every restart is sent with an `Authorization:
Bearer` header. If the token is rejected (e.g. it was rotated), the page
clears it and asks again once. A "Forget restart token" button sits in
the toolbar next to Refresh. Without the token, restarts return 401 —
that is the guard working, not a bug.

- Phone-control bridge: Stop-Phone-Control.cmd, then Start-Phone-Control.cmd.
  If the share fails to verify after a restart, a stale zrok hold is the
  usual cause — the card's note tells you the fix (`zrok2 delete share <token>`).
- MobileMCP hub: the button restores the ADB reverse forward
  (`adb reverse tcp:17692 tcp:17692`), the usual failure. The hub launcher is
  in the card's note.
- Shizuku: the button runs `start-shizuku.ps1` — it tries the start
  broadcast, then opens the Shizako app on the phone so you can tap
  "Start service". See "Shizuku — the honest limitation" below; this is
  "open + attempt", not a 1-click start.
- Ollama: starts `ollama serve` (detached) if it is not running.
- Alexa MCP and Open WebUI: no button — the card shows what to do instead.

## Shizuku — the honest limitation

Shizuku (Shizako fork, `com.churan.shizako`) is the ADB service Termux/rish
uses on the phone. It is on this page because when it is down, the phone
shell is down too.

**A true 1-click Shizuku start from the laptop is not reliably possible:**

- The Shizuku start broadcast does not work on the Shizako fork. The button
  tries it anyway (cheap, and it costs nothing if it ever works), but expect
  it to do nothing.
- If the pairing is stale, the phone needs the 6-digit pairing code from
  the phone screen. No script can read it. Re-pair from Developer options
  > Wireless debugging first, then run the button again.
- Even with a fresh pairing, starting the service still needs a tap on
  "Start service" inside the Shizako app. That is what the button does for
  you: it opens the app on the phone. The tap itself is yours.

**The status probe is best-effort until tested on the laptop.** It runs
`check-shizuku.ps1` from the laptop over ADB: it needs a connected ADB
device, then checks the Shizako app process is alive (`pidof`) and a Shizuku
service shows in `dumpsys`. A "down" result can also mean ADB is unreachable,
the phone is asleep, or the pairing is stale — not necessarily that Shizuku
itself is broken. If the card looks wrong, run `check-shizuku.ps1` by hand in
PowerShell and read its one-line message.

## How to add a tunnel or port

Edit `config.json` and restart the server. Copy an existing entry and change:

```json
{
  "id": "my-service",
  "name": "My service",
  "host": "Laptop — Acer",
  "local": "127.0.0.1:1234",
  "public_url": "https://my-service.shares.zrok.io",
  "share": "public:my-service",
  "check": {"type": "http", "url": "https://my-service.shares.zrok.io/mcp",
            "expect_status": 401, "timeout": 10},
  "extra_checks": [],
  "clients": [{"name": "Muse", "note": "uses it via connector X"}],
  "restart_label": "Restart",
  "restart_commands": ["C:\\path\\to\\start-my-service.cmd"],
  "restart_note": "",
  "notes": ""
}
```

Check types: `http` (url + expect_status), `tcp` (host + port),
`adb_reverse` (forward, e.g. `tcp:17692`), `health` (url + token_file — an
authenticated `/health` probe that reports the live session count), and
`command` (command + timeout — runs a laptop command from this config only,
exit 0 = up; the last line of its output is the detail shown on the page).
A bad entry never kills the server: it is skipped with a warning in the log
and a banner on the page. Set `"enabled": false` to hide an entry, or
`"planned": true` to show it grey as not-deployed-yet.

## Secrets — read this

- **No secret ever goes in `config.json`.** Token *files* are referenced by
  path only (`health.token_file`). The server reads the file at the moment it
  needs an authenticated `/health` probe, holds the value in memory for that
  one call, and never logs it, never shows it in the UI, and never writes it
  to disk.
- The log file is `keep-the-tunnel-flow.log` in this folder (rotated at 1 MB).
  It never contains a token.
- **Bind address — the actual one is `0.0.0.0`, not `127.0.0.1`.** The
  server binds the host in `config.json`, which is `"host": "0.0.0.0"`
  (see also the `server.py` docstring), so the page is reachable from
  any device on home Wi-Fi at `http://<laptop-IP>:8421` — that is the
  whole point: the phone is the remote control. An earlier version of
  this README said "binds `127.0.0.1` only, do not bind `0.0.0.0`" —
  that was stale and wrong; `127.0.0.1` would make the page unreachable
  from the phone. The `0.0.0.0` bind is safe here only because of the
  bearer-token guard on `POST /api/restart` (see `AUTH.md`) and the
  LAN-only rule below: the token, not the bind address, is what keeps
  Wi-Fi neighbours from triggering restarts. **Never port-forward 8421;
  LAN only.**
- **Ollama (`:11434`) is never shared.** The config has no public URL for it
  on purpose. Do not add one.

## Files

- `server.py` — the server (Python stdlib only).
- `index.html` — the page.
- `config.json` — the tunnels/ports (edit this to add one).
- `check-shizuku.ps1` — best-effort Shizuku status probe (via ADB).
- `start-shizuku.ps1` — "open + attempt" Shizuku start (broadcast, then
  opens the Shizako app on the phone for the "Start service" tap).
- `start-keep-the-tunnel-flow.ps1` — the launcher. **Use the `.ps1`
  only** — it dot-sources the token file and pre-flight-checks
  the token. The legacy `.bat` launcher was deleted Dec 7 — it loaded no token, so the server exited 78 under it; use the `.ps1` only.
- `keep-the-tunnel-flow.log` — created on first run.

## What it does NOT do

- It does not replace Mission Control (no projects library, no logs tail,
  no service supervision, no history).
- It does not create tunnels or shares, and it does not touch the Alexa
  share, the phone-control share, or any token.
- It does not monitor from outside the laptop — if the laptop is off, this
  page is off too. (That is what UptimeRobot is for, per the fail-proof
  report §8.3.)
- It does not wake the phone. If the phone is asleep, the Alexa card shows
  DOWN until the phone wakes.

## Copyright

Copyright © 2026 Josue Ivan Sanchez. All rights reserved.
