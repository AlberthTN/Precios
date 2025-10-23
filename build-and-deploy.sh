#!/bin/bash

# Configuración
IMAGE_NAME="alberth121484/inspector-py"
VERSION="01.00.001"
FULL_IMAGE_NAME="${IMAGE_NAME}:${VERSION}"

echo "🚀 Iniciando construcción y despliegue de Inspector Agent"
echo "=================================================="

# Construir la imagen Docker
echo "📦 Construyendo imagen Docker..."
docker build -t $FULL_IMAGE_NAME .

if [ $? -eq 0 ]; then
    echo "✅ Imagen construida exitosamente: $FULL_IMAGE_NAME"
else
    echo "❌ Error al construir la imagen"
    exit 1
fi

# Subir a Docker Hub
echo "📤 Subiendo imagen a Docker Hub..."
docker push $FULL_IMAGE_NAME

if [ $? -eq 0 ]; then
    echo "✅ Imagen subida exitosamente a Docker Hub"
else
    echo "❌ Error al subir la imagen"
    exit 1
fi

echo "🎉 Proceso completado exitosamente!"
echo "📋 Próximos pasos:"
echo "   1. Configurar las variables de entorno en Portainer"
echo "   2. Desplegar usando docker-compose.prod.yml"
echo "   3. Verificar que Traefik reconozca el servicio"
echo "   4. Probar el endpoint: https://inspector.tiendasnetows.com/health"