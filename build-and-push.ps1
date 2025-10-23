# Script para construir y subir imagen Docker del Agente de Precios Neto
# Version: 01.00.001

Write-Host "Construyendo imagen Docker del Agente de Precios Neto..." -ForegroundColor Cyan

# Verificar que Docker este ejecutandose
Write-Host "Verificando Docker..." -ForegroundColor Yellow
docker --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Docker no esta disponible" -ForegroundColor Red
    exit 1
}

# Construir la imagen
Write-Host "Construyendo imagen alberth121484/precios-py:01.00.001..." -ForegroundColor Yellow
docker build -t alberth121484/precios-py:01.00.001 .
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error al construir la imagen" -ForegroundColor Red
    exit 1
}

Write-Host "Imagen construida exitosamente" -ForegroundColor Green

# Preguntar si desea subir a Docker Hub
$upload = Read-Host "Deseas subir la imagen a Docker Hub? (y/n)"
if ($upload -eq "y" -or $upload -eq "Y") {
    Write-Host "Subiendo imagen a Docker Hub..." -ForegroundColor Yellow
    
    # Verificar login
    docker info | Select-String "Username"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Necesitas hacer login en Docker Hub primero:" -ForegroundColor Yellow
        docker login
    }
    
    # Subir imagen
    docker push alberth121484/precios-py:01.00.001
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error al subir la imagen" -ForegroundColor Red
        exit 1
    }
    
    Write-Host "Imagen subida exitosamente a Docker Hub" -ForegroundColor Green
    Write-Host "Disponible en: https://hub.docker.com/r/alberth121484/precios-py" -ForegroundColor Cyan
} else {
    Write-Host "Imagen construida localmente. No se subio a Docker Hub." -ForegroundColor Yellow
}

Write-Host "Proceso completado!" -ForegroundColor Green