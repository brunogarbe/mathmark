<#
.SYNOPSIS
  Removes the MathMark command line tool installed by install.ps1.

.DESCRIPTION
  Runs `uv tool uninstall mathmark`. uv itself, the Python it downloaded and your PATH entry are left
  alone (they may be used by other tools); remove them with `uv self uninstall` if you want.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$cmd = Get-Command uv -ErrorAction SilentlyContinue
if (-not $cmd) {
    foreach ($dir in @("$env:USERPROFILE\.local\bin", "$env:USERPROFILE\.cargo\bin", "$env:LOCALAPPDATA\uv\bin")) {
        $candidate = Join-Path $dir "uv.exe"
        if (Test-Path $candidate) { $cmd = Get-Item $candidate; break }
    }
}
if (-not $cmd) { Write-Host "uv is not installed, so MathMark was not installed with it. Nothing to do."; exit 0 }
$uv = if ($cmd.PSObject.Properties["Source"]) { $cmd.Source } else { $cmd.FullName }

$ErrorActionPreference = "Continue"   # `uv tool list` prints "No tools installed" on stderr
$installed = & $uv tool list 2>$null | Select-String -Pattern "^mathmark\b"
$ErrorActionPreference = "Stop"
if (-not $installed) { Write-Host "MathMark is not installed as a uv tool. Nothing to do."; exit 0 }
& $uv tool uninstall mathmark
if ($LASTEXITCODE -ne 0) { Write-Host "error: could not uninstall MathMark" -ForegroundColor Red; exit 1 }
Write-Host "MathMark was removed." -ForegroundColor Green
