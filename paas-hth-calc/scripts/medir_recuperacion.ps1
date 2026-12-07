# Mide el tiempo de recuperación (P09): cuánto tarda la app en mostrar la versión esperada
# y responder 200 en /health después de que inicias el despliegue en Elastic Beanstalk.
# Uso: inicia este script JUSTO cuando le des "Implementar" a la versión v1 en la consola.
#   .\scripts\medir_recuperacion.ps1 -Url http://hth-calc-env.xxxx.us-east-2.elasticbeanstalk.com -Version v1
param(
    [Parameter(Mandatory = $true)][string]$Url,
    [string]$Version = "v1",
    [int]$MaxMinutos = 15
)

$Url = $Url.TrimEnd("/")
$inicio = Get-Date
$limite = $inicio.AddMinutes($MaxMinutos)
Write-Host "Inicio: $($inicio.ToString('HH:mm:ss'))  -  esperando 'Versión: $Version' en $Url"

while ((Get-Date) -lt $limite) {
    $estado = "sin respuesta"
    try {
        $h = Invoke-WebRequest -Uri "$Url/health" -UseBasicParsing -TimeoutSec 5
        $p = Invoke-WebRequest -Uri "$Url/" -UseBasicParsing -TimeoutSec 5
        $estado = "health $($h.StatusCode)"
        if ($h.StatusCode -eq 200 -and $p.Content -match "Versi.n: $Version") {
            $fin = Get-Date
            $seg = [math]::Round(($fin - $inicio).TotalSeconds)
            Write-Host ""
            Write-Host "Recuperado a las $($fin.ToString('HH:mm:ss')): /health 200 y la página muestra $Version"
            Write-Host "Tiempo de recuperación: $seg segundos"
            exit 0
        }
        $estado += ", versión aún distinta"
    } catch { }
    Write-Host ("{0}  {1}" -f (Get-Date -Format "HH:mm:ss"), $estado)
    Start-Sleep -Seconds 5
}

Write-Host "No se recuperó en $MaxMinutos minutos."
exit 1
