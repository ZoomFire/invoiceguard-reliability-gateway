$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$envFile = Join-Path $repoRoot '.env'
if (-not (Test-Path $envFile)) { throw 'Run scripts/setup_local_postgres.ps1 first.' }
$values = @{}
foreach ($line in Get-Content $envFile) {
    if ($line -match '^\s*([A-Z0-9_]+)=(.*)\s*$') { $values[$Matches[1]] = $Matches[2] }
}
$url = $values['TEST_MIGRATION_DATABASE_URL']
if ($url -notmatch '/invoiceguard_test$') { throw 'Safety check failed: this script only operates on invoiceguard_test.' }
$env:DATABASE_MIGRATION_URL = $url
Push-Location $repoRoot
try {
    & (Join-Path $repoRoot '.venv\Scripts\python.exe') -m alembic downgrade base
    if ($LASTEXITCODE -ne 0) { throw 'Test database downgrade failed.' }
    & (Join-Path $repoRoot '.venv\Scripts\python.exe') -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw 'Test database re-upgrade failed.' }
}
finally {
    Remove-Item Env:\DATABASE_MIGRATION_URL -ErrorAction SilentlyContinue
    Pop-Location
}
