# Launches the title as the F1 menu does, attaches cdb (no pipe server, -pd) with capped breakpoints on the
# white-box key import (0x56451a0) and the CTR routine (0x5644da0); detaches after the story CTR call, closes the game.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$cdb = 'C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe'
$victory = 'H:\GTA6\VIctory-NVIDIA\target\release\victory.exe'
$exe = 'H:\GTA6\GTA6.Xbox.v1.0.2.1\game_scarlett_master.exe'
if (Get-Process victory -ErrorAction SilentlyContinue) { throw 'victory.exe is already running' }
Start-Process -FilePath $victory -ArgumentList @('play', "`"$exe`"", '--res', '1440', '--dlss', 'off', '--fps', '1000') -WorkingDirectory 'H:\GTA6\VIctory-NVIDIA' | Out-Null
$deadline = (Get-Date).AddMinutes(3)
while ($true) {
    foreach ($p in Get-Process victory -ErrorAction SilentlyContinue) {
        $m = $p.Modules | Where-Object ModuleName -like 'victory-image-*' | Select-Object -First 1
        if ($m) { $proc = $p; $base = [int64]$m.BaseAddress; break }
    }
    if ($proc) { break }
    if ((Get-Date) -gt $deadline) { Get-Process victory -ErrorAction SilentlyContinue | Stop-Process -Force; throw 'title not mapped within 3 minutes' }
    Start-Sleep -Milliseconds 100
}
"pid $($proc.Id) title base 0x{0:x}" -f $base | Tee-Object "$here\attach5.txt"
$a = { param($rva) '0x{0:x}' -f ($base + $rva) }
$e = $here -replace '\\', '\\'
@(
    ".logopen `"$here\cdb-save5.log`"",
    'sxi av', 'sxd *', 'sxi ld', 'sxi ct', 'sxi et', 'r $t1 = 0', 'r $t2 = 0',
    "bp1 $(& $a 0x56451a0) `"`$`$>< $e\\on-key.txt`"",
    "bp2 $(& $a 0x5644da0) `"`$`$>< $e\\on-ctr.txt`"",
    'bl', 'g'
) | Set-Content -Path "$here\trace5.cdb" -Encoding ascii
$job = Start-Process -FilePath $cdb -ArgumentList @('-pd', '-p', $proc.Id, '-cf', "`"$here\trace5.cdb`"") -RedirectStandardOutput "$here\cdb-console5.txt" -NoNewWindow -PassThru
if (-not $job.WaitForExit(480000)) { "watchdog: cdb still attached after 8 minutes; detaching by kill (-pd)" | Tee-Object -Append "$here\attach5.txt"; $job.Kill() }
Start-Sleep -Seconds 2
Get-Process victory -ErrorAction SilentlyContinue | Stop-Process -Force
"done" | Tee-Object -Append "$here\attach5.txt"
