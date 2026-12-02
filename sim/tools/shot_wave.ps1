param([string]$asc, [string]$png, [int]$width = 4000, [int]$maxwait = 600)
. "$PSScriptRoot\ltwin.ps1"
$log = [IO.Path]::ChangeExtension($asc, '.log'); if (Test-Path $log) { Remove-Item $log -Force }
$p = Start-Process "$env:LOCALAPPDATA\Programs\ADI\LTspice\LTspice.exe" -ArgumentList "-Run `"$asc`"" -PassThru
try {
  $main = Wait-Main $p 'asc|raw'
  # wait for the simulation to finish (log gets 'Total elapsed time')
  for ($i = 0; $i -lt $maxwait * 2; $i++) { Start-Sleep -Milliseconds 500
    if ((Test-Path $log) -and (((Get-Content $log -Raw -ErrorAction SilentlyContinue) -replace "`0", '') -match 'Total elapsed time')) { break } }
  Start-Sleep 3
  $mdi = Get-MdiClient $main
  $plot = $null; foreach ($c in (Get-MdiChildren $mdi)) { if ([W]::Txt($c) -match '\.raw') { $plot = $c } }
  if (-not $plot) { throw "waveform window not found" }
  [W]::SendMessage($mdi, $WM_MDIACTIVATE, $plot, [IntPtr]::Zero) | Out-Null
  [W]::SendMessage($mdi, $WM_MDIMAXIMIZE, $plot, [IntPtr]::Zero) | Out-Null
  [W]::ShowWindow($main, 3) | Out-Null; Start-Sleep 1
  [W]::PostMessage($main, $WM_COMMAND, [IntPtr]32776, [IntPtr]::Zero) | Out-Null; Start-Sleep 1
  $emf = [IO.Path]::ChangeExtension($png, '.emf')
  Export-Emf $p $main $emf
  Emf-ToPng $emf $png $width
  Remove-Item $emf -Force
  "ok $png"
} finally { $p | Stop-Process -Force -ErrorAction SilentlyContinue }
