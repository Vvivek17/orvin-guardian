$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (!(Test-Path '.venv')) { python -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed' }
if (!(Test-Path 'web/dist/index.html')) {
  Push-Location web
  npm ci
  if ($LASTEXITCODE -ne 0) { throw 'npm ci failed' }
  npm run build
  if ($LASTEXITCODE -ne 0) { throw 'Web build failed' }
  Pop-Location
}
$env:PYTHONPATH = 'backend'
$portNumber = if ($env:PORT) { $env:PORT } else { '8000' }
& .\.venv\Scripts\python.exe -m uvicorn guardian.main:app --host 0.0.0.0 --port $portNumber
