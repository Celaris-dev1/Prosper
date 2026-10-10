# Installs Prosper for the current Windows user: finds (or installs) Python, then puts a Prosper icon on the Desktop and in the Start menu.
# Click the icon: the first time it sets itself up (a small window shows progress), then it opens Prosper in your browser.
# Nothing needs administrator rights. Run it by double-clicking "Install Prosper.bat" (next to main.py).
#   -Remove   take the icons and the `prosper` command away again (your games and settings stay)
param([switch]$Remove)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
function Say([string]$text, [string]$kind = 'Information') {
    [void][System.Windows.Forms.MessageBox]::Show($text, 'Prosper', 'OK', $kind)
}

$App      = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$Launcher = Join-Path $App 'scripts\prosper_launcher.py'
$Icon     = Join-Path $App 'assets\brand\prosper.ico'
$Desktop  = [Environment]::GetFolderPath('Desktop')
$Menu     = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'
$BinDir   = Join-Path $env:LOCALAPPDATA 'Prosper\bin'
$Links    = @((Join-Path $Desktop 'Prosper.lnk'), (Join-Path $Menu 'Prosper.lnk'))

if ($Remove) {
    foreach ($l in $Links) { if (Test-Path $l) { Remove-Item $l -Force } }
    if (Test-Path $BinDir) { Remove-Item $BinDir -Recurse -Force }
    $p = [Environment]::GetEnvironmentVariable('Path', 'User')
    if ($p) { [Environment]::SetEnvironmentVariable('Path', (($p -split ';' | Where-Object { $_ -and $_ -ne $BinDir }) -join ';'), 'User') }
    Say 'Prosper icons and command removed. Your games and settings were kept.'
    exit 0
}

# A Python that is 3.11 or newer and has the tkinter window toolkit. Returns the full path to python.exe, or $null.
function Find-Python {
    $ErrorActionPreference = 'Continue'      # a probe that fails is an answer, not an error (Windows PowerShell 5.1 would otherwise stop on native stderr)
    $cands = @()
    foreach ($ver in '3.13', '3.12', '3.11') {
        try { $p = & py "-$ver" -c 'import sys; print(sys.executable)' 2>$null; if ($LASTEXITCODE -eq 0 -and $p) { $cands += $p.Trim() } } catch { }
    }
    foreach ($name in 'python', 'python3') {
        $c = Get-Command $name -ErrorAction SilentlyContinue
        if ($c -and $c.Source -notlike '*WindowsApps*') { $cands += $c.Source }       # the WindowsApps stub only opens the Store
    }
    foreach ($d in Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Programs\Python') -Directory -ErrorAction SilentlyContinue) { $cands += (Join-Path $d.FullName 'python.exe') }
    foreach ($c in @($cands | Select-Object -Unique)) {
        if (-not (Test-Path $c)) { continue }
        & $c -c 'import sys, tkinter, venv; sys.exit(0 if sys.version_info >= (3,11) else 1)' 2>$null
        if ($LASTEXITCODE -eq 0) { return $c }
    }
    return $null
}

$py = Find-Python
if (-not $py) {
    Say "Prosper needs Python, which this computer does not have yet.`n`nIt will be installed now for your user only. This takes about a minute; click OK and wait." 'Information'
    $done = $false
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        try { & winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Null; $done = $true } catch { }
    }
    if (-not $done -or -not (Find-Python)) {
        $setup = Join-Path $env:TEMP 'python-3.12-setup.exe'
        Invoke-WebRequest -UseBasicParsing 'https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe' -OutFile $setup
        Start-Process $setup -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_tcltk=1', 'Include_launcher=0' -Wait
        Remove-Item $setup -Force -ErrorAction SilentlyContinue
    }
    $py = Find-Python
}
if (-not $py) {
    Say "Prosper could not set up Python on its own.`n`nPlease install Python 3.12 from python.org (tick 'Add python.exe to PATH'), then run Install Prosper again." 'Error'
    exit 1
}

$pyw = Join-Path (Split-Path $py) 'pythonw.exe'
if (-not (Test-Path $pyw)) { $pyw = $py }

# Desktop and Start-menu icon: runs the launcher with no console window.
$sh = New-Object -ComObject WScript.Shell
foreach ($l in $Links) {
    $s = $sh.CreateShortcut($l)
    $s.TargetPath       = $pyw
    $s.Arguments        = '"' + $Launcher + '" --gui'
    $s.WorkingDirectory = $App
    $s.IconLocation     = "$Icon,0"
    $s.Description      = 'Prosper: describe a game and it gets built'
    $s.Save()
}

# `prosper` in a terminal too (for people who like one): prosper, prosper stop, prosper status, prosper logs
New-Item -ItemType Directory -Force $BinDir | Out-Null
Set-Content -Path (Join-Path $BinDir 'prosper.cmd') -Encoding ASCII -Value ('@echo off' + "`r`n" + '"' + $py + '" "' + $Launcher + '" %*')
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if (-not $userPath) { $userPath = '' }
if (($userPath -split ';') -notcontains $BinDir) {
    [Environment]::SetEnvironmentVariable('Path', ($userPath.TrimEnd(';') + ';' + $BinDir).TrimStart(';'), 'User')
}

# first run now
Start-Process -FilePath $pyw -ArgumentList ('"' + $Launcher + '" --gui') -WorkingDirectory $App
