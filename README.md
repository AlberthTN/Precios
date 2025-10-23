
### 2. Análisis de Múltiples ImágenesEl bot mostrará progreso dinámico: "📸 Analizando imagen 1/5...", "📸 Analizando imagen 2/5...", etc.

### 3. Solo Imagen (Sin Texto)El bot pedirá que especifiques la tienda.

## 🏗️ Arquitectura del Sistema

## 📊 Funcionalidades Detalladas

### Análisis de Productos
- **Identificación**: Nombres, marcas, categorías
- **Precios**: Precios regulares, ofertas, descuentos
- **Calidad**: Evaluación de la imagen
- **Recomendaciones**: Sugerencias de compra

### Gestión de Contexto
- **Sesiones Persistentes**: Mantiene el contexto entre mensajes
- **Detección de Tiendas**: Reconoce automáticamente nombres de tiendas
- **Limpieza Inteligente**: Limpia contexto después de análisis completos

### Procesamiento Asíncrono
- **Threading**: Evita bloqueos en Flask
- **Control de Duplicados**: Previene procesamiento múltiple
- **Manejo de Errores**: Recuperación robusta de errores

## 🔍 Endpoints API

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/` | GET | Información del servicio |
| `/health` | GET | Estado de salud |
| `/slack/events` | POST | Webhook de Slack |

## 🐛 Solución de Problemas

### Error: "Invalid signature"
- Verifica que `SLACK_SIGNING_SECRET` sea correcto
- Asegúrate de que la URL del webhook sea HTTPS en producción

### Error: "Bot not responding"
- Verifica que el bot esté invitado al canal
- Revisa los permisos de la Slack App
- Confirma que el servidor esté accesible públicamente

### Error: "Google API"
- Verifica tu `GOOGLE_API_KEY`
- Confirma que tengas créditos disponibles en Google AI Studio

## 📈 Monitoreo y Logs

El bot incluye logging detallado:
- ✅ Eventos de Slack recibidos
- 📸 Procesamiento de imágenes
- 🔄 Estados de análisis
- ❌ Errores y excepciones

## 🤝 Contribuciones

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit tus cambios (`git commit -am 'Agrega nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver el archivo `LICENSE` para más detalles.

## 👨‍💻 Autor

**Tu Nombre**
- GitHub: [@tu-usuario](https://github.com/tu-usuario)
- LinkedIn: [Tu Perfil](https://linkedin.com/in/tu-perfil)

## 🙏 Agradecimientos

- Google AI Studio por Gemini 2.5 Pro
- Slack por su excelente API
- La comunidad de Python por las librerías utilizadas

---

⭐ **¡Si este proyecto te fue útil, dale una estrella!** ⭐# 🏷️ Slack Bot - Agente Analizador de Precios Neto

Un bot inteligente de Slack que utiliza **Gemini 1.5 Pro** para analizar imágenes de productos en tiendas Neto, proporcionando análisis detallados de precios, ofertas, comparaciones y almacenamiento en BigQuery.

## 🚀 Características Principales

- ✅ **Análisis Especializado de Precios**: Identifica precios exactos, ofertas y descuentos
- ✅ **Integración con Base de Datos Neto**: Conecta con `neto-cloud.agente_rebeca.tiendas_articulos_precio`
- ✅ **Búsqueda Inteligente por Tienda**: Usa números de tienda (ej: tienda 100, 339, 923)
- ✅ **Comparación de Precios**: Tolerancia ±40% para encontrar productos similares
- ✅ **Cálculo de Precios por Unidad**: Análisis de valor por ml, gr, unidad
- ✅ **Detección de Ofertas**: Identifica promociones y descuentos especiales
- ✅ **Almacenamiento en BigQuery**: Guarda análisis para reportes posteriores
- ✅ **Procesamiento de Múltiples Imágenes**: Maneja hasta 8+ imágenes simultáneamente

## 🛠️ Tecnologías Utilizadas

- **Python 3.8+**
- **Flask** - Framework web
- **Slack SDK** - Integración con Slack
- **Google AI Studio** - Gemini 1.5 Pro
- **BigQuery** - Base de datos Neto (`neto-cloud.agente_rebeca.tiendas_articulos_precio`)
- **asyncio** - Procesamiento asíncrono

## 🗂️ Estructura de Datos Neto

El agente trabaja con la tabla `neto-cloud.agente_rebeca.tiendas_articulos_precio`:

| Campo | Tipo | Descripción | Ejemplo |
|-------|------|-------------|---------|
| `FITIENDAID` | INTEGER | ID numérico de tienda | 100, 339, 923 |
| `FCTIENDA` | STRING | Nombre comercial de tienda | "NETO SENDERO APODACA" |
| `FIARTICULOID` | INTEGER | ID único del artículo | 12345 |
| `FCARTICULO` | STRING | Nombre del artículo | "BUCHANAN WHISKY 750ML" |
| `FNCOSTO` | FLOAT | Costo del producto | 650.00 |
| `FNPRECIO` | FLOAT | **Precio de venta** | 799.00 |
| `FNPRECIOBASE` | FLOAT | Precio base de referencia | 850.00 |

## 🔍 Funcionalidades de Análisis de Precios

### 1. **Identificación de Precios Exactos**
- Extrae precios de etiquetas, displays y promociones
- Identifica precios regulares vs. precios de oferta
- Detecta precios por unidad ($/kg, $/L, $/pieza)

### 2. **Búsqueda Inteligente en Base de Datos**
- Busca productos por nombre en campo `FCARTICULO`
- Filtra por rango de precios con tolerancia ±40%
- Compara precios entre diferentes tiendas Neto

### 3. **Análisis de Ofertas y Descuentos**
- Detecta promociones especiales (2x1, 3x2, etc.)
- Calcula porcentajes de descuento
- Identifica precios de liquidación

### 4. **Comparación de Precios**
- Compara precios encontrados vs. base de datos
- Identifica oportunidades de ahorro
- Sugiere mejores opciones de compra

## 📋 Requisitos Previos

1. **Cuenta de Slack** con permisos de administrador
2. **Google AI Studio API Key**
3. **Acceso a BigQuery** (tabla `neto-cloud.agente_rebeca.tiendas_articulos_precio`)
4. **Python 3.8 o superior**
5. **Slack App** configurada con los permisos necesarios

## 🔧 Instalación

### 1. Clonar el repositorio
```bash
git clone https://github.com/tu-usuario/slack-price-analyzer-neto.git
cd slack-price-analyzer-neto
```

### 2. Crear entorno virtual
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac
```

### 3. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno
Crea un archivo `.env` en la raíz del proyecto:
```env
SLACK_BOT_TOKEN=xoxb-tu-bot-token-aqui
SLACK_SIGNING_SECRET=tu-signing-secret-aqui
GOOGLE_API_KEY=tu-google-api-key-aqui
GOOGLE_APPLICATION_CREDENTIALS=path/to/bigquery-credentials.json
```

## ⚙️ Configuración de Slack App

### 1. Crear Slack App
1. Ve a [api.slack.com/apps](https://api.slack.com/apps)
2. Clic en "Create New App" → "From scratch"
3. Nombra tu app y selecciona tu workspace

### 2. Configurar Permisos (OAuth & Permissions)
Agrega estos **Bot Token Scopes**:
- `app_mentions:read`
- `channels:history`
- `chat:write`
- `files:read`
- `im:history`
- `im:read`
- `im:write`

### 3. Configurar Event Subscriptions
1. Habilita "Event Subscriptions"
2. Request URL: `https://tu-dominio.com/slack/events`
3. Suscríbete a estos eventos:
   - `app_mention`
   - `message.channels`
   - `message.im`

### 4. Instalar App en Workspace
1. Ve a "Install App"
2. Clic en "Install to Workspace"
3. Copia el **Bot User OAuth Token**

## 🚀 Ejecución

### Desarrollo Local
```bash
python slack_integration.py
```

### Producción
```bash
# Con gunicorn (recomendado)
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:3000 slack_integration:app

# O directamente
python slack_integration.py
```

## 📱 Uso del Bot

### 1. Registro de Tienda
```
Usuario: "Analizar precios tienda 339"
Bot: 🏪 Tienda registrada: Neto #339
     📊 Conectado a base de datos de precios Neto
     ✅ Listo para análisis de precios
```

### 2. Análisis de Precios con Imagen
```
Usuario: [Sube imagen de productos]
Bot: 📸 Analizando precios en imagen...
     🔍 Productos encontrados:
     
     🏷️ BUCHANAN WHISKY 750ML
     💰 Precio: $799.00
     📊 Precio base BD: $850.00
     💡 Ahorro: $51.00 (6%)
     
     🏷️ COCA COLA 600ML
     💰 Precio: $18.50
     📊 Precio base BD: $20.00
     💡 Ahorro: $1.50 (7.5%)
```

### 3. Búsqueda por Producto
```
Usuario: "Buscar precios de whisky"
Bot: 🔍 Buscando productos similares...
     
     📋 Resultados en Tienda #339:
     • BUCHANAN WHISKY 750ML - $799.00
     • JOHNNIE WALKER RED 750ML - $650.00
     • JACK DANIELS 750ML - $890.00
```

### 4. Comparación de Precios
```
Usuario: "Comparar precios entre tiendas"
Bot: 📊 Comparación de precios:
     
     BUCHANAN WHISKY 750ML:
     🏪 Tienda #100: $820.00
     🏪 Tienda #339: $799.00 ⭐ MEJOR PRECIO
     🏪 Tienda #923: $850.00
```