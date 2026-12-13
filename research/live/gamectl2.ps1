# gamectl for a LOCKED session: same commands as research\gamectl.ps1, but nothing needs focus or the visible desktop.
#   keys go through the emulator's own scripted input (VICTORY_KEYS_FILE: a text file it reads as it grows, focus or
#   not; names Enter Esc Tab Back Up Down Left Right or one letter / digit), screenshots through PrintWindow.
#   gamectl2.ps1 launch | shot <out.png> | keys <k1> [k2 ...] (wait:ms pauses) | state
# Found during the vicerpf work, 2026-12-02: keybd_event goes to the lock screen, CopyFromScreen shows it.
param([Parameter(Mandatory)][string]$Cmd, [Parameter(ValueFromRemainingArguments)][string[]]$Rest)
$ErrorActionPreference = 'Stop'
$Exe = 'H:\GTA6\VIctory-NVIDIA\target\release\victory.exe'
$Game = 'H:\GTA6\GTA6.Xbox.v1.0.2.1\game_scarlett_master.exe'
$KeysFile = Join-Path $PSScriptRoot 'lt\keys.txt'
if ($PSVersionTable.PSEdition -eq 'Core') {   # the Win32 + System.Drawing glue below compiles cleanly on Windows PowerShell 5.1
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $PSCommandPath $Cmd @Rest; exit $LASTEXITCODE
}
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System; using System.Drawing; using System.Runtime.InteropServices;
public static class G2 {
  [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
  [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  static G2() { SetProcessDPIAware(); }
  public static Bitmap Grab(IntPtr h) {
    RECT r; GetClientRect(h, out r); int w = r.R - r.L, ht = r.B - r.T; if (w <= 0 || ht <= 0) throw new Exception("window has no client area");
    var b = new Bitmap(w, ht);
    using (var g = Graphics.FromImage(b)) { IntPtr dc = g.GetHdc(); try { PrintWindow(h, dc, 3); } finally { g.ReleaseHdc(dc); } }   // 3 = client only + full content
    return b;
  }
  // The start screen that waits for Enter is one flat dark slate colour (RGB 32,32,44): a 12x12 grid of samples.
  public static bool IsGrey(IntPtr h) {
    using (var b = Grab(h)) {
      int lo = 255, hi = 0;
      for (int i = 1; i < 13; i++) for (int j = 1; j < 13; j++) {
        Color c = b.GetPixel(b.Width * i / 13, b.Height * j / 13);
        if (Math.Abs(c.R - c.G) > 6 || Math.Abs(c.B - c.G) > 20) return false;
        lo = Math.Min(lo, c.G); hi = Math.Max(hi, c.G);
      }
      return hi - lo <= 6 && lo >= 16 && hi <= 215;
    }
  }
  public static void Shot(IntPtr h, string path) { using (var b = Grab(h)) b.Save(path); }
}
'@
function Get-GameWindow {
  $p = Get-Process victory -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
  if (-not $p) { throw 'victory is not running (or has no window yet)' }
  $p
}
$Names = @{ enter = 'Enter'; esc = 'Esc'; tab = 'Tab'; backspace = 'Back'; up = 'Up'; down = 'Down'; left = 'Left'; right = 'Right' }
function Send-Key([string]$k) {
  $n = if ($Names.ContainsKey($k)) { $Names[$k] } elseif ($k.Length -eq 1) { $k.ToUpper() } else { throw "unknown key $k" }
  Add-Content -Path $KeysFile -Value $n -Encoding ascii
}
switch ($Cmd) {
  'launch' {
    for ($i = 0; $i -lt 60 -and (Get-Process victory -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -eq 0 }); $i++) { Start-Sleep 1 }
    $started = -not (Get-Process victory -ErrorAction SilentlyContinue)
    if ($started) {
      New-Item -ItemType Directory -Force (Split-Path $KeysFile) | Out-Null
      Set-Content -Path $KeysFile -Value '' -Encoding ascii -NoNewline      # lines there before the run are skipped anyway
      # 'play' clears every VICTORY_ variable it was started with (play.rs, leftovers): a switch has to come as --set.
      # Never full screen (Ethan, 2026-12-13): the window is capped at 1280x720 so he can keep working beside it.
      Start-Process -FilePath $Exe -ArgumentList 'play', "`"$Game`"", '--res', '1440', '--dlss', 'off', '--fg-type', 'auto', '--fps', '1000', '--set', "VICTORY_KEYS_FILE=$KeysFile", '--set', 'VICTORY_WINDOW_MAX=1280x720' -WorkingDirectory (Split-Path (Split-Path (Split-Path $Exe)))
    }
    $w = $null
    for ($i = 0; $i -lt 120 -and -not $w; $i++) { try { $w = Get-GameWindow } catch { Start-Sleep 1 } }
    if (-not $w) { throw 'no game window after 120 s' }
    "window up: pid $($w.Id) '$($w.MainWindowTitle)' (keys file $KeysFile)"
    if (-not $started) { return }
    # An Enter appended before the title first polls input is skipped (the reader starts at the file's length then),
    # so Enter is sent again every 6 s for as long as the screen stays grey.
    $sent = 0
    for ($i = 0; $i -lt 150; $i++) {
      $w = Get-GameWindow
      if ([G2]::IsGrey($w.MainWindowHandle)) {
        if ($sent -ge 12) { Write-Warning 'still the grey start screen after 12 Enters'; return }
        Send-Key 'enter'; $sent++; "grey start screen: Enter sent through the keys file ($sent)"; Start-Sleep 6
      } elseif ($sent) { 'the start screen is gone'; return }
      else { Start-Sleep 2 }
    }
    if (-not $sent) { Write-Warning 'no grey start screen within 5 minutes; Enter not sent' }
  }
  'shot' { $w = Get-GameWindow; [G2]::Shot($w.MainWindowHandle, $Rest[0]); "saved $($Rest[0])" }
  'keys' {
    [void](Get-GameWindow)
    foreach ($k in $Rest) {
      if ($k -like 'wait:*') { Start-Sleep -Milliseconds ([int]$k.Substring(5)); continue }
      Send-Key $k; Start-Sleep -Milliseconds 300
    }
    "sent $($Rest -join ' ')"
  }
  'state' {
    $p = Get-Process victory -ErrorAction SilentlyContinue
    if (-not $p) { 'not running' } else { $p | Select-Object Id, StartTime, @{n = 'MB'; e = { [int]($_.WorkingSet64 / 1MB) } }, MainWindowTitle, Responding | Format-List | Out-String }
  }
  default { throw "unknown command $Cmd" }
}
