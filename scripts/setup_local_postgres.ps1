$ErrorActionPreference = 'Stop'

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$localRoot = Join-Path $repoRoot '.local\postgres'
$downloads = Join-Path $repoRoot '.local\downloads'
$archiveName = 'postgresql-18.7-3-windows-x64-binaries.zip'
$archive = Join-Path $downloads $archiveName
$archiveUrl = "https://get.enterprisedb.com/postgresql/$archiveName"
$expectedHash = '94467cc84fef454fd38706fe22596065bf3deab6e45e3514e8aeae5111db6523'
$pgsqlRoot = Join-Path $localRoot 'pgsql'
$pgBin = Join-Path $pgsqlRoot 'bin'
$dataDir = Join-Path $localRoot 'data'
$envFile = Join-Path $repoRoot '.env'

New-Item -ItemType Directory -Force -Path $downloads, $localRoot | Out-Null

if (-not (Test-Path (Join-Path $pgBin 'postgres.exe'))) {
    if (-not (Test-Path $archive)) {
        Write-Host 'Downloading the PostgreSQL 18.7 Windows binaries from EDB...'
        curl.exe -L --fail --retry 2 -o $archive $archiveUrl
        if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL download failed.' }
    }
    $actualHash = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actualHash -ne $expectedHash) {
        throw "PostgreSQL archive SHA-256 mismatch. Expected $expectedHash; received $actualHash."
    }
    Write-Host 'Archive checksum verified; extracting into the ignored .local directory.'
    Expand-Archive -LiteralPath $archive -DestinationPath $localRoot -Force
}

if (-not (Test-Path $envFile)) {
    function New-LocalSecret {
        $bytes = [byte[]]::new(32)
        [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
        return [Convert]::ToHexString($bytes).ToLowerInvariant()
    }
    $adminPassword = New-LocalSecret
    $ownerPassword = New-LocalSecret
    $appPassword = New-LocalSecret
    $databaseUrl = "postgresql+psycopg://invoiceguard_app:$appPassword@127.0.0.1:55432/invoiceguard_dev"
    $migrationUrl = "postgresql+psycopg://invoiceguard_owner:$ownerPassword@127.0.0.1:55432/invoiceguard_dev"
    $testUrl = "postgresql+psycopg://invoiceguard_app:$appPassword@127.0.0.1:55432/invoiceguard_test"
    $testMigrationUrl = "postgresql+psycopg://invoiceguard_owner:$ownerPassword@127.0.0.1:55432/invoiceguard_test"
    @(
        'APP_NAME=InvoiceGuard'
        'APP_ENV=development'
        'LOG_LEVEL=INFO'
        "POSTGRES_BIN_DIR=$pgBin"
        "DATABASE_URL=$databaseUrl"
        "DATABASE_MIGRATION_URL=$migrationUrl"
        "TEST_DATABASE_URL=$testUrl"
        "TEST_MIGRATION_DATABASE_URL=$testMigrationUrl"
        "POSTGRES_ADMIN_PASSWORD=$adminPassword"
    ) | Set-Content -Encoding ascii $envFile
}

$settings = @{}
foreach ($line in Get-Content $envFile) {
    if ($line -match '^\s*([A-Z0-9_]+)=(.*)\s*$') { $settings[$Matches[1]] = $Matches[2] }
}
$required = @('POSTGRES_ADMIN_PASSWORD', 'DATABASE_URL', 'DATABASE_MIGRATION_URL', 'TEST_DATABASE_URL', 'TEST_MIGRATION_DATABASE_URL')
foreach ($key in $required) {
    if (-not $settings.ContainsKey($key) -or $settings[$key] -match 'CHANGE_ME|^$') {
        throw ".env is missing $key or still has a placeholder. Keep existing values safe and fill this setting manually."
    }
}

# The bundled libpq DLLs are visible only to this script and its child processes.
$env:PATH = "$pgBin;$env:PATH"
if (-not (Test-Path (Join-Path $dataDir 'PG_VERSION'))) {
    if ((Test-Path $dataDir) -and (Get-ChildItem -Force $dataDir | Select-Object -First 1)) {
        throw "Refusing to initialize non-empty database directory: $dataDir"
    }
    New-Item -ItemType Directory -Force -Path $dataDir | Out-Null
    $passwordFile = Join-Path $localRoot 'initdb-password.tmp'
    $settings['POSTGRES_ADMIN_PASSWORD'] | Set-Content -NoNewline -Encoding ascii $passwordFile
    try {
        & (Join-Path $pgBin 'initdb.exe') -D $dataDir -U postgres --encoding=UTF8 --auth-local=scram-sha-256 --auth-host=scram-sha-256 --pwfile=$passwordFile
        if ($LASTEXITCODE -ne 0) { throw 'initdb failed.' }
    }
    finally {
        Remove-Item -LiteralPath $passwordFile -Force -ErrorAction SilentlyContinue
    }
}
$postgresConfig = Join-Path $dataDir 'postgresql.conf'
$configText = Get-Content -Raw $postgresConfig
if ($configText -notmatch '(?m)^\s*port\s*=\s*55432\s*$') {
    Add-Content $postgresConfig "`nlisten_addresses = '127.0.0.1'`nport = 55432`ntimezone = 'UTC'"
}

$pgCtl = Join-Path $pgBin 'pg_ctl.exe'
& $pgCtl -D $dataDir status *> $null
if ($LASTEXITCODE -ne 0) {
    & $pgCtl -D $dataDir -l (Join-Path $localRoot 'server.log') -w start
    if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL failed to start. Inspect .local/postgres/server.log.' }
}

$bootstrapSql = Join-Path $localRoot 'bootstrap.sql'
$ownerPassword = [regex]::Match($settings['DATABASE_MIGRATION_URL'], '://[^:]+:([^@]+)@').Groups[1].Value
$appPassword = [regex]::Match($settings['DATABASE_URL'], '://[^:]+:([^@]+)@').Groups[1].Value
if (-not $ownerPassword -or -not $appPassword) { throw 'Unable to parse local database credentials from .env URLs.' }
@"
\o NUL
SELECT format('CREATE ROLE invoiceguard_owner LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD %L', '$ownerPassword')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'invoiceguard_owner');
\gexec
SELECT format('CREATE ROLE invoiceguard_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD %L', '$appPassword')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'invoiceguard_app');
\gexec
\o
SELECT 'CREATE DATABASE invoiceguard_dev OWNER invoiceguard_owner'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'invoiceguard_dev');
\gexec
SELECT 'CREATE DATABASE invoiceguard_test OWNER invoiceguard_owner'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'invoiceguard_test');
\gexec
\connect invoiceguard_dev
GRANT CONNECT ON DATABASE invoiceguard_dev TO invoiceguard_owner, invoiceguard_app;
GRANT USAGE ON SCHEMA public TO invoiceguard_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO invoiceguard_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO invoiceguard_app;
ALTER DEFAULT PRIVILEGES FOR ROLE invoiceguard_owner IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO invoiceguard_app;
ALTER DEFAULT PRIVILEGES FOR ROLE invoiceguard_owner IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO invoiceguard_app;
\connect invoiceguard_test
GRANT CONNECT ON DATABASE invoiceguard_test TO invoiceguard_owner, invoiceguard_app;
GRANT USAGE ON SCHEMA public TO invoiceguard_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO invoiceguard_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO invoiceguard_app;
ALTER DEFAULT PRIVILEGES FOR ROLE invoiceguard_owner IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO invoiceguard_app;
ALTER DEFAULT PRIVILEGES FOR ROLE invoiceguard_owner IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO invoiceguard_app;
"@ | Set-Content -Encoding ascii $bootstrapSql
try {
    $env:PGPASSWORD = $settings['POSTGRES_ADMIN_PASSWORD']
    & (Join-Path $pgBin 'psql.exe') -h 127.0.0.1 -p 55432 -U postgres -d postgres -v ON_ERROR_STOP=1 -f $bootstrapSql
    if ($LASTEXITCODE -ne 0) { throw 'Database role/database bootstrap failed. See the psql error above.' }
}
finally {
    Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $bootstrapSql -Force -ErrorAction SilentlyContinue
}
Write-Host 'Local PostgreSQL is ready on 127.0.0.1:55432 with invoiceguard_dev and invoiceguard_test.'
Write-Host 'Secrets are in ignored .env. PostgreSQL data is in ignored .local/postgres/data.'
