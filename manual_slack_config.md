# Configuración Manual del Webhook de Slack

## Problema Identificado
El bot está funcionando correctamente en `localhost:3005`, pero Slack no puede acceder a él porque:
1. El bot está corriendo localmente
2. Slack necesita una URL pública para enviar webhooks
3. Los tests locales funcionan perfectamente

## Solución: Configurar Túnel Público

### Opción 1: Usar ngrok (Recomendado)
1. Descargar ngrok desde: https://ngrok.com/download
2. Extraer el archivo en una carpeta accesible
3. Abrir terminal y ejecutar:
   ```
   ngrok http 3005
   ```
4. Copiar la URL HTTPS que aparece (ej: `https://abc123.ngrok.io`)

### Opción 2: Usar localtunnel
1. Instalar Node.js si no está instalado
2. Ejecutar en terminal:
   ```
   npm install -g localtunnel
   lt --port 3005
   ```
3. Copiar la URL que aparece

## Configurar Slack App

1. Ir a https://api.slack.com/apps
2. Seleccionar la app "A-Precios"
3. En el menú lateral, ir a "Event Subscriptions"
4. Cambiar la "Request URL" a: `[TU_URL_PUBLICA]/slack/events`
   - Ejemplo: `https://abc123.ngrok.io/slack/events`
5. Verificar que aparezca ✅ "Verified"
6. Guardar cambios

## Verificar Configuración

1. Enviar una imagen al bot en Slack
2. Revisar los logs de Docker:
   ```
   docker logs -f price-analyzer
   ```
3. Deberías ver el procesamiento de la imagen

## Estado Actual del Bot

✅ **Funcionando correctamente:**
- Generación de PNG
- Procesamiento de imágenes
- Análisis de productos
- Verificación de firma de Slack
- Endpoints de salud

❌ **Problema:**
- Slack no puede acceder al bot (necesita URL pública)

## Logs de Prueba Exitosos

```
✅ Status Code: 200
✅ URL verification exitosa
✅ Mensaje simple procesado
✅ Evento de archivo procesado
```

El bot procesa correctamente todos los eventos cuando llegan, solo necesita ser accesible públicamente.