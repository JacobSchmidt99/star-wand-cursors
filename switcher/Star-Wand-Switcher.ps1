# Maika's Star Wand Switcher - Windows PowerShell 5.1+ / WinForms. Pure ASCII.
$ErrorActionPreference = 'Stop'

# Relaunch in STA if needed (WinForms requires STA).
if ([Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') {
    $a = "-NoProfile -STA -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    Start-Process -FilePath "$env:WINDIR\System32\WindowsPowerShell\v1.0\powershell.exe" -ArgumentList $a -WindowStyle Minimized
    exit
}

Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()

Add-Type -Namespace MaikaWand -Name Native -MemberDefinition @'
[DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
public static extern bool SystemParametersInfoW(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
[DllImport("user32.dll")]
public static extern bool SetProcessDPIAware();
'@
try { [void][MaikaWand.Native]::SetProcessDPIAware() } catch {}

$ScriptDir  = Split-Path -Parent $PSCommandPath
$DataDir    = Join-Path $env:LOCALAPPDATA 'MaikaStarWand'
$ActiveDir  = Join-Path $DataDir 'active'
$BackupFile = Join-Path $DataDir 'backup.json'
$StateFile  = Join-Path $DataDir 'state.txt'
$CursorKey  = 'HKCU:\Control Panel\Cursors'
$SchemeKey  = 'HKCU:\Control Panel\Cursors\Schemes'
$CursorNames = @('Arrow','Help','AppStarting','Wait','Crosshair','IBeam','NWPen','No','SizeNS','SizeWE','SizeNWSE','SizeNESW','SizeAll','UpArrow','Hand','Pin','Person')

$Packs = @{
    smooth = @{ Label = "Smooth Star Wand";         Scheme = "Maika's Star Wand";         Link = 'star-wand-link.ani' }
    pixel  = @{ Label = "Stardew Pixel Star Wand";  Scheme = "Maika's Star Wand (Pixel)"; Link = 'star-wand-link.cur' }
}

function Refresh-Cursors {
    # SPI_SETCURSORS (0x0057), SPIF_UPDATEINIFILE | SPIF_SENDCHANGE (0x03)
    [void][MaikaWand.Native]::SystemParametersInfoW(0x0057, 0, [IntPtr]::Zero, 0x03)
}

function Get-CursorValues {
    $key = Get-Item -LiteralPath $CursorKey
    $out = [ordered]@{}
    foreach ($n in $key.GetValueNames()) {
        $out[$n] = [ordered]@{
            kind  = [string]$key.GetValueKind($n)
            value = $key.GetValue($n, $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
        }
    }
    return $out
}

function Save-BackupOnce {
    if (Test-Path -LiteralPath $BackupFile) { return }
    New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
    $vals = Get-CursorValues
    # Never back up our own scheme as the "original".
    $def = ''
    if ($vals.Contains('')) { $def = [string]$vals['']['value'] }
    if ($def -like "Maika's Star Wand*") { return }
    $json = ([ordered]@{ values = $vals }) | ConvertTo-Json -Depth 5
    [IO.File]::WriteAllText($BackupFile, $json, (New-Object Text.UTF8Encoding($false)))
}

function Set-CursorValue([string]$Name, $Value, [string]$Kind) {
    if ($null -eq $Value) { $Value = '' }
    $k = [Microsoft.Win32.RegistryValueKind]::String
    if ($Kind -eq 'ExpandString') { $k = [Microsoft.Win32.RegistryValueKind]::ExpandString }
    $key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Control Panel\Cursors')
    try {
        $key.SetValue($Name, [string]$Value, $k)
    } finally {
        if ($null -ne $key) { $key.Close() }
    }
}

function Apply-Pack([string]$Pack) {
    $p = $Packs[$Pack]
    $src = Join-Path $ScriptDir "cursors\$Pack"
    if (-not (Test-Path -LiteralPath $src)) { throw "Cursor pack not found: $src" }
    Save-BackupOnce
    $dst = Join-Path $ActiveDir $Pack
    New-Item -ItemType Directory -Force -Path $dst | Out-Null
    Get-ChildItem -LiteralPath $src -File | Where-Object { $_.Extension -in '.ani', '.cur' } | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination $dst -Force
    }
    $f = {
        param($name)
        $path = Join-Path $dst $name
        if (-not (Test-Path -LiteralPath $path)) { throw "Missing cursor file: $path" }
        return $path
    }
    $normal  = & $f 'star-wand-normal.ani'
    $working = & $f 'star-wand-working.ani'
    $busy    = & $f 'star-wand-busy.ani'
    $prec    = & $f 'star-wand-precision.cur'
    $text    = & $f 'star-wand-text.cur'
    $normCur = & $f 'star-wand-normal.cur'
    $move    = & $f 'star-wand-move.cur'
    $link    = & $f $p.Link
    # Scheme order: Arrow, Help, AppStarting, Wait, Crosshair, IBeam, NWPen, No,
    # SizeNS, SizeWE, SizeNWSE, SizeNESW, SizeAll, UpArrow, Hand
    $scheme = @($normal, $normal, $working, $busy, $prec, $text, $normCur, $normCur, $normCur, $normCur, $normCur, $normCur, $move, $normCur, $link)
    $map = [ordered]@{
        Arrow = $normal; Help = $normal; AppStarting = $working; Wait = $busy; Crosshair = $prec; IBeam = $text
        NWPen = $normCur; No = $normCur; SizeNS = $normCur; SizeWE = $normCur; SizeNWSE = $normCur; SizeNESW = $normCur
        SizeAll = $move; UpArrow = $normCur; Hand = $link
    }
    foreach ($k in $map.Keys) { Set-CursorValue $k $map[$k] 'String' }
    Set-CursorValue '' $p.Scheme 'String'
    $skey = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Control Panel\Cursors\Schemes')
    try {
        $skey.SetValue($p.Scheme, ($scheme -join ','), [Microsoft.Win32.RegistryValueKind]::ExpandString)
    } finally {
        if ($null -ne $skey) { $skey.Close() }
    }
    Refresh-Cursors
    [IO.File]::WriteAllText($StateFile, $Pack)
    return "Active: " + $p.Label
}

function Restore-Default {
    $restored = $false
    if (Test-Path -LiteralPath $BackupFile) {
        try {
            $b = Get-Content -LiteralPath $BackupFile -Raw | ConvertFrom-Json
            $saved = @{}
            foreach ($prop in $b.values.PSObject.Properties) { $saved[$prop.Name] = $prop.Value }
            $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Control Panel\Cursors', $true)
            try {
                foreach ($n in $key.GetValueNames()) {
                    if (-not $saved.ContainsKey($n) -and ($n -eq '' -or $CursorNames -contains $n)) {
                        $key.DeleteValue($n, $false)
                    }
                }
            } finally {
                if ($null -ne $key) { $key.Close() }
            }
            foreach ($n in $saved.Keys) { Set-CursorValue $n $saved[$n].value ([string]$saved[$n].kind) }
            $restored = $true
        } catch { $restored = $false }
    }
    if (-not $restored) {
        foreach ($n in $CursorNames) { Set-CursorValue $n '' 'String' }
        Set-CursorValue '' 'Windows Default' 'String'
    }
    Refresh-Cursors
    if (Test-Path -LiteralPath $StateFile) { Remove-Item -LiteralPath $StateFile -Force }
    if ($restored) { return "Active: Your original cursors (restored)" }
    return "Active: Windows Default"
}

function Install-Switcher {
    New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
    $same = ([IO.Path]::GetFullPath($ScriptDir).TrimEnd('\') -ieq [IO.Path]::GetFullPath($DataDir).TrimEnd('\'))
    if (-not $same) {
        foreach ($item in @('Star-Wand-Switcher.ps1', 'app-icon.ico', 'Open-Star-Wand-Switcher.bat', 'README.txt')) {
            $s = Join-Path $ScriptDir $item
            if (Test-Path -LiteralPath $s) { Copy-Item -LiteralPath $s -Destination $DataDir -Force }
        }
        foreach ($pack in 'smooth', 'pixel') {
            $d = Join-Path $DataDir "cursors\$pack"
            New-Item -ItemType Directory -Force -Path $d | Out-Null
            Copy-Item -Path (Join-Path $ScriptDir "cursors\$pack\*") -Destination $d -Force
        }
    }
    $desktop = [Environment]::GetFolderPath('Desktop')
    $lnkPath = Join-Path $desktop "Maika's Star Wand Switcher.lnk"
    $ws = New-Object -ComObject WScript.Shell
    $lnk = $ws.CreateShortcut($lnkPath)
    $lnk.TargetPath = Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $lnk.Arguments = '-NoProfile -STA -ExecutionPolicy Bypass -File "' + (Join-Path $DataDir 'Star-Wand-Switcher.ps1') + '"'
    $lnk.WindowStyle = 7
    $lnk.WorkingDirectory = $DataDir
    $ico = Join-Path $DataDir 'app-icon.ico'
    if (Test-Path -LiteralPath $ico) { $lnk.IconLocation = "$ico,0" }
    $lnk.Description = "Maika's Star Wand Switcher"
    $lnk.Save()
    return "Installed. Desktop shortcut added: Maika's Star Wand Switcher"
}

# ---------------- UI ----------------
$g = [Drawing.Graphics]::FromHwnd([IntPtr]::Zero); $S = $g.DpiX / 96.0; $g.Dispose()
function Px([int]$v) { return [int][Math]::Round($v * $S) }

$cream = [Drawing.Color]::FromArgb(255, 247, 236)
$pink  = [Drawing.Color]::FromArgb(255, 214, 230)
$pinkD = [Drawing.Color]::FromArgb(244, 166, 196)
$rose  = [Drawing.Color]::FromArgb(196, 92, 138)
$ink   = [Drawing.Color]::FromArgb(92, 62, 74)
$card  = [Drawing.Color]::FromArgb(255, 236, 243)

$form = New-Object Windows.Forms.Form
$form.Text = "Maika's Star Wand Switcher"
$form.ClientSize = New-Object Drawing.Size((Px 720), (Px 560))
$form.FormBorderStyle = 'FixedSingle'
$form.MaximizeBox = $false
$form.StartPosition = 'CenterScreen'
$form.BackColor = $cream
$form.Font = New-Object Drawing.Font('Segoe UI', 10)
$form.AutoScaleMode = 'None'
$icoPath = Join-Path $ScriptDir 'app-icon.ico'
if (Test-Path -LiteralPath $icoPath) { try { $form.Icon = New-Object Drawing.Icon($icoPath) } catch {} }

$title = New-Object Windows.Forms.Label
$title.Text = "Maika's Star Wand Switcher"
$title.Font = New-Object Drawing.Font('Segoe UI', 18, [Drawing.FontStyle]::Bold)
$title.ForeColor = $rose
$title.TextAlign = 'MiddleCenter'
$title.SetBounds((Px 0), (Px 14), (Px 720), (Px 44))
$form.Controls.Add($title)

$sub = New-Object Windows.Forms.Label
$sub.Text = "Pick a star wand. It changes right away, no restart needed."
$sub.ForeColor = $ink
$sub.TextAlign = 'MiddleCenter'
$sub.SetBounds((Px 0), (Px 58), (Px 720), (Px 26))
$form.Controls.Add($sub)

function Load-Image([string]$path) {
    $bytes = [IO.File]::ReadAllBytes($path)
    $ms = New-Object IO.MemoryStream(,$bytes)
    return [Drawing.Image]::FromStream($ms)
}

$previews = @{}
function Add-Card([string]$Pack, [int]$X, [string]$ButtonText) {
    $panel = New-Object Windows.Forms.Panel
    $panel.BackColor = $card
    $panel.SetBounds((Px $X), (Px 96), (Px 330), (Px 330))
    $form.Controls.Add($panel)

    $pic = New-Object Windows.Forms.PictureBox
    $pic.SetBounds((Px 85), (Px 14), (Px 160), (Px 160))
    $pic.BackColor = $card
    $pv = Join-Path $ScriptDir "cursors\$Pack\preview.png"
    if (Test-Path -LiteralPath $pv) {
        $img = Load-Image $pv
        $previews[$Pack] = $img
        if ($Pack -eq 'pixel') {
            $pic.Add_Paint({
                param($sender, $e)
                $im = $previews['pixel']
                $e.Graphics.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::NearestNeighbor
                $e.Graphics.PixelOffsetMode = [Drawing.Drawing2D.PixelOffsetMode]::Half
                $e.Graphics.DrawImage($im, (New-Object Drawing.Rectangle(0, 0, $sender.Width, $sender.Height)))
            })
        } else {
            $pic.Image = $img
            $pic.SizeMode = 'Zoom'
        }
    }
    $panel.Controls.Add($pic)

    $lbl = New-Object Windows.Forms.Label
    $lbl.Text = $Packs[$Pack].Label
    $lbl.Font = New-Object Drawing.Font('Segoe UI', 13, [Drawing.FontStyle]::Bold)
    $lbl.ForeColor = $ink
    $lbl.TextAlign = 'MiddleCenter'
    $lbl.SetBounds((Px 10), (Px 184), (Px 310), (Px 36))
    $panel.Controls.Add($lbl)

    $btn = New-Object Windows.Forms.Button
    $btn.Text = $ButtonText
    $btn.Font = New-Object Drawing.Font('Segoe UI', 13, [Drawing.FontStyle]::Bold)
    $btn.BackColor = $pinkD
    $btn.ForeColor = [Drawing.Color]::White
    $btn.FlatStyle = 'Flat'
    $btn.FlatAppearance.BorderSize = 0
    $btn.Cursor = [Windows.Forms.Cursors]::Hand
    $btn.SetBounds((Px 45), (Px 240), (Px 240), (Px 64))
    $btn.Tag = $Pack
    $btn.Add_Click({
        param($sender, $e)
        try { $status.Text = Apply-Pack ([string]$sender.Tag) }
        catch { $status.Text = "Could not apply: " + $_.Exception.Message }
    })
    $panel.Controls.Add($btn)
}

Add-Card 'smooth' 20 "Apply Smooth"
Add-Card 'pixel' 370 "Apply Pixel"

$restore = New-Object Windows.Forms.Button
$restore.Text = "Restore Windows Default"
$restore.Font = New-Object Drawing.Font('Segoe UI', 11, [Drawing.FontStyle]::Bold)
$restore.BackColor = $pink
$restore.ForeColor = $ink
$restore.FlatStyle = 'Flat'
$restore.FlatAppearance.BorderColor = $pinkD
$restore.SetBounds((Px 20), (Px 442), (Px 330), (Px 52))
$restore.Add_Click({
    try { $status.Text = Restore-Default }
    catch { $status.Text = "Could not restore: " + $_.Exception.Message }
})
$form.Controls.Add($restore)

$install = New-Object Windows.Forms.Button
$install.Text = "Install && Add Desktop Shortcut"
$install.Font = New-Object Drawing.Font('Segoe UI', 11, [Drawing.FontStyle]::Bold)
$install.BackColor = $pink
$install.ForeColor = $ink
$install.FlatStyle = 'Flat'
$install.FlatAppearance.BorderColor = $pinkD
$install.SetBounds((Px 370), (Px 442), (Px 330), (Px 52))
$install.Add_Click({
    try { $status.Text = Install-Switcher }
    catch { $status.Text = "Could not install: " + $_.Exception.Message }
})
$form.Controls.Add($install)

$status = New-Object Windows.Forms.Label
$status.BackColor = $pink
$status.ForeColor = $ink
$status.Font = New-Object Drawing.Font('Segoe UI', 10, [Drawing.FontStyle]::Bold)
$status.TextAlign = 'MiddleCenter'
$status.SetBounds(0, (Px 516), (Px 720), (Px 44))
$cur = 'Windows Default'
if (Test-Path -LiteralPath $StateFile) {
    $st = (Get-Content -LiteralPath $StateFile -Raw).Trim()
    if ($Packs.ContainsKey($st)) { $cur = $Packs[$st].Label }
} else {
    try {
        $d = [string](Get-Item -LiteralPath $CursorKey).GetValue('', '')
        if ($d -eq "Maika's Star Wand") { $cur = $Packs['smooth'].Label }
        elseif ($d -like "Maika's Star Wand (Pixel)*") { $cur = $Packs['pixel'].Label }
        elseif ($d) { $cur = $d }
    } catch {}
}
$status.Text = "Active: $cur"
$form.Controls.Add($status)

[void]$form.ShowDialog()
foreach ($im in $previews.Values) { $im.Dispose() }
