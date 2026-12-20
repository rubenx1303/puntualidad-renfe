# Ejecuta el pipeline en local dejando lo pesado fuera de OneDrive.
#   .\run.ps1 foto        -> una foto del tiempo real de Renfe
#   .\run.ps1 compactar   -> junta las fotos en bronce
#   .\run.ps1 horario     -> descarga el horario oficial (GTFS)
#   .\run.ps1 transform   -> dbt: plata, oro y tests
#   .\run.ps1 diario      -> horario + compactar + transform
#   .\run.ps1 panel       -> abre el panel en el navegador
#
# Entorno de Python, base DuckDB y temporales de dbt van a $LocalDir (disco interno).
# La caché de descargas de uv va al disco externo si está conectado.

$LocalDir = 'C:\dev\cercanias-madrid'
$UvCache  = 'D:\dev\uv-cache'
if (-not (Test-Path 'D:\')) { $UvCache = 'C:\dev\uv-cache' }
New-Item -ItemType Directory -Force $LocalDir, $UvCache | Out-Null

$env:UV_PROJECT_ENVIRONMENT = Join-Path $LocalDir '.venv'
$env:UV_CACHE_DIR           = $UvCache
$env:UV_LINK_MODE           = 'copy'
$env:CER_DUCKDB_PATH        = Join-Path $LocalDir 'cercanias.duckdb'
$env:DBT_TARGET_PATH        = Join-Path $LocalDir 'dbt-target'
$env:DBT_LOG_PATH           = Join-Path $LocalDir 'dbt-logs'
$env:PYTHONUTF8             = '1'

Push-Location $PSScriptRoot
try {
    if ($args.Count -gt 0 -and $args[0] -eq 'panel') {
        # Panel en el navegador: http://localhost:8502  (Ctrl+C para cerrarlo)
        Start-Job { Start-Sleep 4; Start-Process 'http://localhost:8502' } | Out-Null
        uv run --group panel streamlit run app/panel.py
    } else {
        uv run --group panel cercanias @args
    }
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
