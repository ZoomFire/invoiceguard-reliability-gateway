$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$pgBin = Join-Path $repoRoot '.local\postgres\pgsql\bin'
if (Test-Path $pgBin) { $env:PATH = "$pgBin;$env:PATH" }
Push-Location $repoRoot
try {
    & (Join-Path $repoRoot '.venv\Scripts\python.exe') -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
}
finally {
    Pop-Location
}
