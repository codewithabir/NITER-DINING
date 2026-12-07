<#
.SYNOPSIS
  Automated MySQL database backup script for NITER DINING.
.EXAMPLE
  .\scripts\backup_mysql.ps1 -DbName niter_dining -DbUser root -BackupDir F:\backups\niter_dining
#>
param(
    [string]$DbHost = "127.0.0.1",
    [string]$DbPort = "3306",
    [string]$DbName = "niter_dining",
    [string]$DbUser = "root",
    [string]$BackupDir = ".\backups"
)

if (-not (Test-Path $BackupDir)) {
    New-Item -ItemType Directory -Path $BackupDir | Out-Null
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$outFile = Join-Path $BackupDir "${DbName}_${timestamp}.sql"

Write-Host "Creating MySQL backup for '$DbName' -> $outFile"
mysqldump --host=$DbHost --port=$DbPort --user=$DbUser --password --single-transaction --routines --triggers $DbName > $outFile

if ($LASTEXITCODE -eq 0) {
    Write-Host "Backup completed successfully: $outFile" -ForegroundColor Green
} else {
    Write-Error "Backup failed with exit code $LASTEXITCODE"
}
