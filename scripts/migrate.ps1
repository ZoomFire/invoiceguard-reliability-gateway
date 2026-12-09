param(
    [ValidateSet('development', 'test')]
    [string]$Database = 'development'
)
$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$envFile = Join-Path $repoRoot '.env'
if (-not (Test-Path $envFile)) { throw 'Run scripts/setup_local_postgres.ps1 first.' }
$values = @{}
foreach ($line in Get-Content $envFile) {
    if ($line -match '^\s*([A-Z0-9_]+)=(.*)\s*$') { $values[$Matches[1]] = $Matches[2] }
}
$key = if ($Database -eq 'test') { 'TEST_MIGRATION_DATABASE_URL' } else { 'DATABASE_MIGRATION_URL' }
if (-not $values.ContainsKey($key)) { throw ".env is missing $key." }
$env:DATABASE_MIGRATION_URL = $values[$key]
$pgBin = Join-Path $repoRoot '.local\postgres\pgsql\bin'
if (Test-Path $pgBin) { $env:PATH = "$pgBin;$env:PATH" }
Push-Location $repoRoot
try {
    & (Join-Path $repoRoot '.venv\Scripts\python.exe') -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw "Alembic migration failed for $Database." }
}
finally {
    Remove-Item Env:\DATABASE_MIGRATION_URL -ErrorAction SilentlyContinue
    Pop-Location
}
