# Changelog

Todos los cambios notables de este proyecto serán documentados en este archivo.

## [3.0.0] - 2024-01-XX - 🏷️ Transformación a Agente de Precios Neto

### 🔄 Cambios Mayores
- **Migración Completa**: Transformación de "Agente Analizador de Productos" a "Agente Analizador de Precios Neto"
- **Nueva Base de Datos**: Migración a tabla `neto-cloud.agente_rebeca.tiendas_articulos_precio`
- **Enfoque Especializado**: Análisis específico de precios en tiendas Neto

### ✨ Nuevas Características
- **Registro por Número de Tienda**: Sistema actualizado para usar IDs numéricos (ej: tienda 100, 339, 923)
- **Búsqueda Inteligente de Precios**: Filtrado por `FNPRECIO` con tolerancia ±40%
- **Comparación de Precios**: Análisis comparativo entre precios encontrados y base de datos
- **Detección de Ofertas**: Identificación automática de descuentos y promociones
- **Cálculo de Precios por Unidad**: Análisis de valor por ml, gr, unidad
- **Almacenamiento en BigQuery**: Integración completa con infraestructura Neto

### 🗂️ Estructura de Datos Actualizada
- **FITIENDAID**: ID numérico de tienda
- **FCTIENDA**: Nombre comercial de tienda  
- **FIARTICULOID**: ID único del artículo
- **FCARTICULO**: Nombre del artículo (campo principal de búsqueda)
- **FNCOSTO**: Costo del producto
- **FNPRECIO**: Precio de venta (campo principal de análisis)
- **FNPRECIOBASE**: Precio base de referencia

### 🔧 Mejoras Técnicas
- **BigQuery Client**: Actualizado para `dataset_id: "agente_rebeca"` y `table_id: "tiendas_articulos_precio"`
- **Smart Search Engine**: Adaptado para búsqueda por `FCARTICULO` y filtrado por `FNPRECIO`
- **Agent Functions**: Modificadas `get_store_info` y `generate_final_report` para usar `store_id`
- **Docker Configuration**: Actualizado servicio a `price-analyzer` con nueva URL `agprecios.tiendasnetows.com`

### 📚 Documentación
- **README Actualizado**: Nueva documentación con ejemplos específicos de análisis de precios
- **Estructura de Datos**: Documentación completa de campos de BigQuery
- **Ejemplos de Uso**: Casos de uso específicos para análisis de precios Neto

## [2.0.0] - 2024-01-XX

### ✨ Nuevas Características
- **Mensajes de Progreso Dinámicos**: El bot ahora actualiza un mensaje mostrando "Analizando imagen 1/8", "Analizando imagen 2/8", etc.
- **Procesamiento Mejorado de Múltiples Imágenes**: Manejo optimizado de hasta 8+ imágenes simultáneamente
- **Contexto Inteligente**: Sistema mejorado de gestión de contexto de usuario
- **Sesiones Persistentes**: Integración completa con Google ADK para mantener conversaciones

### 🔧 Mejoras
- **Prevención de Duplicados**: Sistema robusto para evitar procesamiento múltiple del mismo mensaje
- **División Automática de Mensajes**: Manejo inteligente de respuestas largas
- **Formato Mejorado**: Mejor presentación de resultados con emojis y estructura clara
- **Manejo de Errores**: Recuperación más robusta ante fallos

### 🐛 Correcciones
- Solucionado: Bot enviaba múltiples mensajes "analizando" durante procesamiento
- Solucionado: Respuestas prematuras antes de completar análisis de todas las imágenes
- Solucionado: Bucles infinitos durante procesamiento de múltiples imágenes
- Solucionado: Mensajes duplicados en canales concurridos

## [1.0.0] - 2024-01-XX

### ✨ Características Iniciales
- **Análisis de Productos**: Identificación de productos, precios y marcas usando Gemini 1.5 Pro
- **Integración con Slack**: Bot funcional con manejo de eventos y mensajes
- **Soporte Multi-tienda**: Reconocimiento de Walmart, Oxxo, Soriana, Chedraui, etc.
- **Procesamiento de Imágenes**: Descarga y análisis de imágenes desde Slack
- **API RESTful**: Endpoints para salud y información del servicio