# stop-keep-the-tunnel-flow.ps1 -- stop the KTTF server by port, including
# orphans left behind when a Task Scheduler stop kills powershell.exe only.
# (Round 10, K2 -- follow-up artifact for the task-stop tree-kill check.
# Create this file if the orphan occurs; the server task stop is verified
# with the K2 commands in AUTH.md deploy step 6 first.)
$conn = Get-NetTCPConnection -State Listen -LocalPort 8421 -ErrorAction SilentlyContinue
if (-not $conn) { Write-Output "Port 8421 already quiet."; exit 0 }
$pids = $conn.OwningProcess | Select-Object -Unique
foreach ($p in $pids) {
    $proc = Get-Process -Id $p -ErrorAction SilentlyContinue
    Write-Output "Stopping $($proc.ProcessName) (PID $p) listening on 8421..."
    Stop-Process -Id $p -Force
}
Start-Sleep -Seconds 2
if (Get-NetTCPConnection -State Listen -LocalPort 8421 -ErrorAction SilentlyContinue) {
    Write-Output "STILL LISTENING on 8421 -- investigate before continuing."; exit 1
}
Write-Output "Port 8421 quiet."
