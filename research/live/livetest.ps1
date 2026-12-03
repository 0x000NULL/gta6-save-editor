# Live-test helper: parks the real saves, builds a throw-away saves folder around one story save, drives the
# game through gamectl2.ps1 (keys file, PrintWindow) and ViceConsole.run, and puts everything back. Nothing is ever
# deleted: test output is moved under H:\GTA6\save-backups\tests-<date>\.
#   livetest.ps1 begin                      park the real saves (once per session; game must be closed)
#   livetest.ps1 use <dir with 0,1,manifest> [slot folder] [version]   rebuild the test saves folder around that save
#   livetest.ps1 install <ViceHook.dll>     put a ViceHook build into the mods folder (the one there is kept under tests-<date>)
#   livetest.ps1 launch                     start the game, wait until the story flow answers
#   livetest.ps1 run "<console line>" ...   send console lines (they run when ViceConsole.run changes)
#   livetest.ps1 log [N]                    last N lines of ViceConsole.log
#   livetest.ps1 saves                      the save versions in the live folder, with their times
#   livetest.ps1 close                      close the game window and wait for the process
#   livetest.ps1 end                        move the test saves aside and put the real saves back
param([Parameter(Mandatory)][string]$cmd, [Parameter(ValueFromRemainingArguments)][string[]]$rest)
$ErrorActionPreference = 'Stop'
$base = "$env:LOCALAPPDATA\victory\data\7952987A"
$live = "$base\saves"
$sub  = '0009000000000001\00000000-0000-0000-0000-00007952987a'
$mods = "$env:LOCALAPPDATA\victory\mods"
# Always the keys-file helper (gamectl2.ps1: the emulator's keys file and PrintWindow). It needs no focus and no visible
# desktop, so it works locked, unlocked and in a remote session whose client is away. A lock test picked the
# focus-and-keys helper wrongly on 2026-12-03 (remote session, no foreground window at all, so no lock screen "in
# front"); nothing is decided by a test any more.
$g    = Join-Path $PSScriptRoot 'gamectl2.ps1'
$day  = 'H:\GTA6\save-backups\tests-20261202'
$park = "$day\parked-real-saves"

function Running { [bool](Get-Process victory -ErrorAction SilentlyContinue) }
function NeedClosed { if (Running) { throw 'the game is running: close it first' } }
function NextRun { $n = 1; while (Test-Path "$day\run-$n") { $n++ }; "$day\run-$n" }

switch ($cmd) {
  'begin' {
    NeedClosed
    if (Test-Path $park) { throw "$park exists: a test session is already open (use 'end' first)" }
    New-Item -ItemType Directory -Force $day | Out-Null
    Move-Item $live $park
    "parked the real saves at $park"
  }
  'use' {
    NeedClosed
    if (-not (Test-Path $park)) { throw "run 'begin' first" }
    $src = $rest[0]; $slot = if ($rest.Count -gt 1) { $rest[1] } else { 'SARC0015~f3ad35e1a05a7da0' }
    $ver = if ($rest.Count -gt 2) { $rest[2] } else { 'v92' }
    foreach ($f in '0', '1', 'manifest') { if (-not (Test-Path "$src\$f")) { throw "$src has no $f" } }
    if (Test-Path $live) { $r = NextRun; Move-Item $live $r; "previous test saves moved to $r" }
    New-Item -ItemType Directory -Force "$live\$sub\$slot" | Out-Null
    foreach ($d in Get-ChildItem "$park\$sub" -Directory | Where-Object Name -notlike 'SARC*') { Copy-Item $d.FullName "$live\$sub\$($d.Name)" -Recurse }
    Copy-Item $src "$live\$sub\$slot\$ver" -Recurse
    Get-ChildItem "$live\$sub" -Recurse -Filter manifest | ForEach-Object { $_.FullName.Replace("$live\$sub\", '') }
  }
  'install' {
    NeedClosed
    $src = $rest[0]; if (-not (Test-Path $src)) { throw "$src not found" }
    New-Item -ItemType Directory -Force $day | Out-Null
    $cur = Get-Item "$mods\ViceHook.dll"
    $keep = "$day\ViceHook-{0:yyyyMMdd-HHmm}.dll" -f $cur.LastWriteTime
    if (-not (Test-Path $keep)) { Copy-Item $cur.FullName $keep; "kept the installed build as $keep" }
    Copy-Item $src "$mods\ViceHook.dll" -Force
    Get-Item "$mods\ViceHook.dll" | ForEach-Object { "installed: $($_.Length) bytes, built $($_.LastWriteTime)" }
  }
  'g' { $g }   # which gamectl is in use (skiploop.ps1 asks)
  'saves' { Get-ChildItem "$live\$sub" -Recurse -Filter manifest | ForEach-Object { '{0}  {1:HH:mm:ss}' -f $_.DirectoryName.Replace("$live\$sub\", ''), $_.LastWriteTime } }
  'launch' {
    if (-not (Test-Path $park)) { throw "run 'begin' and 'use' first: refusing to launch on the real saves" }
    # The game commits about 40 GB (29 GB private + its mapped sections). On 2026-12-02 it died 60 s in with
    # os error 1450 / E_OUTOFMEMORY when only 36.7 GiB of commit was free.
    $c = (Get-Counter '\Memory\Commit Limit', '\Memory\Committed Bytes').CounterSamples.CookedValue
    $free = [math]::Round(($c[0] - $c[1]) / 1GB, 1)
    "commit headroom: $free GB"
    if ($free -lt 44 -and $rest -notcontains 'force') { throw "only $free GB of commit is free; the game needs about 40 plus margin ('launch force' overrides)" }
    Set-Content "$mods\ViceConsole.run" '# idle'
    $t0 = Get-Date; $len0 = "$(Get-Content "$mods\ViceConsole.log" -Raw -ErrorAction SilentlyContinue)".Length   # only what the log gains counts
    & $g launch
    $ok = $false
    for ($i = 0; $i -lt 45 -and -not $ok; $i++) {          # up to ~7.5 min: the game ticks only while focused
      & $g shot "$env:TEMP\lt.png" | Out-Null
      Start-Sleep 5
      if ((Get-Item "$mods\ViceHook.log").LastWriteTime -lt $t0) { continue }
      Set-Content "$mods\ViceConsole.run" "flow`n# $i"
      Start-Sleep 5
      $all = "$(Get-Content "$mods\ViceConsole.log" -Raw -ErrorAction SilentlyContinue)"; if ($all.Length -lt $len0) { $len0 = 0 }
      $tail = @($all.Substring($len0) -split "`r?`n" | Where-Object { $_ } | Select-Object -Last 6)
      $m = [regex]::Match(($tail -join "`n"), 'active nodes (\d+)')   # -match on an array does not fill $Matches
      if ($m.Success -and [int]$m.Groups[1].Value -gt 20) { $ok = $true; $tail | Select-Object -Last 3 }
    }
    if (-not $ok) { 'the flow did not answer in time'; $tail }
  }
  'run' {
    Set-Content "$mods\ViceConsole.run" ($rest -join "`n")
    & $g shot "$env:TEMP\lt.png" | Out-Null                 # focus: console lines run on the game's tick
  }
  'log' { $n = if ($rest.Count) { [int]$rest[0] } else { 30 }; Get-Content "$mods\ViceConsole.log" -Tail $n }
  'close' {
    $p = Get-Process victory -ErrorAction SilentlyContinue
    if ($p) { $p.CloseMainWindow() | Out-Null; $p.WaitForExit(90000) | Out-Null; "closed $($p.Id): exited=$($p.HasExited)" } else { 'not running' }
  }
  'end' {
    NeedClosed
    if (-not (Test-Path $park)) { throw 'no open test session' }
    if (Test-Path $live) { $r = NextRun; Move-Item $live $r; "test saves moved to $r" }
    Move-Item $park $live
    Set-Content "$mods\ViceConsole.run" '# idle'
    'real saves are back:'; Get-ChildItem "$live\$sub" -Recurse -Filter manifest | ForEach-Object { $_.FullName.Replace("$live\$sub\", '') }
  }
  default { throw "unknown command $cmd" }
}
