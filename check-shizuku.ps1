# check-shizuku.ps1 -- best-effort Shizuku status probe for KeepTheTunnelFlow.
# Runs on the laptop. Uses ADB to ask the phone whether the Shizako
# (Shizuku fork) service is up.
#
# Best-effort: a "down" result can also mean ADB is unreachable, the phone
# is asleep, or the pairing is stale. This probe has not been tested on the
# laptop yet -- treat its status as best-effort until it has.
#
# Exit codes: 0 = Shizuku service appears up
#             1 = Shizuku service appears down (device reachable)
#             2 = ADB/device problem (no device, adb missing, command failed)
# Prints one status line to stdout; KeepTheTunnelFlow shows the last line.
param(
    [string]$AdbPath = "adb"
)

$ErrorActionPreference = "Stop"

function Fail($code, $msg) {
    Write-Output $msg
    exit $code
}

# 1. adb must exist and answer.
try {
    $devices = & $AdbPath devices 2>$null
} catch {
    Fail 2 "adb not found at $AdbPath"
}
if ($LASTEXITCODE -ne 0) {
    Fail 2 "adb devices failed (exit $LASTEXITCODE)"
}

# 2. Need a device in state "device".
$deviceLines = @($devices | Where-Object { $_ -match "\sdevice$" })
if ($deviceLines.Count -eq 0) {
    Fail 2 "No ADB device connected (check Wi-Fi + Wireless debugging)"
}

# 3. Is the Shizako app process alive? If it is not running at all, the
#    Shizuku service is down (after a reboot the app is not in memory until
#    the service is started).
$pidOut = ""
try {
    $pidOut = (& $AdbPath shell pidof com.churan.shizako 2>$null) -join " "
} catch {
    $pidOut = ""
}
$pidOut = $pidOut.Trim()
if (-not $pidOut) {
    Fail 1 "Shizuku down -- Shizako app is not running"
}

# 4. Is a Shizuku service actually running inside it? dumpsys lists a
#    ServiceRecord for every running service of the package.
$services = ""
try {
    $services = (& $AdbPath shell dumpsys activity services com.churan.shizako 2>$null) -join "`n"
} catch {
    $services = ""
}
if ($services -match "ServiceRecord") {
    Write-Output "Shizuku up -- Shizako running (pid $pidOut), service present"
    exit 0
}

# App is alive but no service record found. That is the usual
# "service stopped after reboot" state.
Fail 1 "Shizuku down -- Shizako app running (pid $pidOut) but no Shizuku service found"
