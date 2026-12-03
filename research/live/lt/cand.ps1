# Load test of one offline skip candidate, start to finish, no focus needed (works under the lock screen):
#   cand.ps1 <candidate dir holding SARC*~hash\v1\{0,1,manifest}> [tag] [-Beside <another SARC*~hash folder>]
# -Beside copies a second story save into the test folder (which one does the game open? the newest header time).
# closes the game, builds the test saves folder around the candidate, launches, lists the story flow, compares it with
# what the candidate was written with, takes control (W), waits for the game's own autosave and keeps it, takes a
# screenshot of the world and of the Load Game list, lists the flow again. The game is left running.
param([Parameter(Mandatory)][string]$Dir, [string]$Tag = (Split-Path $Dir -Leaf), [string[]]$Beside)
$sp = Split-Path $PSScriptRoot; $lt = $PSScriptRoot
$mods = "$env:LOCALAPPDATA\victory\mods"; $log = "$mods\ViceConsole.log"
$live = "$env:LOCALAPPDATA\victory\data\7952987A\saves\0009000000000001\00000000-0000-0000-0000-00007952987a"
$keep = 'H:\GTA6\save-backups\tests-20261202'
$slot = Get-ChildItem $Dir -Directory -Filter 'SARC*' | Select-Object -First 1
if (-not $slot) { throw "$Dir holds no SARC folder" }
$src = Join-Path $slot.FullName 'v1'
function T { '{0:HH:mm:ss}' -f (Get-Date) }
function Listing([string]$name, [string]$baseA, [string]$baseF) {
  & "$sp\livetest.ps1" run 'flow ctl' 'flow active 5000' 'flow finished 5000' "# $Tag $name"
  Start-Sleep 7
  $a = @(python -I -X utf8 "$sp\lt_active.py" $log "$lt\${Tag}_${name}_active.txt" $baseA)
  $f = @(python -I -X utf8 "$sp\lt_active.py" $log "$lt\${Tag}_${name}_finished.txt" $baseF finished)
  $a | Set-Content "$lt\${Tag}_${name}_active_diff.txt"; $f | Set-Content "$lt\${Tag}_${name}_finished_diff.txt"
  "  ${name}: $($a[0] -replace '^\[[^\]]*\] ', '') ($(($a | Where-Object { $_ -match '^(gone|new) ' }) -join ', '))  |  $($f[0] -replace '^\[[^\]]*\] ', '') ($(($f | Where-Object { $_ -match '^(gone|new) ' }) -join ', '))"
}
"=== $Tag  $(T)"
& "$sp\livetest.ps1" close
Start-Sleep 2
& "$sp\livetest.ps1" use $src $slot.Name 'v1' | Select-Object -Last 3
"written: $(node "$lt\written.js" $src "$lt\${Tag}_written")"
foreach ($b in $Beside) {   # copies of other story saves (read from where they are kept, never written there)
  $leaf = Split-Path $b -Leaf
  Copy-Item $b $live -Recurse
  $bv = Get-ChildItem (Join-Path $live $leaf) -Directory | Select-Object -Last 1
  "beside it: $(node "$lt\written.js" $bv.FullName "$lt\${Tag}_beside_$($leaf.Substring(0, 8))")"
}
$t0 = Get-Date
& "$sp\livetest.ps1" launch
$p = Get-Process victory -ErrorAction SilentlyContinue
if (-not $p) { "GAME GONE after launch  $(T)"; return }
"runner flag: $(python -I "$lt\runnerflag.py" $p.Id $log)  $(T)"
Listing 'load' "$lt\${Tag}_written_active.txt" "$lt\${Tag}_written_finished.txt"
"  mission in progress (34D3CFB7 active): $([bool](Select-String -Path "$lt\${Tag}_load_active.txt" -Pattern '34D3CFB7' -Quiet))"
& "$sp\gamectl2.ps1" keys w wait:2000 | Out-Null       # a key press takes control: timers only run after it
& "$sp\gamectl2.ps1" shot "$lt\${Tag}_world.png" | Out-Null
# the game's own autosave (slot SARC0015 unless the candidate sits there): wait up to 100 s for a version newer than the launch
$auto = $null
for ($i = 0; $i -lt 50 -and -not $auto; $i++) {
  # copies keep their old file times, so only a save the game wrote after the launch passes
  $auto = Get-ChildItem $live -Recurse -Filter manifest | Where-Object { $_.DirectoryName -like '*SARC*' -and $_.LastWriteTime -gt $t0 } | Sort-Object LastWriteTime | Select-Object -Last 1
  if (-not $auto) { Start-Sleep 2 }
}
if ($auto) {
  Start-Sleep 2   # let the three files land
  $k = "$keep\cand-$Tag-autosave-{0:HHmmss}" -f $auto.LastWriteTime
  if (-not (Test-Path $k)) { Copy-Item $auto.DirectoryName $k -Recurse }
  "game autosave: $($auto.DirectoryName.Replace("$live\", '')) at {0:HH:mm:ss} kept as $k" -f $auto.LastWriteTime
  "  $(node "$lt\written.js" $k "$lt\${Tag}_auto")"
  Push-Location 'C:\src\gta6-save-editor'
  node test/flowdiff.js $src $k 2>&1 | Where-Object { $_ -notmatch '^  (in progress|finished) [+-]|^Discovery |^block |^DiscoveryOrder' } | ForEach-Object { "  $("$_".Substring(0, [Math]::Min(200, "$_".Length)))" } | Select-Object -First 24
  Pop-Location
} else { "no game autosave within 100 s  $(T)" }
& "$sp\gamectl2.ps1" keys esc wait:2500 down wait:800 enter wait:2000 down wait:800 enter wait:3500 | Out-Null   # pause > Game > Load Game
& "$sp\gamectl2.ps1" shot "$lt\${Tag}_loadlist.png" | Out-Null
& "$sp\gamectl2.ps1" keys esc wait:1500 esc wait:1500 esc wait:2500 | Out-Null
if (-not (Get-Process victory -ErrorAction SilentlyContinue)) { "GAME GONE  $(T)"; return }
Listing 'later' "$lt\${Tag}_load_active.txt" "$lt\${Tag}_load_finished.txt"
"runner flag: $(python -I "$lt\runnerflag.py" $p.Id $log)"
& "$sp\livetest.ps1" saves
"=== done $Tag  $(T)"
