# Creates the page file that is already configured for H: (32768 MB, fixed size) at run time, the way the Virtual
# Memory dialog does it: NtCreatePagingFile. Needs an elevated shell. Changes no setting: the registry already lists
# h:\pagefile.sys 32768 32768; Windows just never created the file. Writes what happened to addpagefile.out beside
# this script.   powershell -File addpagefile.ps1 [-Path '\??\H:\pagefile.sys'] [-MB 32768]
param([string]$Path = '\??\H:\pagefile.sys', [long]$MB = 32768)
$out = Join-Path $PSScriptRoot 'addpagefile.out'
function Limit { $c = (Get-Counter '\Memory\Commit Limit', '\Memory\Committed Bytes').CounterSamples.CookedValue; 'limit {0:N1} GiB, free {1:N1} GiB' -f ($c[0] / 1GB), (($c[0] - $c[1]) / 1GB) }
$log = @("$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $Path $MB MB", "before: $(Limit)")
try {
  Add-Type @'
using System; using System.Runtime.InteropServices;
public static class PF {
  [StructLayout(LayoutKind.Sequential)] public struct UNICODE_STRING { public ushort Length, MaximumLength; public IntPtr Buffer; }
  [DllImport("ntdll.dll")] public static extern int NtCreatePagingFile(ref UNICODE_STRING name, ref long min, ref long max, uint priority);
  [DllImport("ntdll.dll")] public static extern int RtlAdjustPrivilege(int privilege, [MarshalAs(UnmanagedType.U1)] bool enable, [MarshalAs(UnmanagedType.U1)] bool thread, [MarshalAs(UnmanagedType.U1)] out bool was);
  [DllImport("ntdll.dll")] public static extern uint RtlNtStatusToDosError(int status);
}
'@
  $say = { param($what, $st) '{0}: status 0x{1:X8}{2}' -f $what, $st, $(if ($st) { ' = ' + (New-Object ComponentModel.Win32Exception([int][PF]::RtlNtStatusToDosError($st))).Message } else { ' (ok)' }) }
  $was = $false
  $st = [PF]::RtlAdjustPrivilege(15, $true, $false, [ref]$was)   # 15 = SeCreatePagefilePrivilege
  $log += & $say 'privilege' $st
  if ($st -eq 0) {
    $u = New-Object PF+UNICODE_STRING
    $u.Buffer = [Runtime.InteropServices.Marshal]::StringToHGlobalUni($Path)
    $u.Length = $Path.Length * 2; $u.MaximumLength = $u.Length + 2
    $min = $MB * 1MB; $max = $min
    $st = [PF]::NtCreatePagingFile([ref]$u, [ref]$min, [ref]$max, 0)
    $log += & $say 'NtCreatePagingFile' $st
    [Runtime.InteropServices.Marshal]::FreeHGlobal($u.Buffer)
  }
} catch { $log += "error: $($_.Exception.Message)" }
$log += "after: $(Limit)"
$log += Get-CimInstance Win32_PageFileUsage | ForEach-Object { "in use: $($_.Name) $($_.AllocatedBaseSize) MB" }
Set-Content $out $log
$log
