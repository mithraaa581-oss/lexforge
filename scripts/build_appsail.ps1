# Builds the folder "appsail_build" that you deploy to Zoho Catalyst AppSail.
#
# What it does:
#   1. Builds the React frontend (frontend/dist).
#   2. Copies the backend code and the built frontend into appsail_build/.
#   3. Installs the Python packages for LINUX (Catalyst runs Linux, your PC runs Windows).
#
# Usage (from the lexforge folder):
#   powershell -ExecutionPolicy Bypass -File scripts\build_appsail.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\build_appsail.ps1 -PythonVersion 3.9
# Use the -PythonVersion that matches the Python stack you pick in Catalyst.

param([string]$PythonVersion = "3.11")
$ErrorActionPreference = "Stop"

$root = Split-Path $PSScriptRoot -Parent
$out = Join-Path $root "appsail_build"
$python = Join-Path $root ".venv\Scripts\python.exe"

Write-Host "1/3 Building the frontend..."
Push-Location (Join-Path $root "frontend")
npm run build
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "Frontend build failed." }
Pop-Location

Write-Host "2/3 Copying files into appsail_build..."
if (Test-Path $out) { Remove-Item -Recurse -Force $out }
New-Item -ItemType Directory -Force "$out\backend", "$out\frontend" | Out-Null
Copy-Item -Recurse (Join-Path $root "backend\app") "$out\backend\app"
Copy-Item (Join-Path $root "backend\run.py") "$out\backend\run.py"
Copy-Item -Recurse (Join-Path $root "frontend\dist") "$out\frontend\dist"
Get-ChildItem -Path $out -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force

Write-Host "3/3 Installing Linux Python packages (Python $PythonVersion)..."
# Test-only packages (pytest) are left out to keep the upload small.
$prodReqs = Join-Path $env:TEMP "lexforge-requirements-prod.txt"
Get-Content (Join-Path $root "backend\requirements.txt") | Where-Object { $_ -notmatch "^\s*pytest" } | Set-Content $prodReqs
& $python -m pip install --use-feature=truststore -q `
    -r $prodReqs `
    --target "$out\backend" `
    --platform manylinux2014_x86_64 --only-binary=:all: `
    --python-version $PythonVersion --implementation cp
if ($LASTEXITCODE -ne 0) { throw "pip install failed." }

Write-Host ""
Write-Host "Done. Deploy the folder: $out"
Write-Host "Startup command for Catalyst: python3 backend/run.py"
