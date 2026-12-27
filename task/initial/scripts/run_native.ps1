# Native run path for Gearworks (Windows): serves http://127.0.0.1:15615/
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Py = if ($env:LV_PYTHON) { $env:LV_PYTHON } else { "python" }
Set-Location $Root
& $Py scripts/serve.py --port 15615 --root $Root
