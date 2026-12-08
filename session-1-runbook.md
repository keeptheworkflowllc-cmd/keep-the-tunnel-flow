# Session 1 runbook — KeepTheTunnelFlow auth deploy (Dec 9)

**Source:** Round 11 research §4, consolidated from AUTH.md deploy
sequence steps 0–7 + "Round 10 step detail" (K1–K8) + the Session 1
double-click regression (K7) with the Round 11 corrected step 4/5
criteria (§2.2) + the Round 7 Session 1 plan (watch window, rollback,
programme order). One list, top to bottom. Commands are quoted from
AUTH.md; only the step 4/5 criteria and the baseline-triple
expectation are new in Round 11.

**Timing:** steps 0–6 active work 45–75 min; regression A–D ~15 min
(mostly step 2's 30 s wait + step 11's watchdog cycle); watch window
30 min passive (operator available, not staring). **Total elapsed
~90–120 min.**

**Abort criterion:** any smoke failure (steps 3, 4, 5, or 6
verification) → **rollback immediately** — the criteria are decided
before the deploy, not during the incident. One restore attempt; if
the triple is not green after it, stop for the session. A
regression-step failure is a **finding to record**, aborting only on
step 4 (server does not stop on Ctrl-C) or steps 8/9 (`-NoPrompt`
hang or prompt) — those are the SHIP-blockers (Round 10 §3.4). Any
other regression failure is recorded in the session note and does
not block SHIP.

**Do not deploy on Dec 8** (the GitLab / I-9 deadline day). Deploy
after the deadlines; token *generation* into the password manager is
the only safe pre–Dec 8 prep.

---

## Pre-start — decisions and confirmations (before the session, or first thing in it)

**P1. Token exists.** Generated once
(`python -c "import secrets; print(secrets.token_urlsafe(32))"`),
saved in the password manager first, then placed in
`$env:USERPROFILE\KeepTheTunnelFlow-Token.ps1` with the user-only
ACL. (Pre–Dec 8 prep allowed.) **Pass / done when:** password-manager
entry re-opens; bare `icacls` listing shows only the intended
principals, no `(I)` markers. **Do not start the session without
this — every later step needs it.**

**P2. Drive zip pinned + updated.** Current zip version pinned "Keep
forever" (Manage versions); the updated zip (Round 11 state: `.bat`
absent, `.ps1` present, stop script included, AUTH.md with K1–K8
including the K7 step 4/5 corrections, `session-1-runbook.md`
itself — built from the 10-file allowlist in AUTH.md, Round 12 §3.5)
uploaded via Manage versions under the same file ID/link. **Pass /
done when:** new version marked Current; file ID unchanged.

**P3. Pre-deploy baseline triple recorded.** Before the deploy, run
the K4 curl triple once against the current (pre-auth) server and
record the five codes in the session note. **Expected: 200 / 200 /
400 / 400 / 400** — the pre-auth server has no token check, so all
three POSTs to the planned `laptop-control` entry return 400.
(Deduced from the handler logic + K4 expectations; record the
actuals — if they differ, the actuals are the baseline, not the
expectation.) That record **is** the rollback target. **Pass / done
when:** five codes recorded in the session note.

**C1. Phone on home Wi-Fi, ADB connected.** (Round 12, §3.1 — new,
not stated in earlier versions.) `adb devices` from the laptop shows
the phone. Needed because step 5's pass criterion (`adb reverse
--list` showing `tcp:17692`) cannot be evaluated without an ADB
connection, and no Session 1 step establishes one. If the phone is
not listed, reconnect with the current wireless-debugging port from
Developer options (the port changes after reboot — read the fresh
value, do not assume it). **Pass / done when:** the phone is listed
as a device before step 5.

**C2. Windows account password known.** (Round 12, §3.1 — new, not
stated in earlier versions.) The real account password (not a PIN).
Step 6 registers the task with LogonType Password; `0x8007052E`
after a password change means re-entering the stored password.
**Pass / done when:** the password is known and at hand before
step 6.

---

## Steps 0–7 — deploy

**0. Prep.** `python --version` (expect 3.12.x). Back up the laptop
folder (K5: `Copy-Item -Recurse` + completeness check +
`server.py`/`config.json` present). `config.json` hash comparison
(F4: live vs temp-extracted new zip — differing hashes mean laptop
edits; preserve the laptop version in the backup first). **Pass:**
backup folder exists, file counts equal, both files present, hash
comparison recorded. **Fail:** missing Python → stop, do not install
unasked.

**1. Token.** (If P1 not done) Generate + save in password manager.
**Pass:** password-manager entry re-opens.

**2. Token file + ACL.** (If P1 not done) Create the token file;
apply the user-only ACL. **Pass:** bare `icacls` shows only intended
principals, no `(I)` markers. **Fail:** wrong ACL →
`icacls <file> /reset`, redo. File in the wrong place → move it,
re-apply ACL (ACLs do not reliably survive a move across volumes).

**3. Manual start.** Start via the **`.ps1` launcher from a
terminal** (elevated only if using the Admin-only ACL) — never via
the scheduled task first. **Pass:** listening line prints; server
stays running; no exit 78. **Fail:** exit 78 → token file
missing/unreadable (ACL/elevation) or empty. Check the launcher's
pre-flight message. Never bypass the guard.

**4. Curl triple.** K4 commands (dot-source the token file first,
then `curl.exe` in order). Expected: **200 / 200 / 401 / 401 / 400**.
Plus status-payload check: 7 entries, no `restart_commands` key, 4
restartable. **Pass:** all five codes match, in order. **Fail:**
right token still 401 → launcher token and tested token differ
(typo, trailing whitespace/newline from pasting, or server started
before the env var was set). Re-paste carefully, restart server,
retest. Never type the literal token into a curl header. Any other
code → read `keep-the-tunnel-flow.log`.

**5. Page.** Download the updated zip (same Drive link). **Before
extracting**, browse its contents (K8: `ZipFile` listing or File
Explorer) — pass: `.ps1` present, **no `.bat` entry**. Extract over
the laptop folder. **Delete the laptop `.bat` if still present**
(extraction does not remove it). Restart the server. Open the page
from the laptop browser, then from the phone on Wi-Fi. First restart:
**`mobilemcp-hub`** (Restore forward) — pass = 2xx **plus**
`adb reverse --list` still showing `tcp:17692` for the phone serial.
Second restart: **`phone-control`** — pass = bridge stops and comes
back (public `/mcp` answers again). **Pass:** page renders; first
Restart prompts (inline masked password field); restarts succeed with
the right token; 401 path clears and re-prompts once, never loops.
**Fail:** page 401 on every restart → stale token in
`sessionStorage` ("Forget restart token", re-enter) or server
restarted with a different token. Page unreachable → server down;
back to step 3. Do NOT use `ollama` Start as the first restart
(second `ollama serve` fails port-in-use).

**6. Scheduled task.** Register task **`KeepTheTunnelFlow`** (K1:
both triggers — AtStartup delay PT90S + AtLogOn; LogonType
**Password**; ExecutionTimeLimit `PT0S`; MultipleInstances
`IgnoreNew`; `-RunOnlyIfNetworkAvailable`; action = the `.ps1`
launcher with `-NoPrompt`, never the `.bat`). Verify all five
settings (LogonType, ExecutionTimeLimit `00:00:00`,
MultipleInstances, `RunOnlyIfNetworkAvailable` True, triggers).
Manual `Start-ScheduledTask` → server up within ~2 min (curl triple
green). **Task-stop tree-kill check (K2):** `Stop-ScheduledTask` →
10 s wait → `Get-NetTCPConnection -State Listen -LocalPort 8421` —
pass: no output (port quiet within 10 s); if it survives, the
tree-kill follow-up (`taskkill /F /T /PID`) and record
`stop-keep-the-tunnel-flow.ps1` as the follow-up artifact. **One
real restart from the phone** (the actual use case). **Pass:**
task-started server answers `GET /api/status` 200; phone restart
works end-to-end; port quiet within 10 s of the task stop. While
running, Last Run Result `0x41301` is expected (running, not an
error). **Fail:** task runs but server exits 78 →
elevation/ACL mismatch. Task never starts → check "run as" account
and "Log on as a batch job" right. Server dies ~72 h after boot →
ExecutionTimeLimit was left at default; set `PT0S`. `0x8007052E`
after a password change → re-enter the stored password (real account
password, not a PIN).

**7. Regression A–D (K7, 11 steps).** Run the checklist below, in
order, with the Drive-zip copy. **Pass:** all 11 steps pass (steps
4/5 carry the Round 11 corrected criteria). **Fail:** see the
per-step failure column below.

---

## Regression A — double-click, no flags (the user path)

**1.** Double-click `start-keep-the-tunnel-flow.ps1` in File
Explorer. **Pass:** a console window opens and stays open. *Fail:*
no console, or it closes immediately → launcher crashing (Python
missing → exit 1; token problem → exit 78). Re-run from a terminal
so the output stays visible.

**2.** Confirm the listening line appears and the server stays
running (do not close the window). **Pass:** listening line present,
server still up after 30 s.

**3.** Browser: `GET /` → 200, `GET /api/status` → 200;
`POST /api/restart/laptop-control` with no token → 401, wrong token
→ 401, right token → 400 — using the K4 dot-source commands.
**Pass:** all five codes in order. *Fail:* wrong codes → auth not
working as deployed (see step 4's failure column in the deploy
table).

**4.** Press **Ctrl-C once** in the console. **Pass (corrected,
Round 11 §2.2):** the server stops within ~5 s (`python.exe` gone,
port 8421 quiet) **and the console window closes** (PowerShell's
pipeline stops on Ctrl-C, so the trailing `Read-Host` does not run).
**Also acceptable, record which happened:** the trailing
`Server stopped. Press Enter to close` prompt appears instead —
press Enter, the window closes. Either outcome is a pass **if and
only if** the server stopped; the prompt appearing or not is
cosmetic, the server stopping is not. **Fail (SHIP-blocker):** the
server does not stop within 5 s → recovery ladder below. Do not mash
Ctrl-C — one press, wait 5 s, observe. Do **not** prefer a safer
alternative to Ctrl-C: it is the documented stop path (`server.py`
prints "Press Ctrl+C to stop"), and replacing it would leave that
path unproven.

**5.** From a **second** PowerShell console (the first window has
closed): `Get-Process python` returns nothing (or only unrelated
Python processes), and `Get-NetTCPConnection -State Listen
-LocalPort 8421` returns nothing. **Pass:** no server `python.exe`
remains, port 8421 quiet. *Fail:* a `python.exe` still listening on
8421 → orphan class — K2 tree-kill commands /
`stop-keep-the-tunnel-flow.ps1`, record it.

**Ctrl-C recovery ladder (Round 11 §2.3) — only if step 4 fails
(server keeps running after 5 s):**
1. **Ctrl+Break** — `SIGBREAK` is left at its default handler in
   Python, so the console `CTRL_BREAK_EVENT` runs the default
   handler, which calls `ExitProcess` — it works even when the main
   thread is blocked, and is the "always works" kill.
2. If still running, **close the console window** —
   `CTRL_CLOSE_EVENT` terminates the process within ~5 s (no clean
   shutdown, no shutdown log line — that is expected, not a failure).
3. From a second console, the **K2 tree-kill** /
   `stop-keep-the-tunnel-flow.ps1`.
Record the exact behaviour — this is a finding, not a reason to
bypass the guard.

## Regression B — error paths, double-click (no flags)

**6.** Temporarily rename the token file → double-click → ERROR
naming `KEEPTHETUNNELFLOW_TOKEN`, prompt appears, Enter closes, no
hang. Restore the token file. **Pass:** error names the variable
(never its value), prompt appears, Enter closes, exit 78. *Fail:*
no ERROR / hang → the `-NoPrompt` guard is not the path taken —
**stop, do not proceed**; the guard is the mitigation for the Task
Scheduler hang.

**7.** (Optional) Repeat with `python` off PATH to see the exit-1
path prompt — restore PATH after. **Pass:** exit-1 message +
prompt, Enter closes.

## Regression C — `-NoPrompt` path (scheduled task / watchdog)

**8.** Run the exact task action from an elevated/non-interactive
context: `powershell.exe -NoProfile -NonInteractive
-ExecutionPolicy Bypass -File
C:\Users\famil\Documents\Codex\keep-the-tunnel-flow\start-keep-the-tunnel-flow.ps1
-NoPrompt`. **Pass:** the page answers within seconds and **no**
console prompt appears. *Fail:* prompt appears under `-NoPrompt` →
**stop the session**; the guard is verified in the VM (pwsh 7.7) but
the 5.1 Task Scheduler path is exactly what the VM cannot prove.

**9.** With the token file renamed, run the same command: it must
exit **78 promptly** (seconds, not 60 s) with no orphaned
`powershell.exe` left behind (`Get-Process powershell`
before/after). **Pass:** exit 78 in seconds, no orphan. *Fail:*
slow exit 78 or orphan → same stop-the-session as step 8.

**10.** Stop the server task from Task Scheduler and confirm the
port actually goes quiet — K2 commands. **Pass:** port quiet within
10 s; if it survives, the K2 tree-kill follow-up applies.

## Regression D — watchdog end-to-end (after C passes)

**11.** Trigger the watchdog restart once; confirm exit 0 with
"server restarted, page up" and no spurious "start command failed".
**Pass:** exit 0, page up, next 5-min cycle starts nothing new.
*Fail:* exit 1 with the page actually up → old timeout semantics
(the Round 7 fire-and-verify fix is not on the laptop copy) — do not
re-run blindly; check the laptop copy has the rewrite (compare
against the VM file by hash).

**F11 note (no interaction in Session 1):** the regression runs
before guardian wiring, so no guardian artifacts exist yet. If the
regression is re-run **after** wiring, expect one difference: the
guardian thread starts with the server (a fresh
`guardian_heartbeat.json` appears, a `GUARDIAN_START` row lands in
`guardian.jsonl`) — correct behaviour, not a regression failure.

---

## Watch window + SHIP (30 min, passive)

After the smoke gate passes (steps 3–6 green + regression A–D
green): the operator stays available with the server window visible
for **30 minutes**. Watch for: no crash, no repeated 401s from the
page itself, the page still loads at the end, the phone restart path
still works. **Ends with SHIP** if the window passes clean;
**triggers rollback** on any smoke-gate failure, a server crash, or
repeated unexplained 401s. Do not start Session 2 during the window.
The reboot-cycle evidence for deploy step 7 is collected in Session 3
(Round 10, K6) — it is not a Session 1 blocker.

---

## Rollback (read before starting)

> Stop the server/task, restore `server.py` + `config.json` from the
> pre-deploy backup (or re-download the pinned Drive zip version),
> restart via the `.ps1` launcher, re-run the K4 curl triple
> expecting the **recorded pre-deploy baseline** from P3 (expected
> 200/200/400/400/400).

**If the triple is not green within one restore attempt, stop for
the session** — do not stack a second fix on a rolled-back server
(that destroys failure attribution for Session 2). Rollback time:
5–15 min (a download is 2–5 min of that). State left: the pre-auth
page — restarts work as before, without token enforcement. That is
the old risk, not a broken system. Do not proceed to Session 2 until
the triple is green in one state or the other. **Note:** a rollback
to the pinned Drive version restores the `.bat` — acceptable, but
re-delete it after any rollback (Round 8 §5.1 step 1). After Session
1 SHIP, move the pin to the new version (K8: Manage versions → ⋮ on
the **new** version → **Keep forever**; remove "Keep forever" from
the old `.bat` version or delete it).
