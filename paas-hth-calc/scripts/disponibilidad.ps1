# Indicador de disponibilidad: hace N peticiones a /health y reporta el % de respuestas 200.
# Uso:  .\scripts\disponibilidad.ps1 -Url http://hth-calc-env.xxxx.us-east-2.elasticbeanstalk.com -N 20
param(
    [Parameter(Mandatory = $true)][string]$Url,
    [int]$N = 20,
    [double]$PausaSegundos = 1
)

$Url = $Url.TrimEnd("/")
$ok = 0
$tiempos = @()

for ($i = 1; $i -le $N; $i++) {
    $sw = [Diagnostics.Stopwatch]::StartNew()
    try {
        $r = Invoke-WebRequest -Uri "$Url/health" -UseBasicParsing -TimeoutSec 5
        $codigo = $r.StatusCode
    } catch {
        $codigo = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { "sin respuesta" }
    }
    $sw.Stop()
    $ms = [math]::Round($sw.Elapsed.TotalMilliseconds)
    $tiempos += $ms
    if ($codigo -eq 200) { $ok++ }
    Write-Host ("{0,2}/{1}  {2}  {3} ms  {4}" -f $i, $N, (Get-Date -Format "HH:mm:ss"), $ms, $codigo)
    Start-Sleep -Seconds $PausaSegundos
}

$pct = [math]::Round(100 * $ok / $N, 1)
$prom = [math]::Round(($tiempos | Measure-Object -Average).Average)
Write-Host ""
Write-Host "Respuestas 200: $ok de $N  ->  disponibilidad $pct %"
Write-Host "Tiempo promedio de respuesta: $prom ms"
