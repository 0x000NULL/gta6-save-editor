# Drives the game under VIctory without anyone at the keyboard.
#   gamectl.ps1 launch                 start victory.exe (no-op if it runs), wait for its window, Enter on the grey start screen
#   gamectl.ps1 shot <out.png>         focus the window and save a screenshot of it
#   gamectl.ps1 keys <k1> [k2 ...]     focus and press keys in order (names: enter esc up down left right space
#                                      backspace tab f1 f4 a-z 0-9; "wait:ms" pauses); scan codes, as games read
#   gamectl.ps1 state                  is it running, window title, working set
# The game stops ticking while unfocused, so every action focuses it first. Read-only to the game otherwise.
param([Parameter(Mandatory)][string]$Cmd, [Parameter(ValueFromRemainingArguments)][string[]]$Rest)
$ErrorActionPreference = 'Stop'
$Exe = 'H:\GTA6\VIctory-NVIDIA\target\release\victory.exe'
$Game = 'H:\GTA6\GTA6.Xbox.v1.0.2.1\game_scarlett_master.exe'
if ($PSVersionTable.PSEdition -eq 'Core') {   # the Win32 + System.Drawing glue below compiles cleanly on Windows PowerShell 5.1
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $PSCommandPath $Cmd @Rest; exit $LASTEXITCODE
}
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System; using System.Drawing; using System.Runtime.InteropServices; using System.Threading;
public static class G {
  [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] static extern bool ClientToScreen(IntPtr h, ref POINT p);
  [DllImport("user32.dll")] static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
  [DllImport("user32.dll")] static extern uint MapVirtualKey(uint code, uint type);
  [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] static extern void SwitchToThisWindow(IntPtr h, bool alt);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] static extern bool AttachThreadInput(uint a, uint b, bool attach);
  [DllImport("user32.dll")] static extern bool BringWindowToTop(IntPtr h);
  [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
  static G() { SetProcessDPIAware(); }   // window and screen coordinates in real pixels on a scaled display
  // No foreground window (a locked or remote session whose screen nobody sees) or the lock screen in front: an Alt tap
  // or a key would go to the lock screen or nowhere. Then nothing is sent; gamectl2.ps1 (keys file) is the way.
  public static bool InputSafe() {
    IntPtr f = GetForegroundWindow(); if (f == IntPtr.Zero) return false;
    uint pid; GetWindowThreadProcessId(f, out pid);
    try { string n = System.Diagnostics.Process.GetProcessById((int)pid).ProcessName; return n != "LockApp" && n != "LogonUI"; } catch { return false; }
  }
  public static bool Focus(IntPtr h) {
    if (GetForegroundWindow() == h) return true;
    if (!InputSafe()) return false;
    for (int attempt = 0; attempt < 3 && GetForegroundWindow() != h; attempt++) {
      keybd_event(0x12, 0, 0, UIntPtr.Zero); keybd_event(0x12, 0, 2, UIntPtr.Zero);   // an Alt tap lets SetForegroundWindow work
      // Windows refuses focus changes from background processes; sharing the foreground thread's input state allows it.
      uint pid; uint fg = GetWindowThreadProcessId(GetForegroundWindow(), out pid), me = GetCurrentThreadId();
      bool att = fg != me && AttachThreadInput(me, fg, true);
      ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h); SwitchToThisWindow(h, true);
      if (att) AttachThreadInput(me, fg, false);
      Thread.Sleep(300);
    }
    return GetForegroundWindow() == h;
  }
  public static void Key(byte vk, bool ext) {
    if (!InputSafe()) throw new Exception("no foreground window or the lock screen is in front: no key sent (use gamectl2.ps1)");
    byte sc = (byte)MapVirtualKey(vk, 0); uint e = ext ? 1u : 0u;
    keybd_event(vk, sc, e, UIntPtr.Zero); Thread.Sleep(90); keybd_event(vk, sc, e | 2, UIntPtr.Zero); Thread.Sleep(160);
  }
  // The start screen that waits for Enter is one flat dark slate colour: a 12x12 grid of samples, all grey and nearly equal.
  public static bool IsGrey(IntPtr h) {
    RECT r; GetClientRect(h, out r); POINT p = new POINT(); ClientToScreen(h, ref p);
    int w = r.R - r.L, ht = r.B - r.T; if (w <= 0 || ht <= 0) return false;
    using (var b = new Bitmap(w, ht)) {
      using (var g = Graphics.FromImage(b)) g.CopyFromScreen(p.X, p.Y, 0, 0, new Size(w, ht));
      int lo = 255, hi = 0;
      for (int i = 1; i < 13; i++) for (int j = 1; j < 13; j++) {
        Color c = b.GetPixel(w * i / 13, ht * j / 13);
        if (Math.Abs(c.R - c.G) > 6 || Math.Abs(c.B - c.G) > 20) return false;   // it is RGB 32,32,44: slate, not pure grey
        lo = Math.Min(lo, c.G); hi = Math.Max(hi, c.G);
      }
      return hi - lo <= 6 && lo >= 16 && hi <= 215;
    }
  }
  public static void Shot(IntPtr h, string path) {
    RECT r; GetClientRect(h, out r); POINT p = new POINT(); ClientToScreen(h, ref p);
    int w = r.R - r.L, ht = r.B - r.T; if (w <= 0 || ht <= 0) throw new Exception("window has no client area");
    using (var b = new Bitmap(w, ht)) { using (var g = Graphics.FromImage(b)) g.CopyFromScreen(p.X, p.Y, 0, 0, new Size(w, ht)); b.Save(path); }
  }
}
'@
function Get-GameWindow {
  $p = Get-Process victory -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
  if (-not $p) { throw 'victory is not running (or has no window yet)' }
  $p
}
$VK = @{ enter = 0x0D; esc = 0x1B; space = 0x20; backspace = 0x08; tab = 0x09; up = 0x26; down = 0x28; left = 0x25; right = 0x27; f1 = 0x70; f4 = 0x73; grave = 0xC0 }
switch ($Cmd) {
  'launch' {
    # a game that was just closed can linger windowless for a while: let it finish exiting first
    for ($i = 0; $i -lt 60 -and (Get-Process victory -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -eq 0 }); $i++) { Start-Sleep 1 }
    $started = -not (Get-Process victory -ErrorAction SilentlyContinue)
    if ($started) {
      Start-Process -FilePath $Exe -ArgumentList 'play', "`"$Game`"", '--res', '1440', '--dlss', 'off', '--fg-type', 'auto', '--fps', '1000' -WorkingDirectory (Split-Path (Split-Path (Split-Path $Exe)))
    }
    $w = $null
    for ($i = 0; $i -lt 120 -and -not $w; $i++) { try { $w = Get-GameWindow } catch { Start-Sleep 1 } }
    if (-not $w) { throw 'no game window after 120 s' }
    "window up: pid $($w.Id) '$($w.MainWindowTitle)'"
    if (-not $started) { return }
    # A fresh start stops on a grey screen until Enter is pressed; press it once there so the save loads.
    for ($i = 0; $i -lt 90; $i++) {
      $w = Get-GameWindow
      if ([G]::Focus($w.MainWindowHandle) -and [G]::IsGrey($w.MainWindowHandle)) { [G]::Key(0x0D, $false); 'grey start screen: pressed Enter'; return }
      Start-Sleep 2
    }
    Write-Warning 'no grey start screen within 3 minutes; Enter not pressed'
  }
  'shot' { $w = Get-GameWindow; if (-not [G]::Focus($w.MainWindowHandle)) { Write-Warning 'could not focus the game' }; Start-Sleep -Milliseconds 400; [G]::Shot($w.MainWindowHandle, $Rest[0]); "saved $($Rest[0])" }
  'keys' {
    $w = Get-GameWindow; if (-not [G]::Focus($w.MainWindowHandle)) { throw 'could not focus the game' }
    foreach ($k in $Rest) {
      if ($k -like 'wait:*') { Start-Sleep -Milliseconds ([int]$k.Substring(5)); continue }
      $v = if ($VK.ContainsKey($k)) { $VK[$k] } elseif ($k.Length -eq 1) { [int][char]$k.ToUpper() } else { throw "unknown key $k" }
      [G]::Key([byte]$v, @('up', 'down', 'left', 'right') -contains $k)
    }
    "pressed $($Rest -join ' ')"
  }
  'state' {
    $p = Get-Process victory -ErrorAction SilentlyContinue
    if (-not $p) { 'not running' } else { $p | Select-Object Id, StartTime, @{n = 'MB'; e = { [int]($_.WorkingSet64 / 1MB) } }, MainWindowTitle, Responding | Format-List | Out-String }
  }
  default { throw "unknown command $Cmd" }
}
