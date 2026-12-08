# KeepTheTunnelFlow — bearer-token auth guard

Added Dec 7, 2026 (Round 2 research, §2.4). ~20 lines of stdlib, no new
dependencies.

## What changed — Round 3 (Dec 7, 2026; research §4)

1. **Token file split (§4.2):** the token now lives in its own small file
   outside this folder (`$env:USERPROFILE\KeepTheTunnelFlow-Token.ps1`),
   locked down by ACL. The launcher
   (`start-keep-the-tunnel-flow.ps1`) dot-sources that file and contains no
   secret itself. The env-var-in-launcher remains the acceptable
   first-deploy fallback. See "How to set the token" below. (Round 5
   correction: the **user-only ACL is the recommended default** — no
   elevation anywhere. The earlier Admin-only ACL with a `SYSTEM:(R)`
   grant and `/setowner Administrators` is superseded; see the corrected
   sequences below.)
2. **Status payload audit (§4.4):** `GET /api/status` no longer echoes
   `restart_commands`. Each entry now carries a `restartable` boolean
   instead, and `index.html` uses it to show the Restart button. The
   commands themselves stay in `config.json` on the laptop. See "Status
   payload audit" below.
3. **Deploy order, LAN-only and rotation rules (§4.5–§4.6):** documented
   below — token → launcher → manual verify → page → task — plus "never
   port-forward 8421; LAN only", the rotate-on-suspected-leak procedure,
   and the no-TLS decision for this deployment.
4. **Launcher pre-flight check (§4.1):** the launcher now checks the env
   var is non-empty before starting Python and exits 78 with a message
   naming the variable (never its value) if it is missing.

Still to do (not in this build): nothing on the auth side — the page
change below is now implemented (Round 4). What remains is the laptop
deploy itself (deploy order, step 6) and, separately, wiring the
guardian into `server.py` when that build deploys (see "Deploy-order
coupling" below — the guardian is NOT wired in yet).

## What changed — Round 5 (Dec 7, 2026; research §4)

1. **Corrected icacls sequence:** dropped the unnecessary `SYSTEM:(R)`
   grant and `/setowner Administrators`; quoted `"$tokenFile"` paths
   everywhere; user-only ACL is now the recommended default (no
   elevation anywhere, removes three exit-78 failure modes); Admin-only
   ACL kept as the maximum-isolation variant. Re-grant note for later
   edits under a read-only `(R)` ACL.
2. **Deploy sequence fully specified:** steps 0–7 (prep → token →
   token file + ACL → manual start → curl triple → page → scheduled
   task → soak), each with verification and rollback, plus
   whole-deploy rollback via the pinned Drive version.
3. **Drive zip replacement documented:** Manage versions → Upload new
   version keeps the same file ID/link; delete-then-upload and
   same-name New → File upload are not deterministic.
4. **Token lifecycle documented:** generate (256-bit
   `secrets.token_urlsafe(32)`), store (password manager first, token
   file second, nowhere else), rotate (2-minute job, old token dies on
   server restart, page re-prompts once), deleted-token-file recovery,
   watchdog exit-78 note.
5. **Auth-then-guardian sequencing:** auth first, settle through one
   reboot cycle, guardian as its own later edit with its own
   verification round (re-run the curl triple + one real phone
   restart); checklist for the guardian edit.
6. **Doc gaps fixed in the same round:** `codex-deploy-prompt.md`
   (predated the auth guard) and the README "Run it" section (led with
   the `.bat`) — both now lead with the `.ps1` launcher + token file;
   `AUTH.md` is authoritative for this deploy.

## What changed — Round 6 (Dec 7, 2026; research §3)

1. **The legacy `.bat` launcher was deleted.** `start-keep-the-tunnel-flow.bat`
   (286 bytes) loaded no token — it just ran `python server.py` — so the
   server exited 78 under it. Documentation as the only control had
   already failed three times on this exact file (two docs that led with
   the `.bat`, the guardian README's watchdog example still pointing at
   it, and a Dec 7 chat message telling the user to double-click it), so
   the file itself was removed rather than warned about again. The file
   **no longer ships** in this folder or in the zip. Deleting it breaks
   nothing functionally: nothing in the folder imported or invoked it
   (verified by folder-wide grep — `server.py`, `config.json`,
   `index.html`, `check-shizuku.ps1`, `start-shizuku.ps1` are all clean),
   no scheduled task exists yet, and the only live reference was the
   guardian README example. The `.ps1` launcher is equally
   double-clickable, so the `.bat`'s only unique property is gone too.
2. **Guardian README fixed in the same change.** Its "External watchdog"
   example (`--start-command`) now points at the `.ps1` via
   `powershell.exe -NoProfile -ExecutionPolicy Bypass -File
   C:\Users\famil\Documents\Codex\keep-the-tunnel-flow\start-keep-the-tunnel-flow.ps1`.
   (Not fixed here, later-round item: the `.ps1` runs in the foreground
   with a trailing `Read-Host`, so the watchdog's
   `subprocess.run(timeout=60)` will always hit its timeout on a
   successful start.)
3. **Docs trimmed in the same change.** README "Files" line drops the
   `.bat`; `codex-deploy-prompt.md` drops it from the zip-contents list
   and trims the "do NOT use the `.bat`" lines to one line. The "never
   the `.bat`" warnings elsewhere in this file are kept as belt-and-braces
   for anyone with an old laptop copy — they now refer to a file that no
   longer ships.

### Pending — laptop-side `.bat` removal and zip rebuild (NOT done in the VM; item 1 done, kept for the record)

Two steps are still open and happen at deploy time (KTTF auth
session, after Dec 8). They are recorded here so they are not lost.
**Order (Round 8, F1): message first.** The user message is listed
first because it was the first pre-step in sequence — and it is
already sent (see item 1), so Session 1 step 0 is now a verification,
not a send.

1. **Fresh chat message to the user — DONE, sent Dec 7.** A Dec 7, 00:44 assistant message told the user to
   "double-click start-keep-the-tunnel-flow.bat". That instruction is
   superseded: the `.bat` is gone, double-click
   `start-keep-the-tunnel-flow.ps1` instead, and delete the laptop copy
   of the `.bat`. The correction was sent to the user Dec 7 (do NOT
   double-click the `.bat`, use the `.ps1` launcher only, delete the
   laptop copy of the `.bat`) — it is no longer a pending user-facing
   step. Kept here for the record only.
2. **Laptop-side delete (required — extraction does not remove it).**
   The Drive zip currently contains the `.bat`, and re-downloading and
   extracting it will not delete the laptop copy already in
   `C:\Users\famil\Documents\Codex\keep-the-tunnel-flow`. After
   re-downloading and extracting, explicitly delete it in PowerShell:
   `Remove-Item "C:\Users\famil\Documents\Codex\keep-the-tunnel-flow\start-keep-the-tunnel-flow.bat"`,
   then confirm `Test-Path` on that path returns `False`. When the
   scheduled task is created (deploy step 6), point its action at the
   `.ps1` launcher and verify no task references the `.bat`
   (`schtasks /query /fo LIST /v` filtered for the filename).
3. **Drive zip rebuild (required — the current zip still contains the
   `.bat`).** Rebuild the zip from this folder (now without the `.bat`)
   and upload via Drive web UI → right-click the existing zip → File
   information → Manage versions → Upload new version. Same file
   ID/link; verify by opening the old link in a private window. Do
   NOT delete-then-upload. Note: a rollback to the pinned Drive version
   (deploy step 0) restores the `.bat` — acceptable, rollback is
   deliberate, and the docs still warn — but worth knowing.

   **Zip verification before extracting (Round 10, K8):** after
   downloading the new zip, (1) in Drive: right-click the zip →
   File information → Manage versions → confirm the new version is
   marked **Current** and the file ID is unchanged (same link — the
   ID is embedded in the `/file/d/<id>/view` URL); (2) before
   extracting, browse the zip contents without extracting
   (PowerShell: `Add-Type -AssemblyName
   System.IO.Compression.FileSystem; $zip =
   [System.IO.Compression.ZipFile]::OpenRead('C:\Users\famil\Downloads\KeepTheTunnelFlow.zip');
   $zip.Entries | Select-Object -ExpandProperty FullName; $zip.Dispose()`
   — or double-click the zip in File Explorer to browse it);
   **PASS: `start-keep-the-tunnel-flow.ps1` is listed; NO `.bat`
   entry exists.** Only then extract over the laptop folder.

   **Zip allowlist + build commands (Round 12, §3.5).** There was no
   zip build command and no file list for the KTTF zip anywhere
   (E8 dry-ran the guardian and Gmail allowlist zips only). Build
   the zip from exactly these 10 files — derived from
   `config.json`'s referenced scripts + the deploy docs. Do NOT
   `zip -r` the whole folder: it currently contains `__pycache__/`
   and `keep-the-tunnel-flow.log`, which must not ship.

   | # | File | Why it ships |
   |---|---|---|
   | 1 | `server.py` | The server |
   | 2 | `config.json` | Entries + restart commands |
   | 3 | `index.html` | The page |
   | 4 | `start-keep-the-tunnel-flow.ps1` | The launcher |
   | 5 | `stop-keep-the-tunnel-flow.ps1` | K2 follow-up stop script |
   | 6 | `check-shizuku.ps1` | Referenced by `config.json` shizuku check command |
   | 7 | `start-shizuku.ps1` | Referenced by `config.json` shizuku restart command |
   | 8 | `AUTH.md` | Deploy sequence + K1–K8 step detail (Round 11 state, incl. K7 step 4/5 corrections) |
   | 9 | `README.md` | Folder readme |
   | 10 | `session-1-runbook.md` | Session 1 procedure (Round 11) |

   **Exclude:** `__pycache__/` (bytecode, regenerates),
   `keep-the-tunnel-flow.log` (runtime log; may contain restart
   command lines), `codex-deploy-prompt.md` (stale — predates the
   auth guard, Round 5), any `.bat` (none present, but the check
   stays). **No secrets in the zip:** the token lives in
   `$env:USERPROFILE\KeepTheTunnelFlow-Token.ps1`, which is not in
   this folder; `config.json` references token *files* by path only
   and contains no secret values. The zip still must never be shared
   publicly — the Drive link is anyone-with-the-link reader, and
   `config.json` contains real tunnel URLs and laptop paths by
   design (local program, not the public site).

   ```bash
   # VM (build location — delete after upload):
   cd ~/workspace/keep-the-tunnel-flow
   zip -r /tmp/keep-the-tunnel-flow.zip server.py config.json index.html \
     start-keep-the-tunnel-flow.ps1 stop-keep-the-tunnel-flow.ps1 \
     check-shizuku.ps1 start-shizuku.ps1 AUTH.md README.md session-1-runbook.md
   unzip -l /tmp/keep-the-tunnel-flow.zip   # expect exactly the 10 files above
   ```

   ```powershell
   # Laptop (only if rebuilding there — same 10 files, no wildcards):
   Compress-Archive -Path server.py,config.json,index.html,start-keep-the-tunnel-flow.ps1,stop-keep-the-tunnel-flow.ps1,check-shizuku.ps1,start-shizuku.ps1,AUTH.md,README.md,session-1-runbook.md -DestinationPath keep-the-tunnel-flow.zip
   ```

   **SHA-256 hash pins (Round 12, §1.2 — verified live with
   `sha256sum`, Dec 7, 2026; re-baselined Dec 8, 2026).** First time
   `server.py` has a published hash. Future rounds verify by hash,
   not by mtime reasoning. Re-baseline Dec 8: the launchers and stop
   script changed (non-ASCII bytes replaced with ASCII equivalents —
   em dash to `--`, section sign to `(sec.)`), `server.py` changed
   (unused `import threading` removed), and `index.html` already
   differed from its Dec 7 pin before this sweep (not changed by
   this sweep). The Round 8 verification therefore no longer stands
   for these exact bytes; E4 (or its Session 1 equivalent) must
   re-run against the new pins below. Re-baseline Dec 8 (open-source
   prep): the launchers changed again — `Write-Host` replaced with
   `Write-Output` (7 occurrences, no behaviour change) so the VM gate
   passes 3/3. Only the two launcher hashes below changed; `server.py`,
   `config.json`, and `index.html` are unchanged. E4 was re-run on the
   VM against these bytes (curl triple 200/200/401/401/400) and passed.

   | File | SHA-256 |
   |---|---|
   | `server.py` | `9ee5b5545f65d1c42a89f7752abb40faface5384111b0a9be08d478a3e32a6fc` |
   | `config.json` | `c1cd3236bd35f421f39bab9a3198c1163441e39307b58a371e6e901ca52eaa48` |
   | `index.html` | `74c68ce97734ca1c548c1b1ce71ed8583e1f038f5d3d31ccbe487ff55eb53a13` |
   | `start-keep-the-tunnel-flow.ps1` | `f9b0b3110c40438b7d5b2c0ba6e6e9aae951e277430a72126d7452487194c4a9` |
   | `stop-keep-the-tunnel-flow.ps1` | `307266c6b2876f1c219a234001f940f906c8ab34e55561d2e3f117f4ba8934ef` |

   Any future edit to `server.py`, the launcher, `config.json`, or
   `index.html` invalidates these pins — E4 (or its Session 1
   equivalent) must re-run, and these hashes are the baseline to
   detect exactly that.

## What changed — Round 7, Build 2 (Dec 7, 2026; research §2)

1. **Watchdog fire-and-verify (the actual fix).** The watchdog's
   restart used `subprocess.run(start_command, shell=True,
   timeout=60)`, but the start command launches a server that runs
   forever — so the timeout fired on every successful start, killed
   only the direct child (`cmd.exe`), and orphaned `powershell.exe`
   + `python.exe` while logging a spurious "start command failed"
   and returning 1. The watchdog (`watchdog_once.py`, guardian-v1)
   now launches with `Popen` (`DEVNULL` stdio, `CREATE_NO_WINDOW`),
   polls `--url` for up to 30 s, returns 0 with "server restarted,
   page up (launcher pid …)" if the page answers, and on failure
   tree-kills with `taskkill /F /T` and returns 1 with "page did not
   come up". Exit 1 now means the page genuinely did not come up —
   a successful restart exits 0. `proc.wait()` is never called on
   the success path. Removing the trailing `Read-Host` alone would
   have fixed nothing (the foreground `python server.py` is the
   cause, not the prompt) and was not done; raising the timeout was
   rejected for the same reason.
2. **Launcher `-NoPrompt` guard.** `start-keep-the-tunnel-flow.ps1`
   gained `param([switch]$NoPrompt)`; all three `Read-Host` calls
   are guarded by `if (-not $NoPrompt) { … }`. Nothing else
   changed — the foreground `python server.py` stays, so the
   double-click user keeps the visible console and Ctrl-C. The
   guard fixes the error paths: a token-missing or Python-missing
   start under the watchdog/scheduler now exits promptly with 78/1
   instead of hanging on `Read-Host` with no console and leaving an
   orphaned `powershell.exe` per cycle.
3. **Start-command form.** The watchdog's `--start-command` and the
   scheduled server task's action are now `powershell.exe -NoProfile
   -NonInteractive -ExecutionPolicy Bypass -File
   …\start-keep-the-tunnel-flow.ps1 -NoPrompt` (`-NonInteractive`
   is belt-and-braces so any future prompt fails fast instead of
   hanging). Manual/double-click launches omit both flags.
4. **Deploy step 6 — server-task settings (research §2.5).** The
   server task is a forever-server, so its settings are now
   specified, not left at defaults: **ExecutionTimeLimit `PT0S`**
   (a task left at defaults is killed after 72 hours —
   `New-ScheduledTaskSettingsSet -ExecutionTimeLimit
   ([TimeSpan]::Zero)`), **MultipleInstances `IgnoreNew`** (never
   `Parallel` — two servers would fight over port 8421),
   **"Run whether user is logged on or not"** per the existing
   LogonType Password decision (Round 3), and **no short
   stop-after limit**. While running, Last Run Result `0x41301`
   (`SCHED_S_TASK_RUNNING`) is expected, not an error.
5. **Tree-kill caveat on task stop (unverified — laptop check).**
   When Task Scheduler stops a task it terminates the action
   process (`powershell.exe`); by the same single-process semantics
   as the watchdog bug, the `python.exe` child may survive as an
   orphan and keep serving on 8421 after the task shows Terminated.
   Verify on the laptop whether stopping the server task actually
   stops the server; if the server survives the stop, that is a
   follow-up (explicit stop script, e.g. `taskkill /F /T`), not
   something fixed here. Do not assume a task stop worked — check
   the port. (Round 10, K2: now specified — exact stop/verify
   commands + 10 s threshold in "Round 10 step detail" below; the
   follow-up stop script is `stop-keep-the-tunnel-flow.ps1` in this
   folder.)

## Round 8 — deployment flags, open items (Dec 7, 2026; research §5)

Flags F1, F2, F3, and F9 are fixed elsewhere in this file (F1: pending
list above is now message-first; F2: message status; F3: trigger pinned in Round 10, K1; F9: wiring
location in the guardian checklist below). F4 has its detection added in Round 10 (K5). The remaining KTTF flag is an open item to check at deploy time, not a fix:

- **F3 — Scheduled-task trigger (PINNED in Round 10, K1 — no longer open).** **Both** AtStartup with delay PT90S **and** AtLogOn, mirroring MobileMCP exactly; task name pinned as `KeepTheTunnelFlow`. Exact registration command + verification in "Round 10 step detail" below (K1). Check at the session: read the task's triggers back after registration and record them.
- **F4 — Unverified dependencies (detection added in Round 10, K5 — check at Session 1 step 0).** Python 3.12 on the laptop PATH and whether `config.json` was edited on the laptop are both assumed, not verified. Check at Session 1 step 0 (`python --version` must print 3.12.x) before any other step; step 0 now also includes the `config.json` hash comparison (extract the new zip to a temp folder first, compare hashes — if they differ, the laptop version was edited and must be preserved in the backup before re-extracting). Step 0's backup (working folder + `server.py`/`config.json` separately) is the only guard if the laptop `config.json` edits turn out to be real and get overwritten by a re-extract.

## What changed — Round 4 (Dec 7, 2026; research §4 and §5)

1. **Page update implemented (§4):** the Restart buttons now send the
   token — prompt-on-first-Restart with an inline masked password field
   (never `window.prompt()` — this corrects the Round 3 wording below),
   stored in `sessionStorage`, sent as `Authorization: Bearer` on restart
   POSTs, cleared and re-prompted once on a 401, plus a "Forget restart
   token" button in the toolbar. The token is never baked into the page,
   never in `localStorage`, never in a URL. See "How the page calls it".
2. **README bind-address contradiction fixed (§5.0):** the README said
   the page binds `127.0.0.1` only; the code (`server.py` docstring and
   `config.json` `"host": "0.0.0.0"`) binds `0.0.0.0` so the phone can
   reach it on home Wi-Fi. The code was right and the README was stale —
   the README now documents the actual `0.0.0.0` bind and why.
3. **Deploy-order coupling documented (§5):** the guardian is NOT wired
   into `server.py` yet (verified: no `guardian` string anywhere in this
   folder), so deploying it means editing the same file the auth deploy
   touches. And the watchdog's restart command must be the `.ps1`
   launcher, not the `.bat` — only the `.ps1` dot-sources the token file;
   a watchdog pointing at the `.bat` restarts KTTF into an exit-78
   fail-closed loop.

## Why

The page binds `0.0.0.0` (so the phone can reach it on home Wi-Fi at
`http://<laptop-IP>:8421`). Without auth, anyone on the LAN could call
`POST /api/restart/<entry>` and trigger restarts. This guard requires a
bearer token on mutating endpoints only.

## What changed in `server.py` (Round 2 — exact diff)

1. **Imports**: added `hmac` and `os`.
2. **Module docstring**: "binds localhost only, no auth needed" → notes
   the 0.0.0.0 bind and the token requirement.
3. **New `AUTH_TOKEN` block** after the path constants: reads
   `KEEPTHETUNNELFLOW_TOKEN` from the environment (never from
   `config.json`, never in code, never logged).
4. **New `Handler._authorized()`**: parses `Authorization: Bearer <token>`
   (case-insensitive scheme, split on the first space) and compares with
   `hmac.compare_digest` (constant time). The presented token is never
   logged.
5. **New `Handler._require_auth()`**: sends `401` +
   `WWW-Authenticate: Bearer` + `{"error":"unauthorized"}` when the
   check fails.
6. **`do_POST`**: at the top, any path starting with `/api/restart`
   must pass `_require_auth()` or the request ends there (and the
   attempt is logged as a warning with the caller's IP only — no token).
7. **`main()`**: **fail closed** — if `KEEPTHETUNNELFLOW_TOKEN` is unset,
   the server prints an error and exits with code 78 instead of starting
   unauthenticated.

Nothing else changed. `GET /` (the page) and `GET /api/status` stay
public — read-only status needs no token. Restart commands still come
only from `config.json`, never from the browser.

## How to set the token (on the laptop, before deploying this)

### Step 1 — generate once, save in the password manager

Generate once (on the laptop, in PowerShell or Python):

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Save that value in the password manager first, before editing any file
that references it. Record the password-manager item name and the token
file name here (never the value) so a future "lost token" is a rotation,
not a mystery.

### Step 2 (recommended) — the token file split

The token lives in its own small file **outside this folder** — in the
user-profile folder, never in Documents, Desktop, or any cloud-sync or
shared folder (a token in a sync folder travels with the sync). The file
contains one line only, nothing else:

```powershell
# File: $env:USERPROFILE\KeepTheTunnelFlow-Token.ps1
# (your user-profile folder, e.g. C:\Users\<your-name>\KeepTheTunnelFlow-Token.ps1)
$env:KEEPTHETUNNELFLOW_TOKEN = "<YOUR_TOKEN_HERE>"
```

`<YOUR_TOKEN_HERE>` is a placeholder — replace it with the real token
from the password manager. Never share, copy, or commit this file.

The launcher dot-sources it at the start (this line is already in
`start-keep-the-tunnel-flow.ps1`, wrapped in a `Test-Path` guard so a
missing file does not break a setup where the env var comes from
elsewhere):

```powershell
$tokenFile = Join-Path $env:USERPROFILE "KeepTheTunnelFlow-Token.ps1"
if (Test-Path $tokenFile) { . $tokenFile }
```

The plain form of that line is `. "$env:USERPROFILE\KeepTheTunnelFlow-Token.ps1"`.
The launcher itself contains no secret. The `.bat` launcher does NOT load
this file — use the `.ps1` launcher for the token-file split.

**One-time ACL lockdown — corrected (Round 5, research §4(b)).**
Two variants; the **user-only ACL is the recommended default**.
Both drop the earlier `SYSTEM:(R)` grant (no process in this deployment
ever runs as SYSTEM; "Run with highest privileges" only elevates the
named account) and the `/setowner Administrators` step (not needed for
the protection — the DACL does the protecting, not the owner; it
requires elevation and makes the user a non-owner, which complicates
later edits). Quote the `$tokenFile` paths (`"$tokenFile"`) everywhere
as best practice — bare variables work in PowerShell, but quoting stays
correct if the username ever contains a space. The `Sid:(perm)`
arguments must stay quoted because parentheses are subexpressions.

### User-only ACL (RECOMMENDED DEFAULT)

No elevation needed anywhere — no "Run with highest privileges", manual
double-click works, rotation editing works in a normal editor:

```powershell
$tokenFile = "$env:USERPROFILE\KeepTheTunnelFlow-Token.ps1"
icacls "$tokenFile" /inheritance:r
icacls "$tokenFile" /grant:r "$env:USERNAME:(R)"
icacls "$tokenFile"
```

Verify with the final bare `icacls`: the listing should show only the
user `(R)`, with **no `(I)` inherited markers**.

Trade-off, stated honestly: any process running as the user — including
any app or malware in the user session — can read the file. It still
blocks other local users and any network access. Given the token's blast
radius (it can only trigger restarts of services the user already runs,
on the LAN, via commands fixed in `config.json`) and the single-user
laptop, that is an acceptable trade for removing three exit-78 failure
modes.

### Admin-only ACL (only if the operator wants maximum isolation)

Run from an **elevated** PowerShell (right-click PowerShell → "Run as
administrator"):

```powershell
$tokenFile = "$env:USERPROFILE\KeepTheTunnelFlow-Token.ps1"
icacls "$tokenFile" /inheritance:r
icacls "$tokenFile" /grant:r "Administrators:(R)"
icacls "$tokenFile" /remove "$env:USERNAME"
icacls "$tokenFile"
```

Verify with the final bare `icacls`: the listing should show only
`BUILTIN\Administrators:(R)`, with **no `(I)` inherited markers**.
(`Get-Acl $tokenFile | Format-List` is the PowerShell-native equivalent
check.)

Cost of this variant: the scheduled task must have "Run with highest
privileges" ticked, manual launches must be "Run as administrator", and
every rotation needs an elevated editor — each of those is a distinct
exit-78 failure mode.

### Notes for both variants

- **`/remove "$env:USERNAME"` is belt-and-braces, not required.** After
  `/inheritance:r` the inherited ACEs are already gone (on a fresh file
  in the user profile, the user's ACE is inherited, so
  inheritance-removal already cleared it). It is expected to report
  "not found" — that is fine; the final listing is the check. Keeping
  it or dropping it is equally correct. (It is included in the
  Admin-only sequence above and omitted from the user-only sequence,
  where `/grant:r` already replaces the user's ACE with `(R)` — note
  `/grant:r` *replaces* rather than adds permissions for that SID, so
  re-running either sequence is safe.)
- **`(R)` is read-only, so editing the file later needs a re-grant
  first** — e.g. `icacls <file> /grant:r "$env:USERNAME:(M)"`, or via
  an elevated shell for the Admin-only variant. The owner can always
  re-grant themselves, so this is friction, not lockout.
- **Wrong ACL →** `icacls <file> /reset`, then redo the sequence.
  **File in the wrong place →** move it and re-apply the ACL (ACLs do
  not reliably survive a move across volumes).

After lockdown, the launcher does a pre-flight check before starting
Python: if the env var is empty after the dot-source, it prints an
error naming the variable (never its value) and exits 78 instead of
failing silently inside Task Scheduler.

### Step 2 (fallback) — env var in the launcher, first deploy only

Putting the token in the launcher as an env var is acceptable for a
first deployment on a single-user laptop, but it is the weakest honest
option: the value sits in a file that can be copied, backed up, or synced
along with the script. Prefer the token-file split above; use this only
until that is in place:

```powershell
# in start-keep-the-tunnel-flow.ps1, before the python server.py line:
$env:KEEPTHETUNNELFLOW_TOKEN = "<paste the token here>"
```

Or, for a scheduled task, set it in the task's environment — but note the
value then sits in the task definition, visible to anyone who can query
the task. The task definition should carry only indirection (a wrapper
that loads the token file), never the value.

### Later upgrade (deferred, not a deployment blocker)

DPAPI / Windows Credential Manager is the next step up: it encrypts the
secret so only the same account on the same machine can decrypt it. It
needs `pywin32`/`keyring` (a new dependency) or a PowerShell DPAPI step,
which breaks the stdlib-only constraint — so it is deferred until/unless
the launcher is reworked. One trap to know for then: the secret must be
created by the same account, on the same machine, that the scheduled task
runs as, or the scheduled run cannot decrypt it.

**Do not** put the token in `config.json`, in the HTML, or in any file
in this repo. Do not put it in a URL query string (it would land in
logs); always use the `Authorization: Bearer <token>` header. Never pass
it as a command-line argument to `python server.py` — on Windows the
command line is visible in Task Manager and in task definitions.

Rotation = set a new value and restart the server (see "If the token is
lost" below — rotation, not recovery).

## How the page calls it

Implemented in `index.html` (Round 4, research §4). The status page's
Restart buttons send the header on every restart `fetch`. Until this
landed, restarts from the browser returned 401 — that was the guard
working, not a bug.

How the page holds the token:

- **Prompt on first use, keep in `sessionStorage`.** The first time the
  user clicks Restart in a tab and no token is stored, an inline masked
  password field appears (a small modal with `<input type="password">`,
  Save/Cancel, Enter to save, Escape to cancel) and what they type is
  stored in `sessionStorage` (plus an in-memory mirror). It survives
  reloads in that tab and dies with the tab. Closing the tab forgets it.
  **Never `window.prompt()`** — it displays input as plain visible text
  and cannot be masked. (Round 3 wording said "show a prompt (or a
  small inline password field)"; the inline password field is the
  specified choice, not the alternative.)
- **On 401, clear the stored token and re-prompt once, then retry once.**
  That handles rotation without a manual clear step. A second 401 shows
  an error and stops — never an infinite prompt loop. (`fetch()` resolves
  on 401 rather than rejecting, so the page checks `res.status === 401`
  explicitly; a `Bearer` 401 does not trigger a browser login dialog.)
- **A "forget token" affordance:** a "Forget restart token" button in
  the toolbar next to Refresh clears the stored token (and the
  in-memory mirror) and shows a note that the next restart will ask
  again. Closing the tab also forgets it.
- **Never `localStorage`.** It persists across browser restarts
  indefinitely — same exposure as `sessionStorage` while the tab is open,
  but the token then sits on disk forever, readable by anything that
  later compromises the origin or the browser profile. The persistence is
  pure downside here.
- **Never a same-origin config file** (e.g. a `token.json` the page
  fetches): the token would become fetchable by anyone on the LAN over
  plain HTTP, defeating the guard entirely.
- **Never bake the token into `index.html`** (it would land in the Drive
  zip and every copy of the page) and never put it in a URL query string.
- Pasted tokens are `.trim()`ed before storing — a trailing
  newline/space from pasting is the common 401-after-paste cause. The
  input is cleared after every use so the token never sits in the DOM,
  and the token is never written to the page, a log, or a URL.

## Status payload audit (Round 3, §4.4)

`GET /` and `GET /api/status` stay public by design — status is
read-only, and forcing the token prompt on every status glance would push
toward the worse storage option (`localStorage`, "remember me") just to
avoid friction. That is defensible for a home-LAN tool only if the
payload is trimmed. It was **not** already minimal — one field was
stripped in this round:

- **Stripped: `restart_commands`.** Both the planned-entry and the
  live-entry branches of `check_entry()` in `server.py` used to echo the
  full restart command list into the public status JSON, and `index.html`
  rendered it verbatim in a `<pre>` block under every Restart button.
  Those are executable command lines (script paths, tool invocations) —
  the most sensitive inventory in the payload, and a status glance does
  not need them. Each entry now carries a boolean **`restartable`**
  instead (`true` where a restart command exists in `config.json`,
  `false` otherwise), and the page shows the button exactly where it did
  before, without the command text. The server still reads the commands
  from `config.json` when a restart actually runs — that path is
  unchanged.

What the payload still returns, and why each part stays:

- Top level: `program`, `overall`, `checked_at`, `refresh_seconds`,
  `config_warnings` — the minimum the header, refresh timer, and warning
  banner need. (`config_warnings` only appears when the config is broken
  and can include the config file path — accepted, it is only present on
  a config error.)
- Per entry: `id`, `name`, `status`, `detail`, `latency_ms`,
  `checked_at` — the core status glance.
- `host`, `local` — rendered in the card heading and the Host & clients
  section; they are display labels (which device, which local address).
  They still disclose local ports/hostnames — accepted as low-sensitivity
  for a page that renders them; the fix if that ever matters is
  requiring the token on the GETs, not trimming text the page shows.
- `public_url`, `share` — rendered as the card's public link / share
  name; these are share names the user already publishes.
- `clients` (`source`, `list` of name/note, plus live session counts
  when a `/health` probe answers) — rendered under Host & clients.
- `restart_label`, `restart_note`, `notes` — rendered text. Two honest
  leftovers live here: free-text `restart_note`/`notes` still name script
  filenames in prose (not full paths, not executable lines), and version
  strings live inside `notes` text (there is no dedicated version field).
  Trimming those further means editing the note text in `config.json`,
  not changing the server.
- `extra_checks` (`label`, `status`, `detail`) — rendered per entry; the
  detail is probe output (e.g. the last line of a probe script).

One distinction: the **authenticated** `POST /api/restart/<id>` response
still echoes the executed command and its output back in its `steps` —
that is expected. It goes only to a caller who already holds the token,
and it is what the page's restart-output box shows. The strip above
applies to the public `GET /api/status` only.

Revisit auth-everything (requiring the token on the GETs too) only if the
network changes — e.g. the port ever gets forwarded out of the LAN, or
untrusted devices/guests join the Wi-Fi regularly. At that point the page
change is a one-line extension of the existing guard.

## LAN-only, rotation, and fail-closed

- **Never port-forward 8421; LAN only.** The token is only exposed to
  whoever is on the home Wi-Fi. Nothing outside the home can reach the
  page, and it must stay that way.
- **If you ever suspect the token leaked, rotate it:** generate a new
  token → save it in the password manager → update the token file (or
  launcher env var) → restart the server → re-enter the new token in the
  browser. That is the whole incident response; rotation is a 2-minute
  job because the token is a single shared secret with no user accounts.
- **There is no safe unauthenticated fallback; fail-closed is the
  design.** If the env var is missing, the server exits 78 and never
  starts. Exit 78 is the signal to fix the env var, not to bypass the
  guard — never add a "start unauthenticated just this once" path; it
  would silently undo the entire point of the guard.
- **No TLS in this deployment — deliberate.** Plain HTTP on the LAN is
  acceptable here: the token's blast radius is bounded (it can only
  trigger restarts — no data access, no arbitrary commands, since restart
  commands come only from `config.json`). Full TLS with a self-signed
  cert would add a certificate warning on every phone visit plus a cert
  + private key to protect, for little gain against an attacker who is
  already inside the network. Revisit self-signed TLS only if the threat
  model changes — untrusted devices regularly joining the Wi-Fi, or the
  port ever becoming reachable outside the home. The mitigations that
  actually matter cost nothing: never forward the port, keep the Wi-Fi
  password strong and unshared, and put untrusted devices on a separate
  guest/IoT network if the router supports it.

## Deploy sequence (Round 5, research §4(a) — authoritative)

Deploy in this order — token first, server second, page third. Never
deploy the server before the token exists, and never deploy the page
before the server accepts the token. **Do not deploy on Dec 8** (the
GitLab / I-9 deadline day) — deploy after the deadlines; token
*generation* into the password manager is the only safe pre–Dec 8 prep.

**Session 1 runbook (Round 11, §4):** the full ordered list for the
first deploy session — pre-start P1–P3, steps 0–7, regression A–D
with the corrected step 4/5 criteria, watch window, rollback — is
`session-1-runbook.md` in this folder. Follow it top to bottom; this
table is the reference, the runbook is the procedure.

| Step | Do | Verify | If it fails → rollback / fix |
|---|---|---|---|
| **0. Prep** | Confirm Python 3.12 on PATH (`python --version`). Back up the current working laptop folder — exact commands, completeness check, and the `config.json` hash comparison (F4 detection) are in "Round 10 step detail" below (K5). In Drive, open the zip's **Manage versions** and pin the current version (**Keep forever**) so rollback is one download away (see "Drive zip replacement" below). If `config.json` was edited on the laptop (e.g. laptop-control `planned` flipped), back it up separately — re-extracting the zip overwrites it. | `python --version` prints 3.12.x; backup exists. | Missing Python → stop, do not install unasked. |
| **1. Generate token** | `python -c "import secrets; print(secrets.token_urlsafe(32))"` on the laptop. **Save it in the password manager first**, before it goes into any file. Record the password-manager item name and token-file name (never the value). | Password-manager entry exists and can be re-opened. | — |
| **2. Token file + ACL** | Create `$env:USERPROFILE\KeepTheTunnelFlow-Token.ps1` containing only `$env:KEEPTHETUNNELFLOW_TOKEN = "<token>"`. Apply the corrected ACL above (user-only recommended). The file lives outside the project folder, never in Documents/Desktop/sync folders. | Bare `icacls` listing shows only the intended principals, no `(I)` inherited markers. | Wrong ACL → `icacls <file> /reset` then redo the sequence. File in the wrong place → move it, re-apply ACL (ACLs do not reliably survive a move across volumes). |
| **3. Manual start** | Start via the **`.ps1` launcher from a terminal** (elevated only if using the Admin-only ACL) — never via the scheduled task first, so an exit-78 failure is visible instead of silent inside Task Scheduler. | Server prints the listening line and stays running; no exit 78. | Exit 78 → the token file is missing, unreadable (ACL/elevation), or empty. Check the launcher's pre-flight message, the file's existence, and the ACL — never bypass the guard. `python server.py` directly without the env var also exits 78; that is the guard working. |
| **4. Curl-verify triple** | Run the exact commands in "Round 10 step detail" below (K4) — dot-source the token file first, then `curl.exe` (bare `curl` is aliased to `Invoke-WebRequest`), in order: `GET /` → `GET /api/status` → `POST /api/restart/laptop-control` with no token → same with a wrong token → same with the right token. `laptop-control` is the planned entry, so the last check proves auth passed without running anything. Expected: `200`, `200`, `401`, `401`, `400` ("planned, not deployed"). Also verify the status payload there (7 entries, no `restart_commands` key, 4 restartable). | All five codes match, in order. | Right token still 401 → the launcher token and the tested token differ (typo, trailing whitespace/newline from pasting, or the server was started before the env var was set). Re-paste carefully (the page `.trim()`s pasted tokens; curl does not), restart the server, retest. Never disable the guard. Any other code → read `keep-the-tunnel-flow.log`. **History-leak note:** typing the literal token in a curl header writes it into the PowerShell PSReadLine history file. Prefer dot-sourcing the token file first (`. "$env:USERPROFILE\KeepTheTunnelFlow-Token.ps1"`) and referencing `$env:KEEPTHETUNNELFLOW_TOKEN` in the header, so the history holds the variable name, not the value. |
| **5. Page** | Already implemented (Round 4). Re-download the updated zip (same Drive link — see "Drive zip replacement" below), extract over the laptop folder, restart the server. From the laptop browser and then the phone on Wi-Fi, open the page; click a Restart and confirm the inline masked password field appears, the token saves per-tab, and the restart proceeds. First restart: `mobilemcp-hub` (Restore forward) — the safe entry (Round 10, K3; see "Round 10 step detail" below). Pass = 2xx plus `adb reverse --list` still showing `tcp:17692` for the phone serial. Second restart: `phone-control` (the real use case) — pass = bridge stops and comes back. Do not use `ollama` Start as the first restart (a second `ollama serve` against a running instance fails with port-in-use). | Page renders; first Restart prompts; a restart with the right token succeeds (or returns the entry's real result, not 401). Optionally test the 401 path once with a wrong token: the page should clear it and re-prompt once, then stop — never an infinite prompt loop. | Page returns 401 on every restart → stale token in `sessionStorage` (click "Forget restart token" and re-enter), or the server was restarted with a different token (rotation — see "Token lifecycle"). Page itself unreachable → the server is down; go back to step 3. |
| **6. Scheduled task** | Create the task with action = the **`.ps1` launcher** (never the `.bat` — it does not load the token file and would restart the server into an exit-78 loop), in the Round 7 form: `powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File C:\Users\famil\Documents\Codex\keep-the-tunnel-flow\start-keep-the-tunnel-flow.ps1 -NoPrompt`. Settings: **ExecutionTimeLimit `PT0S`** (`New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero)` — a task left at defaults is killed after 72 hours), **MultipleInstances `IgnoreNew`** (never `Parallel`), **"Run whether user is logged on or not"** per the LogonType Password decision (Round 3), **no short "stop after" limit**. Tick **"Run with highest privileges"** *only* if using the Admin-only ACL (see above). Task name (pinned, Round 10 K1): `KeepTheTunnelFlow`. Triggers (pinned, F3): **both** AtStartup with delay PT90S **and** AtLogOn — exact registration command + verification in "Round 10 step detail" below (K1). Then stop the server and run the task on demand, or reboot, and confirm the server comes back. Finally confirm **one real restart from the phone** — the actual use case. | Task-started server answers `GET /api/status` 200; phone restart works end-to-end. While running, Last Run Result `0x41301` is expected (running, not an error). Confirm the task's ExecutionTimeLimit is `PT0S` and MultipleInstances is `IgnoreNew` in its settings. Stop the task from Task Scheduler and confirm the server actually stops — exact commands + 10 s threshold in "Round 10 step detail" below (K2); if the server survives, the tree-kill follow-up there applies (and `stop-keep-the-tunnel-flow.ps1` in this folder is the follow-up artifact). | Task runs but server exits 78 → elevation/ACL mismatch (task not elevated under Admin-only ACL, or token file unreadable). Fix the task setting or the ACL; do not point the task at the `.bat`. Task never starts → check the task's "run as" account and "Log on as a batch job" right. Server dies ~72 h after boot → ExecutionTimeLimit was left at the default; set `PT0S`. |
| **7. Soak** | Watch the next scheduled/auto-start run and one reboot cycle. **Soak = the 30-minute watch window** in the Session 1 plan below (this step's "watch" half). The "one reboot cycle" half is satisfied by the Session 3 MobileMCP reboot test — Session 1 SHIPs after the 30-minute window; the reboot-cycle check is recorded as a Session 3 item, not a Session 1 blocker (Round 10, K6). | Server survives a reboot and the phone still reaches it. | Any failure here is a config/ACL/task problem, not an auth-design problem — diagnose by step, not by disabling the guard. |

### Round 10 step detail (Dec 7, 2026; research §1.1)

Exact commands, pass criteria, and verification steps that the
deploy table above points at. Nothing here changes the deploy
order — it fills the gaps Round 9 §4.2 found in the table.

**K5 — Step 0, backup commands + completeness check + F4
`config.json` detection.** Run from an elevated PowerShell console:

```powershell
$stamp = Get-Date -Format yyyyMMdd-HHmm
$src = 'C:\Users\famil\Documents\Codex\keep-the-tunnel-flow'
Copy-Item -Recurse $src "C:\Users\famil\Documents\Codex\keep-the-tunnel-flow-backup-$stamp"
# Also back up server.py + config.json separately (what the one-line rollback restores from):
Copy-Item "$src\server.py", "$src\config.json" "C:\Users\famil\Documents\Codex\keep-the-tunnel-flow-backup-$stamp\"
```

Completeness check:

```powershell
(Get-ChildItem -Recurse $src).Count
(Get-ChildItem -Recurse "C:\Users\famil\Documents\Codex\keep-the-tunnel-flow-backup-$stamp").Count
# PASS: the two counts are equal.
Test-Path "C:\Users\famil\Documents\Codex\keep-the-tunnel-flow-backup-$stamp\server.py"
Test-Path "C:\Users\famil\Documents\Codex\keep-the-tunnel-flow-backup-$stamp\config.json"
# PASS: both True.
```

**F4 detection (were there laptop `config.json` edits?):** after
downloading the new zip, extract it to a temp folder first and
compare hashes before extracting over the live folder:

```powershell
Get-FileHash 'C:\Users\famil\Documents\Codex\keep-the-tunnel-flow\config.json'
Get-FileHash "$env:TEMP\kttf-new\config.json"
# If the hashes DIFFER, the laptop config.json was edited — copy the laptop
# version into the backup folder BEFORE re-extracting (re-extract overwrites it).
```

**Pass criterion:** backup folder exists, file counts equal,
`server.py` + `config.json` present in the backup, and the
`config.json` hash comparison is recorded (same = no laptop
edits; different = laptop version preserved in the backup).

**K4 — Step 4, exact curl commands.** Run in PowerShell from any
folder; `curl.exe`, not bare `curl`:

```powershell
# Dot-source the token file FIRST so the history holds the variable name, never the value.
. "$env:USERPROFILE\KeepTheTunnelFlow-Token.ps1"

curl.exe -s -o NUL -w "GET / -> %{http_code}`n" http://127.0.0.1:8421/
curl.exe -s -o NUL -w "GET /api/status -> %{http_code}`n" http://127.0.0.1:8421/api/status
curl.exe -s -o NUL -w "POST no token -> %{http_code}`n" -X POST http://127.0.0.1:8421/api/restart/laptop-control
curl.exe -s -o NUL -w "POST wrong token -> %{http_code}`n" -X POST -H "Authorization: Bearer WRONG" http://127.0.0.1:8421/api/restart/laptop-control
curl.exe -s -o NUL -w "POST right token -> %{http_code}`n" -X POST -H "Authorization: Bearer $env:KEEPTHETUNNELFLOW_TOKEN" http://127.0.0.1:8421/api/restart/laptop-control
```

**Expected, in order:** `200`, `200`, `401`, `401`, `400`
("planned, not deployed"). The literal `WRONG` in the fourth
command is not a secret — it is a deliberately wrong token. The
fifth command references `$env:KEEPTHETUNNELFLOW_TOKEN`, so
PSReadLine history records the variable name, never the value.
**Never type the literal token into a curl header** — that is
the leak this block exists to prevent.

**Status-payload verification** (`GET /api/status` returns a JSON
**array** of 7 entry objects):

```powershell
$status = curl.exe -s http://127.0.0.1:8421/api/status | ConvertFrom-Json
$status.Count   # expect 7
$status | Where-Object { $_.PSObject.Properties.Name -contains 'restart_commands' }
# expect NO output — restart_commands must never be echoed publicly
($status | Where-Object { $_.restartable }).Count   # expect 4
```

**K3 — Step 5, safe first-restart entry.** Verified against
`config.json` + `server.py` (`restartable` is
`bool(entry.get("restart_commands"))`): of the 7 entries, 4 are
restartable (`phone-control`, `mobilemcp-hub`, `shizuku`,
`ollama`); `alexa-mcp`, `open-webui`, and `laptop-control` are
not. **Named safe first-restart entry: `mobilemcp-hub`
("Restore forward").** It re-asserts the `adb reverse` rule —
idempotent (re-asserting an existing rule is a no-op), kills
nothing, starts no process, touches no running service. The
alternatives are worse as a *first* test: `ollama` "Start" runs a
second `ollama serve` against a running instance (port-in-use
failure, misleading 2xx — the command "ran" but nothing
restarted); `phone-control` Restart is the real use case but the
highest-stakes first test (Stop then Start — if Start fails, the
bridge is down); `shizuku` "Open app & try start" is a weak proof
(the start broadcast does not work on the fork, so the observable
effect is just the app opening).

**Exact pass criterion for the first restart (step 5 + smoke
gate):** POST with the right token returns **2xx** **and** `adb
reverse --list` still shows a `tcp:17692` rule for the phone
serial afterwards. The 2xx alone is not proof — confirm the named
effect actually happened. Then, as the second restart (the real
use case), use `phone-control` Restart and confirm the bridge
stops and comes back (public `/mcp` answers again).

**K1 — Step 6, trigger pin (F3) + task name + registration
command.** **Triggers (pinned): both** AtStartup with delay
PT90S (primary: the server comes up at boot before logon) **plus**
AtLogOn (second chance if the startup run raced the network).
The task's own restart-on-failure (3 attempts, 1-minute
interval) is the safety net for a too-early firing, not a longer
delay. **Task name (pinned): `KeepTheTunnelFlow`** — mirrors the
watchdog's `KeepTheTunnelFlow-Watchdog` and the folder name.
Record this as the pinned name; every later command (stop,
verify, disable) uses it.

Run from an **elevated** Windows PowerShell 5.1 console:

```powershell
$script = 'C:\Users\famil\Documents\Codex\keep-the-tunnel-flow\start-keep-the-tunnel-flow.ps1'
$user   = "$env:COMPUTERNAME\$env:USERNAME"
$cred   = Get-Credential -UserName $user -Message 'Password for the KeepTheTunnelFlow task (stored; update after any password change)'

$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$script`" -NoPrompt"

$trigStartup = New-ScheduledTaskTrigger -AtStartup
$trigStartup.Delay = 'PT90S'
$trigLogon   = New-ScheduledTaskTrigger -AtLogOn -User $user

$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Password
# Add -RunLevel Highest to the line above ONLY if the Admin-only ACL was chosen.

$settings = New-ScheduledTaskSettingsSet `
    -ExecutionTimeLimit (New-TimeSpan -Seconds 0) `
    -MultipleInstances IgnoreNew `
    -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) `
    -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -RunOnlyIfNetworkAvailable

Register-ScheduledTask -TaskName 'KeepTheTunnelFlow' `
    -Action $action -Trigger $trigStartup, $trigLogon `
    -Principal $principal -Settings $settings `
    -User $cred.UserName -Password $cred.GetNetworkCredential().Password
```

**Verification** (mirroring MobileMCP Step 8):

```powershell
(Get-ScheduledTask -TaskName 'KeepTheTunnelFlow').Principal.LogonType
# must be Password, NOT S4U
(Get-ScheduledTask -TaskName 'KeepTheTunnelFlow').Settings.ExecutionTimeLimit
# must be 00:00:00 (no limit)
(Get-ScheduledTask -TaskName 'KeepTheTunnelFlow').Settings.MultipleInstances
# must be IgnoreNew
(Get-ScheduledTask -TaskName 'KeepTheTunnelFlow').Settings.RunOnlyIfNetworkAvailable
# must be True
(Get-ScheduledTask -TaskName 'KeepTheTunnelFlow').Triggers | Format-Table TriggerType, Delay
# AtStartup with Delay PT90S, plus AtLogOn
Get-ScheduledTaskInfo -TaskName 'KeepTheTunnelFlow'   # LastTaskResult 0x0 = success
```

**Pass criterion:** all five values correct, and a manual
`Start-ScheduledTask -TaskName 'KeepTheTunnelFlow'` brings the
server up (curl triple green) within ~2 minutes. **Failure
mode:** `0x8007052E` after a password change → re-enter the
stored password (real account password, not a PIN, for a
Microsoft account). Task runs but server exits 78 →
elevation/ACL mismatch (already in the deploy table).

**K2 — Step 6, task-stop tree-kill verification.** Exact
commands (replacing "confirm the server actually stops (port
8421 goes quiet)"):

```powershell
Stop-ScheduledTask -TaskName 'KeepTheTunnelFlow'
Start-Sleep -Seconds 10
Get-NetTCPConnection -State Listen -LocalPort 8421 -ErrorAction SilentlyContinue
# PASS: no output — port 8421 is quiet within 10 seconds of the task stop.
```

**If the server survives** (output shows a listening connection
— the Round 8 VM-reproduced orphan: Task Scheduler stops
`powershell.exe` only; `python.exe` keeps serving):

```powershell
$pid = (Get-NetTCPConnection -State Listen -LocalPort 8421).OwningProcess | Select-Object -Unique
Get-Process -Id $pid   # confirm it is python (server.py) before killing
taskkill /F /T /PID $pid
Start-Sleep -Seconds 2
Get-NetTCPConnection -State Listen -LocalPort 8421 -ErrorAction SilentlyContinue
# PASS: no output — port quiet after the tree-kill.
```

**Pass/fail threshold:** port quiet within 10 s of the task stop
= pass. Port still listening after 10 s = tree-kill follow-up
applies (run the commands above, record the stop script as a
follow-up, do not assume the stop worked).

**Follow-up (not a same-session improvisation):** if the orphan
occurs, the explicit stop script is `stop-keep-the-tunnel-flow.ps1`
in this folder (created in Round 10 from the text below) — record
it as a follow-up artifact before the next session:

```powershell
# stop-keep-the-tunnel-flow.ps1 — stop the KTTF server by port, including
# orphans left behind when a Task Scheduler stop kills powershell.exe only.
$conn = Get-NetTCPConnection -State Listen -LocalPort 8421 -ErrorAction SilentlyContinue
if (-not $conn) { Write-Host "Port 8421 already quiet."; exit 0 }
$pids = $conn.OwningProcess | Select-Object -Unique
foreach ($p in $pids) {
    $proc = Get-Process -Id $p -ErrorAction SilentlyContinue
    Write-Host "Stopping $($proc.ProcessName) (PID $p) listening on 8421..."
    Stop-Process -Id $p -Force
}
Start-Sleep -Seconds 2
if (Get-NetTCPConnection -State Listen -LocalPort 8421 -ErrorAction SilentlyContinue) {
    Write-Host "STILL LISTENING on 8421 — investigate before continuing."; exit 1
}
Write-Host "Port 8421 quiet."
```

**K6 — Step 7, soak reconciliation.** The 30-minute watch
window **is** Session 1's soak (deploy step 7's "watch" half).
Deploy step 7's "one reboot cycle" is satisfied by the **Session
3 MobileMCP reboot test** — Round 6 notes the soak is passive
and can fold into the MobileMCP reboot session rather than
counting separately. Session 1 ends SHIP after the 30-minute
window passes clean; the reboot-cycle check is a Session 3 item,
recorded as such, not a Session 1 blocker.

### Session 1 — double-click regression (checklist A–D, Round 8 §4; Round 10, K7)

Source: Round 8 research §4, with the three Round 10 updates
and the Round 11 step 4/5 correction below. Run on the laptop,
with the Drive-zip copy (`.bat` deleted, `.ps1` present), as
numbered Session 1 steps.

- **Update 1:** step 3's curl triple uses the dot-source commands
  from K4 above (no literal token), not the bare triple.
- **Update 2:** step 10's task-stop uses the K2 verification
  (port quiet within 10 s; tree-kill follow-up if it survives).
- **Update 3 (F11):** no interaction — the regression runs in
  Session 1, **before** guardian wiring, so no guardian artifacts
  exist yet. If the regression is re-run **after** wiring, expect
  one difference: the guardian thread starts with the server (a
  fresh `guardian_heartbeat.json` appears and a `GUARDIAN_START`
  row lands in `guardian.jsonl`) — that is correct behaviour, not
  a regression failure.
- **Update 4 (Round 11, §2.2 — step 4/5 correction):** the old
  step 4 criterion ("trailing prompt appears") is wrong — under
  PowerShell 5.1, Ctrl-C stops the pipeline, so the trailing
  `Read-Host` does not run and the console window closes. Step 4
  now passes when the server stops within ~5 s **and the window
  closes** (prompt appearing instead is also acceptable if Enter
  closes it — record which happened); step 5 is now a
  second-console check. The recovery ladder (Ctrl+Break → close
  window → K2 tree-kill) follows step 5. Only the server not
  stopping is a SHIP-blocker.

**A. Double-click, no flags (the user path)**
1. Double-click `start-keep-the-tunnel-flow.ps1` in File Explorer. **Pass:** a console window opens and stays open.
2. Confirm the listening line appears and the server stays running (do not close the window). **Pass:** listening line present, server still up after 30 s.
3. Browser: `GET /` → 200, `GET /api/status` → 200; `POST /api/restart/laptop-control` with no token → 401, wrong token → 401, right token → 400 — using the K4 dot-source commands. **Pass:** all five codes in order.
4. Press **Ctrl-C once** in the console. **Pass (corrected, Round 11 §2.2):** the server stops within ~5 s (`python.exe` gone, port 8421 quiet) **and the console window closes** (PowerShell's pipeline stops on Ctrl-C, so the trailing `Read-Host` does not run and `powershell.exe` exits). **Also acceptable, record which happened:** the trailing `Server stopped. Press Enter to close` prompt appears instead — press Enter, the window closes. Either outcome is a pass **if and only if** the server stopped; the prompt appearing or not is cosmetic, the server stopping is not. **This is the one behaviour the VM never exercised under real console semantics — it is the single most important step in this checklist.** **Fail (SHIP-blocker):** the server does not stop within 5 s → recovery ladder below. Do not mash Ctrl-C — one press, wait 5 s, observe. Do **not** prefer a safer alternative to Ctrl-C: it is the documented stop path (`server.py` prints "Press Ctrl+C to stop"), and replacing it would leave that path unproven — closing the window or taskkill bypasses the console path entirely.
5. From a **second** PowerShell console (the first window has closed): `Get-Process python` returns nothing (or only unrelated Python processes), and `Get-NetTCPConnection -State Listen -LocalPort 8421` returns nothing. **Pass:** no server `python.exe` remains, port 8421 quiet. *Fail:* a `python.exe` still listening on 8421 → orphan class — K2 tree-kill commands / `stop-keep-the-tunnel-flow.ps1`, record it.

**Ctrl-C recovery ladder (Round 11 §2.3) — only if step 4 fails (server keeps running after 5 s):**
1. **Ctrl+Break** — `SIGBREAK` is left at its default handler in Python, so the console `CTRL_BREAK_EVENT` runs the default handler, which calls `ExitProcess` — it works even when the main thread is blocked, and is the "always works" kill.
2. If still running, **close the console window** — `CTRL_CLOSE_EVENT` terminates the process within ~5 s (no clean shutdown, no shutdown log line — that is expected, not a failure).
3. From a second console, the **K2 tree-kill** / `stop-keep-the-tunnel-flow.ps1`.
Record the exact behaviour — this is a finding, not a reason to bypass the guard.

**B. Error paths, double-click (no flags)**
6. Temporarily rename the token file → double-click → ERROR naming `KEEPTHETUNNELFLOW_TOKEN`, prompt appears, Enter closes, no hang. Restore the token file. **Pass:** error names the variable (never its value), prompt appears, Enter closes, exit 78.
7. (Optional) Repeat with `python` off PATH to see the exit-1 path prompt — restore PATH after. **Pass:** exit-1 message + prompt, Enter closes.

**C. `-NoPrompt` path (scheduled task / watchdog)**
8. Run the exact task action from an elevated/non-interactive context: `powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File C:\Users\famil\Documents\Codex\keep-the-tunnel-flow\start-keep-the-tunnel-flow.ps1 -NoPrompt`. **Pass:** the page answers within seconds and **no** console prompt appears.
9. With the token file renamed, run the same command: it must exit **78 promptly** (seconds, not 60 s) with no orphaned `powershell.exe` left behind (`Get-Process powershell` before/after). **Pass:** exit 78 in seconds, no orphan.
10. Stop the server task from Task Scheduler and confirm the port actually goes quiet — use the K2 commands (`Stop-ScheduledTask`, 10 s wait, `Get-NetTCPConnection -State Listen -LocalPort 8421`). **Pass:** port quiet within 10 s; if it survives, the K2 tree-kill follow-up applies.

**D. Watchdog end-to-end (after C passes)**
11. Trigger the watchdog restart once; confirm exit 0 with "server restarted, page up" and no spurious "start command failed". **Pass:** exit 0, page up, next 5-min cycle starts nothing new.

**Whole-deploy rollback**, if anything is unrecoverable: stop the
server/task, download the pinned previous zip version from Drive Manage
versions, extract it over the folder, restore the backed-up
`config.json`, restart. The token file is outside the folder, so it
survives a zip rollback untouched — the old code and the token file are
independent, which is exactly why the split was done.

## Round 7 — Session 1 deploy plan: watch window, rollback, programme order (Dec 7, 2026; research §4)

Source: Round 7 deep-research report §4.1, §4.5, §4.7–§4.8, §6.
This file is the **central deploy doc** for the programme: the
MobileMCP, guardian, and Gmail READMEs carry their own session plan
and point here for the full dependency matrix and session order.
Nothing in this section changes the deploy sequence above — it adds
the two Round 7 formalisms (a named watch window, and a one-line
rollback written at the top of the plan) plus the programme-wide
order and coupling rules.

### ROLLBACK — read before starting (one line)

> Stop the server, restore `server.py` + `config.json` from the
> pre-deploy backup (or re-download the pinned Drive zip version),
> restart via the `.ps1` launcher, re-run the curl triple expecting
> the **pre-deploy** shape (page + status work, restart "planned,
> not deployed" or unauthenticated as before).

**Pre-deploy baseline triple (Round 10, §3.3 — new pre-step for
deploy step 0):** before the deploy, run the K4 curl triple once
against the current (pre-deploy) server and record the five codes
in the session note. That record **is** the rollback target —
"the pre-deploy shape" is otherwise unverifiable, because no step
records what that shape was. **Expected: 200 / 200 / 400 / 400 / 400**
(Round 11, §4) — the pre-auth server has no token check, so all
three POSTs to the planned `laptop-control` entry return 400.
(Deduced from the handler logic + K4 expectations; record the
actuals — if they differ, the actuals are the baseline, not the
expectation.) Against post-deploy **200 / 200 / 401 / 401 / 400** —
the 401s appearing is itself the proof auth is enforced.

If the curl triple is not green within **one** restore attempt, stop
for the session. Do not stack a second fix on top of a rolled-back
server in the same session — that destroys failure attribution for
Session 2. Rollback time: 5–15 min (a download is 2–5 min of that).
State left afterwards: the pre-auth page — restarts work as before,
without token enforcement. That is the old risk, not a broken system.
Do not proceed to MobileMCP until the triple is green in one state
or the other.

### Smoke → soak → promote (Session 1)

The same three gates, in order, for every build in the programme:
**smoke** (immediately after deploy, minutes) → **soak / watch
window** (stay available, watch logs, no next deploy) → **promote**
(declare SHIP and move to the next session). **Any smoke failure is
ROLLBACK, not "give it five more minutes"** — the criteria are
decided before the deploy, not during the incident.

- **Smoke (pass = all of):** `GET /` 200; `GET /api/status` 200
  with 7 entries and no `restart_commands` key; POST no-token 401;
  POST wrong-token 401; POST right-token 2xx **plus a real restart
  of a real service** (a 2xx alone is not proof — confirm the named
  service actually restarted); one real restart from the phone
  works. **Working means:** the laptop page loads, unauthenticated
  restart attempts are refused, and one real restart triggered
  from the phone with the token actually restarts its service.
- **Note on the 400 in deploy step 4 above — not a contradiction:**
  step 4 deliberately tests the **planned** entry
  (`laptop-control`), where the right token correctly returns 400
  ("planned, not deployed") — auth passed, nothing ran. The §4.1
  smoke gate's 2xx applies to a **real, restartable** entry. Same
  guard, different entry: 400 proves auth on a planned entry,
  2xx + a real restart proves auth on a live one. After this
  deploy the VM baseline of 400-for-a-real-entry must be gone.
- **Watch window — 30 minutes, named.** The operator stays
  available with the server window visible for 30 minutes after
  the smoke gate passes. Watch for: no crash, no repeated 401s
  from the page itself, the page still loads at the end, and the
  phone restart path still works. **Ends with SHIP** if the window
  passes clean; **triggers rollback** (the one-liner above) on any
  smoke-gate failure, a server crash, or repeated unexplained 401s.
  This formalises deploy step 7 ("Soak") above — the window is
  30 minutes, and the operator does not start Session 2 during it.
  The reboot-cycle evidence for deploy step 7 is collected in
  Session 3 (Round 10, K6).
- **Phone check (part of smoke, not optional):** on the phone, on
  home Wi-Fi, open the page — 7 entries visible; tap restart on
  `mobilemcp-hub` (the safe first-restart entry, Round 10 K3)
  and confirm that service restarts; close the browser, reopen, and confirm a restart tap
  **without** a token (fresh session) is refused again — this
  proves the token is not persisted in the page or in local
  storage. A page that works on the laptop but not from the phone
  is **not** an auth rollback: check firewall / `0.0.0.0` binding
  / same Wi-Fi / correct laptop IP, and leave the auth deploy in
  place while fixing reachability.

### Pre–Session 1 prep checklist (allowed pre–Dec 8)

Do these before Session 1 starts; all four are prep, not a deploy:

1. **Pin the Drive zip:** Manage versions → "Keep forever" on the
   current zip version, and confirm the checkmark. Unpinned
   versions can be deleted after 30 days or when 100 newer
   versions exist; "Keep forever" versions are not deleted.
   (Note: the pinned version still contains the deleted `.bat` —
   see "What changed — Round 6" above. That is the intentional
   safety net for now; move the pin to the new version only after
   the `.ps1` deploy is proven, and delete the old `.bat`
   revision then.)
   **Exact pin-move step (Round 10, K8), after Session 1 SHIP:**
   Drive → right-click the zip → File information → Manage versions
   → ⋮ on the **new** version → **Keep forever**; then ⋮ on the
   **old** `.bat` version → remove 'Keep forever' (or delete that
   old version). The pinned version is now the proven `.ps1`
   deploy, and the old `.bat` revision is gone.
2. **Generate the token and place it in the ACL-restricted token
   file outside the repo zip** (`$env:USERPROFILE\KeepTheTunnelFlow-Token.ps1`,
   user-only ACL recommended — see "How to set the token" above).
   Never in `config.json`, the page, the zip, or a URL.
3. **Take a dated backup copy of `server.py` + `config.json`
   outside the working folder** (plus the current working laptop
   folder backup from deploy step 0). This is what the one-line
   rollback restores from.
4. **Re-run the Gmail list-only dry run and save the count** — so
   Session 5's gate 2 is already in hand. List-only starts no
   clock (see the Gmail note in the session order below).

### Session split and order (programme-wide, Round 7 §6)

Five short sessions, ~4.5–7 hours total, after the Dec 8 deadlines
(GitLab → Leapros I-9 → Zer0Qing uninstall). **No reboot, no deploys
on Dec 8 at all.**

| Session | Build | Contents |
|---|---|---|
| 1 | KeepTheTunnelFlow auth | This file's deploy sequence (§4.1): laptop curl triple → one real phone restart → 30-min watch window → SHIP or roll back from the pinned zip |
| 2 | MobileMCP Job 4 chain | No-reboot verification only (Steps 0–8 of its README) |
| 3 | MobileMCP reboot test | **Reboot test alone — its own session, nothing else in it.** Never merge it into another session |
| 4 | Guardian shadow | Shadow loop + first shadow day (see the guardian README) |
| 5 | Gmail fast-path | First run, smallest chunk first (see the Gmail README) |

**The only safe merge is Sessions 1+2, and only after Session 1 is
verified, not during it.** Do not start Session 2 in the same sitting
unless Session 1's triple is green and the watch window has elapsed.
Gmail OAuth prep may run in parallel as step 0 (list-only dry runs
start no clock — the 30-day Trash clock starts only when a message
is moved to Trash).

### Dependency matrix (condensed, Round 7 §4.5)

The only hard coupling in the whole programme is the shared
`server.py` between KTTF auth and guardian wiring. Everything else
is independent or merely degraded.

| Failure ↓ / Effect on → | KTTF auth | MobileMCP chain | Guardian shadow | Gmail fast-path |
|---|---|---|---|---|
| **KTTF auth deploy fails** | — | Doesn't block (chain is a scheduled task + ADB + hub; it does not call the KTTF page). Degrades: one-click restarts from the phone are unavailable until KTTF is fixed, so restarts during the MobileMCP session must be done by hand on the laptop. | **Blocks the guardian wiring step only.** Do not wire guardian into a broken or half-restored `server.py` — restore KTTF to a verified state (Session 1 green, or rolled back) first, then wire guardian as its own step. | Doesn't block. |
| **Guardian deploy fails** | Doesn't block, unless it corrupted `server.py` — then restore `server.py` from backup (§4.3 second row) before anything else. A crashing/mis-verdicting loop leaves KTTF untouched. | Doesn't block. | — | Doesn't block. |
| **MobileMCP fails** | Doesn't block. | — | **Degrades — and pollutes shadow evidence.** The guardian probes the phone-control bridge over the tunnel; a broken hub makes bridge verdicts read "down" for the wrong reason. **Rule:** label any shadow day with a broken hub as *degraded evidence*; do not count bridge verdicts from that day toward promotion (2-helped/0-wrong). Non-bridge probes (KTTF page, Ollama, WebUI) remain valid evidence. Fix MobileMCP before treating guardian verdicts as clean. | Doesn't block. |
| **Gmail OAuth prep fails** | Doesn't block. | Doesn't block. | Doesn't block. | **Blocks only itself.** OAuth prep is step 0, parallel, with no shared files, services, or credentials with the other three builds. |

That is why the deploy order puts the shared-file pair first
(Sessions 1 and 4, separated by the MobileMCP sessions) and Gmail
last: Gmail's per-chunk 30-day clock must not start before the
operator is ready to watch it, and a slip in Sessions 1–4 then
costs no Gmail deadline.

## Drive zip replacement (Round 5, research §4(c))

Updating an existing Drive file **keeps the same file ID and the same
share link; permissions are preserved.** The file ID is embedded in the
`/file/d/<id>/view` link, so an unchanged ID means an unchanged link.
What creates a *new* ID/link is deleting the old file and uploading a
fresh one, or uploading with "Keep both / Keep all as separate files".

**Web UI procedure (recommended, deterministic):** drive.google.com →
find the zip → right-click → **File information → Manage versions →
Upload new version** → pick the new zip. The new version appears marked
*Current*; the old share link now serves the new content. Verify by
opening the old link in a private window.

**What NOT to do:** do not delete-then-upload; do not rely on **New →
File upload** with a same-named file — recent Drive may offer "Replace
existing file" (same result as Manage versions) or "Keep both" (new
file, new link), and the prompt does not always appear, so it is not
deterministic. Manage versions is web-UI-only: the Drive mobile app
does not show it (use the phone browser with Desktop site), and the
desktop sync app is a different path entirely.

**API equivalent:** `files().update(fileId=…, media_body=…)` — updates
a file's metadata, content, or both, addressed by the existing
`fileId`; it adds a revision rather than replacing history, so the ID,
sharing, and links stay valid.

**Version-retention caveat:** unpinned old versions are auto-deleted
after 30 days or after 100 newer versions; use **Keep forever** on a
version you need to keep (e.g. the last-known-good zip before a deploy,
per deploy step 0).

**What the user re-downloads:** the same link, new zip contents. After
re-downloading, extract over the laptop folder. Two things to watch:
(1) the token file is outside the folder, so it is untouched; (2)
`config.json` *is* in the zip, so any laptop-side edits to it are
overwritten — back it up first (see deploy step 0).

## Token lifecycle (Round 5, research §4(d))

- **Generate:** `secrets.token_urlsafe(32)` — 32 random bytes from the
  OS CSPRNG, 256 bits of entropy, encoded as ~43 URL-safe base64
  characters. The argument is a byte count, not a character count. The
  Python docs recommend 32 bytes for security tokens; 128 bits would
  already be far beyond brute-forceable, so 256 is comfortable margin.
  Never use `random` (Mersenne Twister, predictable) for this.
  Equivalent: `openssl rand -base64 32`.
- **Store:** password manager first, token file second, and nowhere
  else. Never in `config.json`, `index.html`, the Drive zip, a URL query
  string (it would land in logs), or a command-line argument (visible
  in Task Manager / task definitions). Note the curl-test history leak
  in deploy step 4 — use the env-var reference instead of a pasted
  literal.
- **Rotate** (suspected leak, or lost token — there is no "recover"):
  generate new → save in password manager → update the token file
  (elevated editor under the Admin-only ACL; normal editor under the
  user-only ACL — note the `(R)` read-only ACL means a re-grant first,
  see "Notes for both variants" above) → restart the server → re-enter
  the new token in the browser. That is the whole incident response; a
  2-minute job, because the token is a single shared secret with no user
  accounts. The only downtime is the server restart itself (seconds),
  during which the page is briefly unreachable and in-flight restart
  POSTs fail with connection-refused. There is no dual-token or grace
  period — the old token dies the moment the server restarts, and the
  browser's stored old token then 401s; the page handles that by
  clearing it and re-prompting once, so rotation needs no manual
  "forget" step. Cost of the atomic cutover is one re-entry per browser
  tab.
- **If the token file is deleted accidentally:** the launcher pre-flight
  check exits 78, or the server itself exits 78 — and the **whole page
  goes down**, not just restarts, because the server process refuses to
  start. Exit 78 is `EX_CONFIG` ("something was found in an
  unconfigured or misconfigured state") — semantically the right code,
  and fail-closed is the right behavior: the alternative (starting
  unauthenticated "just this once") would silently expose restart
  endpoints on a `0.0.0.0` bind. Recovery: recreate the token file from
  the password-manager copy (same value — no rotation needed if the
  value is known), re-apply the ACL, restart the server. If the
  password-manager copy is also lost, rotate instead (generate new).
- **Watchdog note:** a watchdog pointing at the `.ps1` launcher will
  loop exit-78 until a human restores the file — it should log that
  state rather than tight-loop restarting, and exit 78 must never be
  "fixed" by pointing the watchdog at the `.bat`.

### If the token is lost

Do not try to recover it — there is nothing to recover from: the token
exists only in the password manager and in the token file / launcher.
**Rotate it:** new token → password manager → token file (or launcher)
→ restart the server → re-enter the new token in the browser.

## Deploy-order coupling (Round 4, research §5; sequencing Round 5, §4(e))

Two facts that change how the later builds deploy against this one:

- **The guardian is NOT wired into `server.py` yet.** Verified by
  grepping this folder: no `guardian` string in `server.py`,
  `index.html`, `config.json`, `AUTH.md`, or `README.md` — no import, no
  thread, no reference. Deploying the guardian "inside
  KeepTheTunnelFlow" therefore means editing `server.py` (and
  restarting it) — the same file the auth deploy touches. Deploy auth
  first, let it settle, then wire the guardian in as its own step; do
  not try to land both edits in one deploy. The guardian's probes use
  `GET /` (public), so auth does not break them — but a guardian
  deployed before auth, or wired in the same edit, entangles the two.
- **The watchdog's restart command must be the `.ps1` launcher, not the
  `.bat`.** Only `start-keep-the-tunnel-flow.ps1` dot-sources the token
  file (`$env:USERPROFILE\KeepTheTunnelFlow-Token.ps1`) and does the
  pre-flight check; `start-keep-the-tunnel-flow.bat` just runs
  `python server.py` with no token loading. A watchdog task created
  before auth, pointing at the `.bat`, would restart KTTF into an
  exit-78 fail-closed loop (server refuses to start unauthenticated, so
  the page stays down and the watchdog keeps "fixing" it by restarting
  it into the same failure). When the `KeepTheTunnelFlow-Watchdog`
  scheduled task is created, its action must be the `.ps1` launcher,
  in the Round 7 form: `powershell.exe -NoProfile -NonInteractive
  -ExecutionPolicy Bypass -File
  …\start-keep-the-tunnel-flow.ps1 -NoPrompt` (see "What changed —
  Round 7").

### Auth-then-guardian sequencing (Round 5, §4(e))

1. **Auth deploy** per the "Deploy sequence" above, through step 6
   (task start) and at least one reboot/auto-start cycle (step 7).
   Let it settle.
2. **Guardian deploy as a separate edit** to `server.py`, with its own
   verification round — including re-running the full curl triple
   (200/200/401/401/400) afterward, because the guardian edit touches
   the same file that carries the `AUTH_TOKEN` block,
   `_authorized()`/`_require_auth()`, and the fail-closed `main()`
   check, and any of those could be damaged in a merge.

**What goes wrong if both land at once:** a single diff to `server.py`
means a failure cannot be attributed — an exit-78 loop could be a token
problem or a guardian bug, and rolling back removes both fixes together.
The guardian's probes use public `GET /`, so auth does not break them,
but the guardian's *restart* path is where the coupling bites: if the
watchdog/guardian restart command points at the `.bat` instead of the
`.ps1` launcher, it restarts the server into the exit-78 fail-closed
loop.

**Checklist for the guardian edit:**

- Preserve the auth block (the `AUTH_TOKEN` block,
  `_authorized()`/`_require_auth()`, and the fail-closed `main()`
  check) — byte-for-byte in spirit; do not move, rename, or weaken it.
- Keep the watchdog restart command on the `.ps1` launcher, never the
  `.bat`.
- **Wiring location (Round 8, F9 — pinned, see the guardian README
  "Inside KeepTheTunnelFlow" section for the full diff):** copy the
  whole `guardian/` package directory into the KTTF folder (next to
  `server.py`), then add the drop-in snippet **inside `main()` in
  `server.py`, after the fail-closed `AUTH_TOKEN` check and before
  `ThreadingHTTPServer(...)` is created** — never at module top level
  (that would start the guardian before the token check, on import)
  and never inside the `if __name__ == "__main__":` guard itself
  (the snippet belongs in `main()`, which the guard calls). Diff-review
  the `server.py` change before restarting.
- Re-run the full curl triple (200/200/401/401/400) plus one real phone
  restart after the guardian lands.

## Verification (VM, Dec 7, 2026)

Run with a throwaway test token on a test port; the checks below were
run in the VM against the real `server.py` (no laptop services involved):

- No env var → server exits 78 with "KEEPTHETUNNELFLOW_TOKEN is not set".
- `GET /` without a token → 200 (page loads, public).
- `GET /api/status` without a token → 200 (status JSON, public).
- `POST /api/restart/<planned-entry>` without a token → 401.
- `POST /api/restart/<planned-entry>` with a wrong token → 401.
- `POST /api/restart/<planned-entry>` with the right token → 400
  ("planned, not deployed") — i.e. the request passed auth and reached
  the normal planned-entry check without running any command.
- No token value appears in the server log after the 401s.

### Round 3 re-verification (VM, Dec 7, 2026)

Run against the updated `server.py` on a test port (`127.0.0.1:18421`,
throwaway test token, no laptop services involved):

- No env var → server exits 78 with "KEEPTHETUNNELFLOW_TOKEN is not set"
  (re-confirmed after the Round 3 edits).
- `GET /` without a token → 200.
- `GET /api/status` without a token → 200.
- `POST /api/restart/laptop-control` without a token → 401.
- `POST /api/restart/laptop-control` with a wrong token → 401.
- `POST /api/restart/laptop-control` with the right token → 400
  ("planned, not deployed") — auth passed, nothing ran.
- Payload check on the returned status JSON: no `restart_commands` key
  in any of the 7 entries; `restartable` boolean present with the
  expected values (true exactly for the entries that have restart
  commands in `config.json`, false for the two with empty lists and the
  planned entry). The served page contains no restart command strings.
- No token value appears in the server log after the 401s (checked for
  the throwaway test token: 0 matches).
- `index.html` JavaScript still parses (`node --check` clean) after the
  button-condition change.
- Notes: overall status showed "down" in the VM — expected, no laptop
  services run there; the auth and payload checks do not depend on them.
  No live restart was run in the VM (the planned-entry 400 already
  proves auth passed without running anything).

### Round 4 re-verification (VM, Dec 7, 2026)

Run against the updated `server.py` + `index.html` on a test port
(`127.0.0.1:18422`, throwaway test token generated in-process, no laptop
services involved). 18 checks (counting rule: "7 entries" in the status check is the payload size the check runs over, not a separate check; each other assertion counts once), all passing after correcting three
over-strict check-script assertions (see notes):

- No env var → server exits 78 (re-confirmed after the Round 4 edits).
- `GET /` without a token → 200; the served page contains no token.
- `GET /api/status` without a token → 200; no `restart_commands` **key**
  in the payload (7 entries), `restartable` boolean present on all 7.
- `POST /api/restart/laptop-control` without a token → 401.
- `POST /api/restart/laptop-control` with a wrong token → 401.
- `POST /api/restart/laptop-control` with the right token → 400
  ("planned, not deployed") — auth passed, nothing ran.
- Page JS parses clean (`node --check` on the extracted `<script>`).
- Page contains an inline masked password field (`<input
  type="password">`), a "Forget restart token" button, sends
  `Authorization: Bearer` on restart POSTs, and has the 401
  clear-and-reprompt path (`res.status === 401` → `forgetToken()` →
  `askToken()` → retry once).
- Page code never calls `window.prompt()` and never uses `localStorage`
  (both strings appear only in comments explaining the rejection).
- No token value appears in any file or log after the run (scanned all
  `.py`/`.html`/`.md`/`.json`/`.log`/`.ps1`/`.bat`/`.txt` files in the
  folder for the throwaway token: 0 matches). Test server stopped; no
  `server.py` process left running.
- Notes on the three corrected assertions: (1) the literal string
  `restart_commands` still appears in the status payload, but only
  inside free-text `restart_note` prose on the `open-webui` and
  `laptop-control` entries — the honest leftover AUTH.md already
  documents ("Status payload audit"), not a key echo; (2) `window.prompt`
  and `localStorage` appear in the page only as comment text stating
  they are rejected, never as code. The verification script itself was
  deleted after the run; the throwaway token existed only in that
  process's memory.

### Round 7 re-verification (VM, Dec 7, 2026)

Run against the updated `server.py` on a test port
(`127.0.0.1:18423`, throwaway test token generated in-process, no
laptop services involved) — the curl triple re-run, 9 checks, all
passing:

- No env var → server exits 78 (re-confirmed after the Round 7
  edits, which did not touch `server.py`).
- `GET /` without a token → 200.
- `GET /api/status` without a token → 200; no `restart_commands`
  key in the payload (7 entries).
- `POST /api/restart/laptop-control` without a token → 401.
- `POST /api/restart/laptop-control` with a wrong token → 401.
- `POST /api/restart/laptop-control` with the right token → 400
  ("planned, not deployed") — auth passed, nothing ran.
- Test server stopped afterwards; no `server.py` process left
  running.
- No token value appears in any file or log after the run (scanned
  all `.py`/`.html`/`.md`/`.json`/`.log`/`.ps1`/`.txt` files in the
  folder for the throwaway token: 0 matches).

Watchdog §2.6 VM test (same session, dummy chains in `/tmp` — a
shell script running a sleeping python in the foreground, mirroring
the real `powershell.exe` → `python.exe` chain; no PowerShell
exists in the VM, so the `.ps1` `-NoPrompt` guard itself was
verified by reading, not by running — see the laptop checks):

1. Old behaviour confirmed: `subprocess.run(chain, shell=True,
   timeout=5)` raises `TimeoutExpired` and the sleeper survives as
   an orphan — the docs' prediction, reproduced. (Side observation
   from this test: the orphaned chain then hung on its trailing
   `read`, the `Read-Host` analogue — the exact error-path hazard
   the `-NoPrompt` guard fixes.)
2. New watchdog, success path: returns 0 in 1.2 s, prints "server
   restarted, page up (launcher pid …)", and the dummy server is
   still alive and answering after the watchdog exits.
3. New watchdog, failure path: dummy exits 78 at once (the
   `-NoPrompt`-guarded launcher shape) → watchdog returns 1 in
   1.2 s, prints "page did not come up in 30 s", no orphaned dummy
   remains.
4. Guardian suite 37/37 + demo pass (3 new fire-and-verify tests;
   see the guardian README "Round 7 (Build 2)").

Still laptop-only (not done in the VM): hand-run watchdog with a
forced both-bad condition ("page up" + exit 0), next-cycle check
(no second start), server-task `PT0S`/`IgnoreNew` check and the
task-stop tree-kill check, and the double-click regression
(console stays open, Ctrl-C stops the server, console window
closes — the trailing prompt almost certainly does **not**
appear, Round 11 §2.2).

## Known limits

- This is still plain HTTP on the LAN. Bearer auth stops casual Wi-Fi
  neighbours from triggering restarts, but the token is visible to
  anyone who can sniff local traffic. That is acceptable for a home-LAN
  tool; TLS is out of scope for a stdlib-only page. See "LAN-only,
  rotation, and fail-closed" for the deliberate no-TLS decision and the
  rotation procedure if a leak is ever suspected.
- The guard does not cover `GET` endpoints by design (status is public).
  See "Status payload audit" for what the public payload does and does
  not contain, and when to revisit auth-everything.
- The page's Restart buttons now send the token (Round 4 — prompt +
  `sessionStorage` change implemented and VM-verified, see "Round 4
  re-verification" below). One real restart from the phone is still
  untested — that is deploy step 6, on the laptop.
- The token-file split needs "Run with highest privileges" on the
  scheduled task (and "Run as administrator" for a manual launch) only
  under the **Admin-only** ACL variant. Under the recommended
  user-only ACL (Round 5), no elevation is needed anywhere; without
  the right elevation under the Admin-only ACL, the launcher cannot
  read the token file and exits 78.
