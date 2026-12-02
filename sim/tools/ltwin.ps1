Add-Type @"
using System; using System.Text; using System.Runtime.InteropServices; using System.Collections.Generic;
public class W {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr p, EnumProc f, IntPtr l);
  [DllImport("user32.dll")] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetParent(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
  [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  public struct RECT { public int L, T, R, B; }
  public static List<IntPtr> Kids(IntPtr p) { var l = new List<IntPtr>(); EnumChildWindows(p, (h, x) => { l.Add(h); return true; }, IntPtr.Zero); return l; }
  public static string Cls(IntPtr h) { var s = new StringBuilder(256); GetClassName(h, s, 256); return s.ToString(); }
  public static string Txt(IntPtr h) { var s = new StringBuilder(256); GetWindowText(h, s, 256); return s.ToString(); }
}
"@
function Save-Window([IntPtr]$h, [string]$path) {
  Add-Type -AssemblyName System.Drawing
  $r = New-Object W+RECT; [W]::GetWindowRect($h, [ref]$r) | Out-Null
  $w = $r.R - $r.L; $hh = $r.B - $r.T
  $bmp = New-Object System.Drawing.Bitmap $w, $hh
  $g = [System.Drawing.Graphics]::FromImage($bmp); $dc = $g.GetHdc()
  [W]::PrintWindow($h, $dc, 2) | Out-Null
  $g.ReleaseHdc($dc); $g.Dispose(); $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
}
function List-Kids([IntPtr]$h) {
  foreach ($k in [W]::Kids($h)) { if ([W]::IsWindowVisible($k)) { $r = New-Object W+RECT; [W]::GetWindowRect($k,[ref]$r) | Out-Null; "{0} parent={1} cls={2} title='{3}' {4}x{5} at {6},{7}" -f $k, [W]::GetParent($k), [W]::Cls($k), [W]::Txt($k), ($r.R-$r.L), ($r.B-$r.T), $r.L, $r.T } }
}
Add-Type @"
using System; using System.Text; using System.Runtime.InteropServices; using System.Collections.Generic;
public class W2 {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc f, IntPtr l);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, string l);
  public static List<IntPtr> Tops(uint pid) { var l = new List<IntPtr>(); EnumWindows((h, x) => { uint p; GetWindowThreadProcessId(h, out p); if (p == pid) l.Add(h); return true; }, IntPtr.Zero); return l; }
}
"@
$WM_COMMAND = 0x111; $WM_SETTEXT = 0x0C; $BM_CLICK = 0xF5
function Export-Emf([System.Diagnostics.Process]$p, [IntPtr]$main, [string]$emf) {
  if (Test-Path $emf) { Remove-Item $emf -Force }
  [W]::PostMessage($main, $WM_COMMAND, [IntPtr]32940, [IntPtr]::Zero) | Out-Null
  $dlg = [IntPtr]::Zero
  for ($i = 0; $i -lt 40 -and $dlg -eq [IntPtr]::Zero; $i++) { Start-Sleep -Milliseconds 250
    foreach ($t in [W2]::Tops([uint32]$p.Id)) { if ([W]::Cls($t) -eq '#32770' -and [W]::IsWindowVisible($t)) { $dlg = $t } } }
  if ($dlg -eq [IntPtr]::Zero) { throw "save dialog not found" }
  Start-Sleep -Milliseconds 400
  $edit = $null
  foreach ($k in [W]::Kids($dlg)) { if ([W]::Cls($k) -eq 'Edit' -and [W]::IsWindowVisible($k)) { if (-not $edit) { $edit = $k } } }
  [W2]::SendMessage($edit, $WM_SETTEXT, [IntPtr]::Zero, $emf) | Out-Null
  Start-Sleep -Milliseconds 200
  $ok = $null; foreach ($k in [W]::Kids($dlg)) { if ([W]::Cls($k) -eq 'Button' -and ([W]::Txt($k) -match 'Save')) { $ok = $k } }
  [W]::PostMessage($ok, $BM_CLICK, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null
  for ($i = 0; $i -lt 40 -and -not (Test-Path $emf); $i++) { Start-Sleep -Milliseconds 250 }
  Start-Sleep -Milliseconds 500
  if (-not (Test-Path $emf)) { throw "emf not written" }
}
function Emf-ToPng([string]$emf, [string]$png, [int]$width) {
  Add-Type -AssemblyName System.Drawing
  $mf = New-Object System.Drawing.Imaging.Metafile $emf
  $h = [int]($width * $mf.Height / $mf.Width)
  $bmp = New-Object System.Drawing.Bitmap $width, $h
  $g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::White)
  $g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAliasGridFit'
  $g.DrawImage($mf, 0, 0, $width, $h); $g.Dispose(); $mf.Dispose()
  $bmp.Save($png, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
}

function Wait-Main([System.Diagnostics.Process]$p, [string]$pattern) {
  for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Milliseconds 250; $p.Refresh()
    if ($p.HasExited) { throw "LTspice exited" }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero -and $p.MainWindowTitle -match $pattern) { return $p.MainWindowHandle }
  }
  throw "main window not found (title '$($p.MainWindowTitle)')"
}
$WM_MDIACTIVATE = 0x222; $WM_MDIMAXIMIZE = 0x225
function Get-MdiClient([IntPtr]$main) { foreach ($k in [W]::Kids($main)) { if ([W]::Cls($k) -eq 'MDIClient') { return $k } } }
function Get-MdiChildren([IntPtr]$mdi) { $l = @(); foreach ($k in [W]::Kids($mdi)) { if ([W]::GetParent($k) -eq $mdi) { $l += $k } }; return $l }
