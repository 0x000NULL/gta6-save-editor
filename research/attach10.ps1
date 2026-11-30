# Attaches cdb (-pd) to the running game and logs which save-load checks pass (0x28d3410 path, MAC verify, decrypt).
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$cdb = 'C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe'
$proc = Get-Process victory | Select-Object -First 1
$base = [int64]($proc.Modules | Where-Object ModuleName -like 'victory-image-*' | Select-Object -First 1).BaseAddress
"pid $($proc.Id) title base 0x{0:x}" -f $base | Tee-Object "$here\attach10.txt"
$a = { param($rva) '0x{0:x}' -f ($base + $rva) }
$lines = @(
    ".logopen `"$here\cdb-save10.log`"",
    'sxi av', 'sxd *', 'sxi ld', 'sxi ct', 'sxi et',
    "bp1 $(& $a 0x28d3547) `".printf \`"==BLOBS-FOUND hdr %p data %p len %x\\n\`", @r13, @r14, @edi; gc`"",
    "bp2 $(& $a 0x28d3553) `".printf \`"==HDRHASH stored %x computed %x\\n\`", @esi, @eax; gc`"",
    "bp3 $(& $a 0x28d357d) `".printf \`"==JOAAT stored %x computed %x\\n\`", dwo(@r13+8), @eax; gc`"",
    "bp4 $(& $a 0x28d358b) `".printf \`"==SIZE-OK\\n\`"; gc`"",
    "bp5 $(& $a 0x28d35a3) `".printf \`"==PARSE al=%x\\n\`", @al; gc`"",
    "bp6 $(& $a 0x28d35b9) `".printf \`"==LOAD-ACCEPTED\\n\`"; gc`"",
    "bp7 $(& $a 0x4c11a2b) `".printf \`"==MAC-VERIFY rc %x match %x\\n\`", @eax, by(@rsi); gc`"",
    "bp8 $(& $a 0x5644da0) `".printf \`"==CTR len %x\\n\`", @r8; gc`"",
    'bl', 'g'
)
Set-Content -Path "$here\trace10.cdb" -Value $lines -Encoding ascii
$job = Start-Process -FilePath $cdb -ArgumentList @('-pd', '-p', $proc.Id, '-cf', "`"$here\trace10.cdb`"") -RedirectStandardOutput "$here\cdb-console10.txt" -NoNewWindow -PassThru
if (-not $job.WaitForExit(1800000)) { "watchdog: 30 minutes; detaching by kill (-pd)" | Tee-Object -Append "$here\attach10.txt"; $job.Kill() }
"done" | Tee-Object -Append "$here\attach10.txt"
