# start-shizuku.ps1 -- "open + attempt" start for Shizuku (Shizako fork).
# Runs on the laptop, from the KeepTheTunnelFlow restart button.
#
# This is NOT a reliable 1-click start. Be honest about that:
#   * The Shizuku start broadcast does not work on the Shizako fork, so the
#     broadcast attempt below is expected to do nothing.
#   * If the pairing is stale, the phone needs the 6-digit pairing code
#     from the phone screen -- no script can read it. Re-pair first from
#     Developer options > Wireless debugging, then run this again.
#   * Even with a fresh pairing, starting the service still needs a tap on
#     "Start service" inside the Shizako app.
#
# What this script does: try the broadcast, wait, check whether the service
# came up anyway, then open the Shizako app on the phone so the user can tap
# "Start service".
#
# Exit codes: 0 = the app was opened on the phone (the human tap is next),
#             or the service came up on its own
#             2 = ADB/device problem (no device, adb missing, app not opened)
# Prints one status line to stdout; KeepTheTunnelFlow shows it under the button.
param(
    [string]$AdbPath = "adb"
)

$ErrorActionPreference = "Stop"

function Fail($code, $msg) {
    Write-Output $msg
    exit $code
}

# 1. Need an ADB device.
try {
    $devices = & $AdbPath devices 2>$null
} catch {
    Fail 2 "adb not found at $AdbPath"
}
if ($LASTEXITCODE -ne 0) {
    Fail 2 "adb devices failed (exit $LASTEXITCODE)"
}
$deviceLines = @($devices | Where-Object { $_ -match "\sdevice$" })
if ($deviceLines.Count -eq 0) {
    Fail 2 "No ADB device connected (check Wi-Fi + Wireless debugging)"
}

# 2. Try the start broadcast (known not to work on the Shizako fork -- best effort).
& $AdbPath shell am broadcast -a moe.shizuku.privileged.api.START -p com.churan.shizako 2>$null | Out-Null
Start-Sleep -Seconds 5

# 3. Did the broadcast actually start it? Check the app process + service.
$pidOut = ""
try {
    $pidOut = (& $AdbPath shell pidof com.churan.shizako 2>$null) -join " "
} catch {
    $pidOut = ""
}
$pidOut = $pidOut.Trim()
if ($pidOut) {
    $services = ""
    try {
        $services = (& $AdbPath shell dumpsys activity services com.churan.shizako 2>$null) -join "`n"
    } catch {
        $services = ""
    }
    if ($services -match "ServiceRecord") {
        Write-Output "Shizuku service is up (the broadcast worked this time)."
        exit 0
    }
}

# 4. Open the Shizako app so the user can tap "Start service".
& $AdbPath shell monkey -p com.churan.shizako -c android.intent.category.LAUNCHER 1 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Fail 2 "Could not open the Shizako app on the phone (is it installed?)"
}
Write-Output "Opened the Shizako app on the phone. Tap 'Start service' there. If it asks for a pairing code, the pairing is stale -- re-pair from Developer options > Wireless debugging first."
exit 0
