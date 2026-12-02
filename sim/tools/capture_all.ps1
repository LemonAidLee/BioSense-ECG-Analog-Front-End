# Capture LTspice's own images, one window at a time.
#   powershell -File capture_all.ps1 -benches "S4_chain_ac,S5_noise"                  # schematics
#   powershell -File capture_all.ps1 -benches "S4_chain_ac,S5_noise" -kind waveform   # waveform windows
# Bench names are file names without .asc; they are looked up under sim\benches\<group>\.
# Output: results\ltspice\schematics\<bench>_schematic.png or results\ltspice\waveforms\<bench>_waveform.png
param([string]$benches, [string]$kind = "schematic")
. "$PSScriptRoot\ltwin.ps1"
$sim  = Split-Path $PSScriptRoot
$root = Split-Path $sim
$out  = Join-Path $root ("results\ltspice\" + $(if ($kind -eq "schematic") { "schematics" } else { "waveforms" }))
New-Item -ItemType Directory -Force $out | Out-Null
if (Get-Process LTspice -ErrorAction SilentlyContinue) { throw "Close LTspice first (this script changes its print setting while it runs)." }
$ini = "$env:APPDATA\LTspice.ini"
$orig = [IO.File]::ReadAllBytes($ini)      # restored byte for byte
$done = @()
try {
  # LTspice's image export follows its print colours; switch Print Monochrome off while capturing
  $enc = [Text.Encoding]::GetEncoding(28591)
  [IO.File]::WriteAllBytes($ini, $enc.GetBytes($enc.GetString($orig).Replace('MonochromePrinting=true', 'MonochromePrinting=false')))
  foreach ($b in ($benches -split ',')) {
    $name = $b.Trim()
    $asc = Get-ChildItem (Join-Path $sim "benches") -Recurse -Filter "$name.asc" | Select-Object -First 1
    if (-not $asc) { "SKIP: $name.asc not found under sim\benches"; continue }
    if ($kind -eq "schematic") {
      $png = Join-Path $out "$name`_schematic.png"
      & "$PSScriptRoot\shot_sch.ps1" -asc $asc.FullName -png $png
    } else {
      $png = Join-Path $out "$name`_waveform.png"
      & "$PSScriptRoot\shot_wave.ps1" -asc $asc.FullName -png $png
    }
    $done += $png
  }
} finally {
  # shot_*.ps1 close only the LTspice process they started
  Start-Sleep 1
  [IO.File]::WriteAllBytes($ini, $orig)
  "restored LTspice.ini (MonochromePrinting back to its original value)"
}
Get-ChildItem $out -Filter *.emf | Remove-Item -Force
if ($done.Count) { & python (Join-Path $PSScriptRoot "trim_png.py") @done }
