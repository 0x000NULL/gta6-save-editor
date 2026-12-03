# Final load-test series: every page-made candidate of the last editor build, one after the other, under the lock
# screen or not. Each run is lt\cand.ps1 (load, flow listing against what was written, the game's own autosave, the
# Load Game list). The game is closed at the end.   finalseries.ps1 [name ...]   (no names = all six)
param([Parameter(ValueFromRemainingArguments)][string[]]$Only)
$sp = Split-Path $PSScriptRoot; $lt = $PSScriptRoot
$cand = 'H:\GTA6\save-backups\skip-candidates'
# the backup of the real saves as they were before the end-of-story save was added (read only; copies are loaded)
$real = 'H:\GTA6\save-backups\real-saves-20261203-before-endgame\0009000000000001\00000000-0000-0000-0000-00007952987a'
$runs = @(
  @{ n = 'final-end-lf' },
  @{ n = 'final-end-real'; beside = "$real\SARC0000~f3a9b4e1a0576c96" },   # the older manual save beside it: the edited one must win
  @{ n = 'final-ch2-real' }, @{ n = 'final-ch3-real' }, @{ n = 'final-ch4-lf' }, @{ n = 'final-ch5-lf' },
  # the layout proposed for the real saves: the end save in a free manual slot, both real saves (copies) beside it
  @{ n = 'final-end-real-slot1'; beside = "$real\SARC0000~f3a9b4e1a0576c96", "$real\SARC0015~f3ad35e1a05a7da0" })
foreach ($r in $runs) {
  if ($Only -and $Only -notcontains $r.n) { continue }
  $d = Join-Path $cand $r.n
  if (-not (Test-Path $d)) { "=== $($r.n): no such candidate, skipped"; continue }
  if ($r.beside) { & "$lt\cand.ps1" $d $r.n -Beside $r.beside } else { & "$lt\cand.ps1" $d $r.n }
}
& "$sp\livetest.ps1" close
"=== series done {0:HH:mm:ss}" -f (Get-Date)
