<#
.SYNOPSIS
  Installs the MathMark command line tool (`mathmark`) for the current user.

.DESCRIPTION
  1. Finds `uv` (https://docs.astral.sh/uv/), or installs it with Astral's official installer
     after asking you (use -Yes to skip the question, -NoBootstrap to never install it).
  2. Runs `uv tool install` so MathMark gets its own isolated environment (uv downloads a suitable
     Python if you have none). No administrator rights are needed.
  3. Puts the tool folder on your PATH (`uv tool update-shell`, skip with -NoPathUpdate).
  4. Checks that `mathmark --version` works.

  Where MathMark comes from, in this order: -Source, a `mathmark-*.whl` next to this script or in
  ..\dist\release, otherwise the package `mathmark` from the Python Package Index.

.PARAMETER Source
  What to install: a wheel file, a source folder, a URL or a package specifier (`mathmark==0.1.0`).

.PARAMETER Yes
  Do not ask before installing uv.

.PARAMETER NoBootstrap
  Fail instead of installing uv when it is missing.

.PARAMETER NoPathUpdate
  Do not change the PATH of your shell profile / user environment.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File installer\install.ps1
.EXAMPLE
  .\install.ps1 -Source C:\downloads\mathmark-0.1.0-py3-none-any.whl -Yes
#>
[CmdletBinding()]
param(
    [string]$Source,
    [switch]$Yes,
    [switch]$NoBootstrap,
    [switch]$NoPathUpdate
)

$ErrorActionPreference = "Stop"

function Write-Step($text) { Write-Host "==> $text" -ForegroundColor Cyan }
function Fail($text) { Write-Host "error: $text" -ForegroundColor Red; exit 1 }

function Find-Uv {
    $cmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    foreach ($dir in @("$env:USERPROFILE\.local\bin", "$env:USERPROFILE\.cargo\bin", "$env:LOCALAPPDATA\uv\bin")) {
        $candidate = Join-Path $dir "uv.exe"
        if (Test-Path $candidate) { return $candidate }
    }
    return $null
}

function Find-LocalWheel {
    $places = @($PSScriptRoot, (Join-Path $PSScriptRoot "..\dist\release"))
    foreach ($place in $places) {
        if (Test-Path $place) {
            $wheel = Get-ChildItem -Path $place -Filter "mathmark-*.whl" -File -ErrorAction SilentlyContinue |
                Sort-Object LastWriteTime -Descending | Select-Object -First 1
            if ($wheel) { return $wheel.FullName }
        }
    }
    return $null
}

# 1. uv ---------------------------------------------------------------------------------------
Write-Step "Looking for uv"
$uv = Find-Uv
if (-not $uv) {
    if ($NoBootstrap) { Fail "uv is not installed. Install it from https://docs.astral.sh/uv/ and run this script again." }
    Write-Host "uv (the Python tool installer MathMark uses) is not installed."
    Write-Host "It can be installed for you with Astral's official script (https://astral.sh/uv/install.ps1)."
    if (-not $Yes) {
        $answer = Read-Host "Install uv now? [Y/n]"
        if ($answer -and $answer.Trim().ToLower() -notin @("y", "yes")) { Fail "uv is required. Nothing was installed." }
    }
    Write-Step "Installing uv"
    Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
    $uv = Find-Uv
    if (-not $uv) { Fail "uv was installed but cannot be found. Open a new terminal and run this script again." }
}
Write-Host "uv: $uv"

# 2. MathMark ---------------------------------------------------------------------------------
if (-not $Source) { $Source = Find-LocalWheel }
if (-not $Source) { $Source = "mathmark" }
Write-Step "Installing MathMark from $Source"
& $uv tool install --force $Source
if ($LASTEXITCODE -ne 0) { Fail "uv could not install MathMark (exit code $LASTEXITCODE)." }

# 3. PATH -------------------------------------------------------------------------------------
$toolBin = (& $uv tool dir --bin).Trim()
if (-not $NoPathUpdate) {
    Write-Step "Making sure the tool folder is on your PATH"
    # uv reports on stderr; Windows PowerShell 5.1 would turn that into a terminating error.
    $ErrorActionPreference = "Continue"
    & $uv tool update-shell 2>&1 | ForEach-Object { Write-Host "$_" }
    $ErrorActionPreference = "Stop"
}
if (($env:PATH -split ";") -notcontains $toolBin) { $env:PATH = "$toolBin;$env:PATH" }

# 4. check ------------------------------------------------------------------------------------
Write-Step "Checking the installation"
$exe = Join-Path $toolBin "mathmark.exe"
if (-not (Test-Path $exe)) { Fail "mathmark.exe is not in $toolBin after the installation." }
& $exe --version
if ($LASTEXITCODE -ne 0) { Fail "mathmark did not start." }

Write-Host ""
Write-Host "MathMark is installed." -ForegroundColor Green
Write-Host "Open a NEW terminal if 'mathmark' is not found yet, then try:"
Write-Host "  mathmark --demo -o demo.html"
Write-Host "  mathmark --list-themes"
Write-Host "To remove it: installer\uninstall.ps1 (or: uv tool uninstall mathmark)"
