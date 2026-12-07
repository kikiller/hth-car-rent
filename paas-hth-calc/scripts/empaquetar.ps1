# Crea el zip que se sube a Elastic Beanstalk.
# Uso (desde la carpeta paas-hth-calc):  .\scripts\empaquetar.ps1 v1
# Usa tar (incluido en Windows 10/11) porque Compress-Archive de Windows PowerShell
# puede guardar rutas con "\" y Elastic Beanstalk (Linux) no las reconoce.
param([Parameter(Mandatory = $true)][string]$Version)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$zip = "hth-calc-$Version.zip"
if (Test-Path $zip) { Remove-Item $zip }

tar -a -c -f $zip application.py requirements.txt Procfile templates
if ($LASTEXITCODE -ne 0) { throw "No se pudo crear $zip" }

Write-Host "Listo: $zip"
tar -t -f $zip
