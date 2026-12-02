param([string]$asc, [string]$png, [int]$width = 6400)
. "$PSScriptRoot\ltwin.ps1"
$p = Start-Process "$env:LOCALAPPDATA\Programs\ADI\LTspice\LTspice.exe" -ArgumentList "`"$asc`"" -PassThru
try {
  $main = Wait-Main $p 'asc'
  Start-Sleep 1
  [W]::PostMessage($main, $WM_COMMAND, [IntPtr]32883, [IntPtr]::Zero) | Out-Null; Start-Sleep 1
  $emf = [IO.Path]::ChangeExtension($png, '.emf')
  Export-Emf $p $main $emf
  Emf-ToPng $emf $png $width
  "ok $png"
} finally { $p | Stop-Process -Force -ErrorAction SilentlyContinue }
