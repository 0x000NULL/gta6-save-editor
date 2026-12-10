# Runs skipdrive.py step after step against the live game until it says done or stop (or the game is gone).
# Drives the game through the keys-file helper (no focus needed). Every step's full output goes to lt\skiploop.log;
# one condensed line per step goes to stdout.   skiploop.ps1 [-Max 250] [-Minutes 28] [-Behind 30] [-Save HASH] [-Fresh]
# -Fresh: forget lt\skipstate.json first (the driver's model of an earlier run); without it the driver goes on from it.
# How a driver stop is handled (seen live 2026-12-02):
# - BEHIND: every issue says the game has not done yet what was predicted ('predicted to leave, still active',
#   'predicted to appear, absent', 'not finished yet', 'acted on but still active'). The runner spreads a port's
#   fan-out over many ticks (Hey Arnold! ~30 s, Buck Me longer): list again, up to -Behind times, and let the driver
#   re-check the same expectation. The same nodes behind on 4 listings in a row = the game will not do it by itself
#   (an undelivered text): accept, the driver then pushes the world node.
# - SOFT: a node of a non-content type 'left, not predicted' (an instant leaf such as 'characters'), or any node
#   'appeared, not reachable from anything that moved' (the world delivered a text or comms item by itself): once
#   nothing is behind any more, go on with --accept.
# - anything else (a content node moved unexpectedly, 'answered on another port', ...): stop for a person.
# RUNNER PAUSED: the runner object's flag at +0x20 was 0 while the mission Building a Life was in progress (it had
# started by itself the moment it became available, the player standing at its start) and a pass sent then was
# not applied. So the flag is read before every step and the loop stops when it is 0: never pass into a running
# mission. Building a Life is armed ('flow arm', ViceHook 0.4.0) right before the Clear Skies pass that makes it
# available: ViceHook passes it on the frame it comes on.
param([int]$Max = 250, [int]$Minutes = 28, [int]$Behind = 30, [string]$Save = '', [switch]$Fresh)
$sp = $PSScriptRoot
$mods = "$env:LOCALAPPDATA\victory\mods"
$log = "$mods\ViceConsole.log"; $run = "$mods\ViceConsole.run"
$sd = 'C:\src\gta6-save-editor\research\pso\skipdrive.py'
$g = & "$sp\livetest.ps1" g   # always gamectl2.ps1 (the keys-file helper)
$state = "$sp\lt\skipstate.json"; $full = "$sp\lt\skiploop.log"
if ($Fresh -and (Test-Path $state)) { Remove-Item $state; 'fresh: the driver starts from the game as it is now' }
$content = '35d4c724|5ccd7730|16a2ba4b|3a48571f|b5dacfe6|587765de'
# Missions that start by themselves the moment they become available (seen live: Building a Life, Home Sweet Home)
# are armed with 'flow arm' right before the pass that leads to them (live 2026-12-10: all three of the second entry
# passed, chapter 2 autosaved). Until 0.4.0 this was a burst of pass attempts behind it, one round every ~0.15 s;
# 'cycles' still sets how long the loop waits for them (about 0.27 s a cycle).
$arms = @(
  @{ after = 'flow pass 0xEA7EAE22'; nodes = @('9958F01A'); cycles = 30 },                # Clear Skies -> Building a Life
  # Tourist Trap -> Home Sweet Home (starts by itself) -> ~4.5 min -> Discharge Time (starts by itself when loaded
  # from a save) -> ~50 s -> mtl_wake, the chapter 2 opening (starts by itself; the emulator's graphics died right
  # after its cutscene on 2026-12-02, so it is passed too). 2200 rounds are about 10 minutes.
  @{ after = 'flow pass 0xC86B8CD3'; nodes = @('9FD70CAD', '553AED00', 'A03CE927'); cycles = 2200 },
  @{ after = 'flow pass 0x57992DCC'; nodes = @('9FD70CAD', '553AED00', 'A03CE927'); cycles = 2200 }
)
$last = 'A03CE927'   # once this one is passed the run is over
$burstNodes = @(); $idleLimit = 40; $gotBefore = 0; $marked = @(); $armUntil = Get-Date
$end = (Get-Date).AddMinutes($Minutes); $steps = 0; $idle = 0; $late = 0; $accept = $false; $same = 0; $lastSig = ''; $burstAt = -1; $nothing = 0
function Flag { $p = Get-Process victory -ErrorAction SilentlyContinue; if (-not $p) { return '?' }; "$(python -I "$sp\lt\runnerflag.py" $p.Id $log)".Trim() }
Set-Content $run @('flow active 5000', 'flow finished 5000')   # a fresh listing: after a stop the driver has none to read
Start-Sleep 3
while ($steps -lt $Max -and (Get-Date) -lt $end) {
  if (-not (Get-Process victory -ErrorAction SilentlyContinue)) { 'GAME GONE'; break }
  & $g shot "$env:TEMP\lt.png" | Out-Null                      # focus
  $flag = Flag
  if ($flag -eq '0') { "RUNNER PAUSED (flag 0) at {0:HH:mm:ss}: a mission has probably started; nothing more is sent" -f (Get-Date); Set-Content $run '# skiploop: runner paused'; break }
  $a = @('-I', $sd, 'step', $log, $state); if ($Save) { $a += @('--save', $Save) }; if ($accept) { $a += '--accept' }; $accept = $false
  $o = @(& python @a 2>&1 | ForEach-Object { "$_" })
  $status = $o[0]
  if ($o.Count -gt 1 -and $o[1] -match 'no new listing|older than the step|no complete flow') {
    if ($burstAt -ge 0 -and $burstNodes -contains $last) {   # a long burst is running: has it passed the last node yet?
      $all = Get-Content $log -Raw; $new = $all.Substring([Math]::Min($burstAt, $all.Length))
      if ($new -match 'nothing armed') { "ARM REFUSED: $(($new -split "`n" | Where-Object { $_ -match 'nothing armed' } | Select-Object -First 1).Trim())"; Set-Content $run '# skiploop: arm refused'; break }
      $got = @($burstNodes | Where-Object { $new -match "node 0x$_  content GUID[^\n]*\n[^\n]*calling the result handler" })
      if ($got.Count -ne $gotBefore) { $gotBefore = $got.Count; "  {0:HH:mm:ss} burst has passed: {1}" -f (Get-Date), ($got -join ', ') }
      if ($got -contains $last) {
        Start-Sleep 12   # let the port apply and the game autosave before the rest of the burst is dropped
        "DONE: $last (the chapter 2 opening) was passed; burst stopped at {0:HH:mm:ss}" -f (Get-Date)
        Set-Content $run @('flow ctl', 'flow active 5000', 'flow finished 5000', '# skiploop: done'); break
      }
    }
    if (++$idle -gt $idleLimit) { "STALL: no new listing after $idle tries: $($o[1])"; break }   # ~2 minutes without a listing (longer while a burst runs)
    Start-Sleep 2; continue
  }
  $idle = 0; $steps++
  Add-Content $full ("--- {0:HH:mm:ss} flag {1}`n{2}" -f (Get-Date), $flag, ($o -join "`n"))
  # the armed nodes' outcome: a node was passed if the console shows the handler call for it since it was armed.
  # They come on minutes apart (live 2026-12-10: 11:38:47, 11:39:36, 11:40:39), so the watch lasts until all are
  # passed or the arm's time is up, not just until the next listing.
  if ($burstAt -ge 0) {
    $all = Get-Content $log -Raw; $new = $all.Substring([Math]::Min($burstAt, $all.Length))
    foreach ($bn in $burstNodes) {
      if ($marked -notcontains $bn -and $new -match "node 0x$bn  content GUID[^\n]*\n[^\n]*calling the result handler") { $marked += $bn; "  armed: $bn passed, telling the driver: $(python -I "$sp\lt\markpassed.py" $state $bn)" }
    }
    $pend = @($burstNodes | Where-Object { $marked -notcontains $_ })
    if ($pend.Count -and (Get-Date) -lt $armUntil) { "  still armed: $($pend -join ', ') (ViceHook passes each on the frame it comes on)" }
    else { if ($pend.Count) { "  armed but not passed in time: $($pend -join ', ')" }; $burstAt = -1; $idleLimit = 40 }
    if ($burstNodes -contains $last -and $new -match "node 0x$last  content GUID[^\n]*\n[^\n]*calling the result handler") {
      "DONE: $last (the chapter 2 opening) was passed at about {0:HH:mm:ss}; the driver's own target check no longer applies" -f (Get-Date)
      Set-Content $run '# skiploop: done'; break
    }
  }
  $do = @($o | Where-Object { $_ -like 'DO *' } | ForEach-Object { ($_ -replace '\s+#.*$', '') -replace '^DO\s+', '' })
  '{0:HH:mm:ss} {1} | {2} | {3}' -f (Get-Date), $status, $o[1], ($do -join '; ')
  if ($status -match 'done') { Set-Content $run '# skiploop: done'; $o | Select-Object -Skip 1 -First 60; break }
  if ($status -match 'stop') {
    $issues = @($o | Where-Object { $_ -match '^  [0-9A-F]{8} ' })
    $more = [bool]($o | Where-Object { $_ -match '^\s+\(\d+ more\)' })   # the driver prints 40 issues at most
    $behindN = @($issues | Where-Object { $_ -match 'predicted to leave, still active|predicted to appear, absent|not finished yet|acted on but still active' })
    $soft = @($issues | Where-Object { ($_ -match '^  [0-9A-F]{8} (\S+) left, not predicted' -and $_ -notmatch "^  [0-9A-F]{8} ($content)") -or $_ -match 'appeared, not reachable from anything that moved' })
    $hard = $issues.Count - $behindN.Count - $soft.Count
    if ($issues.Count -and -not $hard) {
      $sig = ($behindN | Sort-Object) -join '|'
      if ($behindN.Count -and -not $more -and $sig -eq $lastSig) { $same++ } else { $same = 0 }
      $lastSig = $sig
      if ($same -ge 3) {
        "  behind and not moving for $($same + 1) listings, accepting: $(($behindN | ForEach-Object { $_.Trim() } | Select-Object -First 6) -join '; ')"
        $accept = $true; $late = 0; $same = 0; $lastSig = ''; continue
      }
      if (($behindN.Count -or $more) -and $late -lt $Behind) {
        $late++; "  behind the prediction ($($behindN.Count)$(if ($more) { '+' }) nodes, $($soft.Count) soft), listing again ($late of $Behind)"
        Set-Content $run @('wait 6000', 'flow active 5000', 'flow finished 5000'); continue
      }
      if (-not $behindN.Count -and -not $more) {
        "  only soft issues left, accepting: $(($soft | ForEach-Object { $_.Trim() }) -join '; ')"
        $accept = $true; $late = 0; continue
      }
    }
    # 'nothing to do': the next chain node is not there yet. Seen live after Tourist Trap: its fan-out was still
    # unfolding a minute later. List again and let the driver plan from what it sees then, up to 15 times.
    if (($o -join ' ') -match 'DIAGNOSIS nothing to do' -and $burstAt -ge 0) {   # the next step is an armed node not on yet
      "  nothing to do while $(($burstNodes | Where-Object { $marked -notcontains $_ }) -join ', ') is armed: listing again in 8 s"
      Set-Content $run @('wait 8000', 'flow active 5000', 'flow finished 5000'); $accept = $true; Start-Sleep 8; continue
    }
    if (($o -join ' ') -match 'DIAGNOSIS nothing to do' -and $nothing -lt 15) {
      $nothing++; "  nothing to do yet, listing again ($nothing of 15)"
      Set-Content $run @('wait 8000', 'flow active 5000', 'flow finished 5000'); $accept = $true; continue
    }
    Set-Content $run '# skiploop: stopped'
    $o | Select-Object -Skip 1 -First 60; break
  }
  # the driver's lines (it is called without --run so that this loop does the one write of the run file)
  $linesLine = $o | Where-Object { $_ -like 'LINES *' } | Select-Object -First 1
  if ($linesLine) {
    $L = @(($linesLine.Substring(6)) -split ' \| ')
    foreach ($arm in $arms) {
      $i = -1; for ($k = 0; $k -lt $L.Count; $k++) { if ($L[$k].StartsWith($arm.after)) { $i = $k } }
      if ($i -lt 0) { continue }
      $pre = @(if ($i) { $L[0..($i - 1)] })   # @() outside: a one-line prefix would otherwise unroll to a string
      $L = $pre + @("flow arm $($arm.nodes -join ' ')") + @($L[$i..($L.Count - 1)])
      $burstNodes = $arm.nodes; $burstAt = (Get-Item $log).Length; $idleLimit = 40 + [int]($arm.cycles / 4)
      $marked = @(); $armUntil = (Get-Date).AddSeconds($arm.cycles * 0.27)
      "  armed $($arm.nodes -join ', ') before '$($L[$i + 1])'"
      break
    }
    Set-Content $run $L
  }
  $late = 0; if ($do.Count) { $nothing = 0 }
  Start-Sleep 3
}
"loop ended: $steps steps, {0:HH:mm:ss}" -f (Get-Date)
