$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$pgRoot = Join-Path $repoRoot '.local\postgres'
$pgBin = Join-Path $pgRoot 'pgsql\bin'
$dataDir = Join-Path $pgRoot 'data'
if (-not (Test-Path (Join-Path $pgBin 'pg_ctl.exe')) -or -not (Test-Path (Join-Path $dataDir 'PG_VERSION'))) {
    Write-Host 'The workspace-local PostgreSQL cluster is not initialized.'
    exit 0
}
$env:PATH = "$pgBin;$env:PATH"
& (Join-Path $pgBin 'pg_ctl.exe') -D $dataDir -m fast -w stop
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL stop failed.' }
