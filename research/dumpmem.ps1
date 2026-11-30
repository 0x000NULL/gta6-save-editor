# Reads a range of another process's memory into a file (read-only). dumpmem.ps1 <pid> <hexaddr> <hexlen> <outfile>
param([int]$ProcessId, [string]$Address, [string]$Length, [string]$Out)
Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices;
public static class Rpm {
  [DllImport("kernel32.dll", SetLastError=true)] public static extern IntPtr OpenProcess(uint a, bool i, int pid);
  [DllImport("kernel32.dll", SetLastError=true)] public static extern bool ReadProcessMemory(IntPtr h, IntPtr a, byte[] b, IntPtr n, out IntPtr r);
  [DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr h);
}
'@
$h = [Rpm]::OpenProcess(0x0010 -bor 0x0400, $false, $ProcessId)
if ($h -eq [IntPtr]::Zero) { throw "OpenProcess failed: $([Runtime.InteropServices.Marshal]::GetLastWin32Error())" }
$n = [Convert]::ToInt64($Length, 16); $buf = New-Object byte[] $n; $got = [IntPtr]::Zero
$ok = [Rpm]::ReadProcessMemory($h, [IntPtr][Convert]::ToInt64($Address, 16), $buf, [IntPtr]$n, [ref]$got)
[Rpm]::CloseHandle($h) | Out-Null
if (-not $ok) { throw "ReadProcessMemory failed: $([Runtime.InteropServices.Marshal]::GetLastWin32Error())" }
[IO.File]::WriteAllBytes($Out, $buf)
"read $got bytes -> $Out"
