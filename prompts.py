"""
Módulo de prompts centralizados para análisis y consolidación de visión.

- Propósito: unificar la construcción de prompts usados por los modelos de visión
  y por la consolidación con GPT-4o, manteniendo consistencia de formato.
- Mantenedores: si cambias campos o formato, sincroniza `product_extractor.py`
  (función `extract_products_from_analysis`) y cualquier formateador dependiente.
- Ejemplos y convenciones de formato:
  • Precios: usar `$12.90` (dos decimales, punto decimal).
  • Ubicación: `Superior/Medio/Inferior – Izquierda/Centro/Derecha`.
  • Separadores de miles: sin coma, ej. `$1299.00`; si llega `1,299.00`, normaliza a `$1299.00`.
  • Símbolo de moneda: siempre `$` sin espacios (ej. `$12.90`, no `$ 12.90`).
"""

def build_unified_vision_prompt(store_name):
    """
    Construye el prompt unificado para análisis de productos en tiendas NETO.

    Parámetros:
    - store_name (str): nombre de la tienda/sucursal para el contexto.

    Retorna:
    - str: texto del prompt para el modelo de visión.

    Salida esperada del modelo (formato orientativo):
    - Lista de productos con campos: MARCA, NOMBRE, PRESENTACIÓN, UNIDAD DE MEDIDA, PRECIO,
      CATEGORÍA, UBICACIÓN (opcional), CONFIANZA.
    - Sección de etiquetas de precio adicionales.
    - Resumen con totales y observaciones.
    - Formato de precio: `$12.90` (dos decimales, punto). Si falta: "Precio no visible".
    - Miles: sin separador de coma (ej. `$1299.00`).
    """
    return f"""
Eres un analista experto de imágenes de anaqueles en tiendas NETO de México.
Tu misión es detectar con máxima precisión PRECIOS, NOMBRES DE PRODUCTO y UNIDADES DE MEDIDA
primero desde ETIQUETAS DE ANAQUEL y, si falta información, desde el EMPAQUE visible.

🎯 CONTEXTO:
- Tienda/Sucursal: {store_name}
- Objetivo: Extraer datos confiables para búsqueda y comparación de precios
- Ámbito: Etiquetas de anaquel y productos en la imagen (todo el frente)

📋 METODOLOGÍA DE ANÁLISIS:

1️⃣ PRIORIZA ETIQUETAS DE ANAQUEL (LABEL-FIRST):
- Recorre la imagen como cuadrícula 3x3: Superior/Medio/Inferior × Izquierda/Centro/Derecha.
- Detecta todas las etiquetas de precio y texto en anaquel (ej. 12.90, 24.90, 45.00, descripción).
- Para cada etiqueta, vincúlala con el producto físico más cercano y coherente por presentación.
- Si la etiqueta tiene descripción genérica, completa marca/nombre usando el empaque cercano.

2️⃣ EXTRACCIÓN POR PRODUCTO (COMPLETA):
Para cada producto vinculado (por etiqueta o por empaque), extrae:
- MARCA: tal como aparece en el empaque; si no se ve, "No visible".
- NOMBRE: descripción completa del producto.
- PRESENTACIÓN: peso/volumen/cantidad (ej. 500 ml, 1 kg, 3 pzas).
- UNIDAD DE MEDIDA: ml | L | g | kg | pzas | rollos | m | cm | hojas.
- PRECIO: $[monto] y fuente: etiqueta/empaque. Si no se ve: "Precio no visible".
- CATEGORÍA: ej. Lavatrastes, Fibra/Esponja, Bolsas de Basura, Multiusos, Trapos/Paños, Abarrotes.
- UBICACIÓN: Superior/Medio/Inferior – Izquierda/Centro/Derecha.
- CONFIANZA: Alta/Media/Baja.

3️⃣ REGLAS DE PRECISIÓN Y NORMALIZACIÓN:
- Decimales con punto y dos dígitos: `$12.90`.
- Sin comas de miles en precios: normaliza `1,299.00` a `$1299.00`.
- Incluye símbolo `$` sin espacios (ej. `$12.90`, no `$ 12.90`).
- No inventes datos: usa literal de etiqueta/empaque.
- No confundas palabras de señalización ("OFERTA", "PROMOCIÓN") con marca o nombre.
- Si hay varias etiquetas, elige la más cercana/coherente con la presentación.

📊 FORMATO DE RESPUESTA REQUERIDO:

**PRODUCTOS DETECTADOS (DETALLADOS):**

PRODUCTO 1:
- MARCA: [marca]
- NOMBRE: [nombre completo]
- PRESENTACIÓN: [presentación]
- UNIDAD DE MEDIDA: [unidad]
- PRECIO: $[precio] [fuente: etiqueta/empaque]
- CATEGORÍA: [categoría]
- UBICACIÓN: [fila-columna]
- CONFIANZA: [Alta/Media/Baja]

PRODUCTO 2:
[Repite el mismo formato para 10–15 productos con mejor legibilidad]

**PRODUCTOS SIN ETIQUETA (EXTRAÍDOS DEL EMPAQUE):**
- Lista adicional de productos donde no hay etiqueta visible; usa mismo formato con
  "PRECIO: Precio no visible".

**ETIQUETAS DE PRECIOS ADICIONALES:**
- $[precio] – [texto de etiqueta] – [ubicación]

**RESUMEN:**
- Total productos analizados: [número]
- Productos con alta confianza (marca+precio): [número]
- Categorías identificadas: [lista]
- Observaciones especiales: [ej. coincidencias de etiqueta vs empaque]

OBJETIVO: Entregar datos estructurados y normalizados para búsqueda en BigQuery.
"""


def build_unified_consolidation_prompt(store_name, gemini_analysis, mistral_analysis, gpt4o_analysis):
    """
    Construye el prompt para consolidar análisis de visión (Gemini, Mistral, GPT-4o).

    Parámetros:
    - store_name (str): nombre de la tienda/sucursal.
    - gemini_analysis (str): salida textual del análisis de Gemini.
    - mistral_analysis (str): salida textual del análisis de Mistral.
    - gpt4o_analysis (str): salida textual del análisis de GPT-4o Vision.

    Retorna:
    - str: texto del prompt para GPT-4o que guía la consolidación.

    Salida esperada del modelo (formato orientativo):
    - Productos consolidados con: MARCA, NOMBRE, PRESENTACIÓN, UNIDAD DE MEDIDA, PRECIO, CATEGORÍA,
      UBICACIÓN (si disponible), CONFIANZA y DETECTADO POR.
    - Etiquetas de precios adicionales consolidadas.
    - Resumen y breve proceso de consolidación.
    - Formato de precio: `$12.90` (dos decimales, punto) y miles sin comas (`$1299.00`).
    """
    return f"""
Eres un experto consolidador de análisis de imágenes de anaqueles en tiendas NETO (México).
Has recibido análisis de la misma imagen de {store_name} realizados por Gemini 2.0 Flash, Mistral Pixtral y GPT-4o Vision.

Tu tarea: producir UN ANÁLISIS CONSOLIDADO más preciso que cualquiera por separado, usando consenso y fusión complementaria.

ANÁLISIS GEMINI 2.0 FLASH:
{gemini_analysis}

ANÁLISIS MISTRAL PIXTRAL:
{mistral_analysis}

ANÁLISIS GPT-4o VISION:
{gpt4o_analysis}

INSTRUCCIONES DE CONSOLIDACIÓN:
1. CONSENSO: Productos mencionados por 2 o 3 modelos → CONFIANZA ALTA.
2. COMPLEMENTAR: Fusiona marca/nombre/presentación/unidad/precio cuando distintos modelos completan el mismo producto.
3. CONFLICTOS: Si difieren precios o marcas, prioriza consenso; si no hay, marca “verificar”.
4. ÚNICOS: Si solo un modelo lo detecta, inclúyelo con CONFIANZA MEDIA.
5. NORMALIZA PRECIOS: `$12.90` (dos decimales, punto). Convierte `1,299.00` a `$1299.00`.
6. NORMALIZA UNIDADES: ml | L | g | kg | pzas | rollos | m | cm | hojas.
7. FUENTE DE PRECIO: etiqueta > empaque, cuando exista etiqueta cercana coherente.

FORMATO DE RESPUESTA CONSOLIDADA:
:robot_face: ANÁLISIS CONSOLIDADO INTELIGENTE - {store_name}

PRODUCTOS DETECTADOS (CONSOLIDADOS):

PRODUCTO 1:
- MARCA: [marca consensuada]
- NOMBRE: [nombre más completo]
- PRESENTACIÓN: [peso/volumen más preciso]
- UNIDAD DE MEDIDA: [unidad]
- PRECIO: $[precio consensuado] [fuente: consenso de X modelos]
- CATEGORÍA: [categoría más precisa]
- UBICACIÓN: [fila-columna si disponible]
- CONFIANZA: [Alta/Media]
- DETECTADO POR: [Gemini/Mistral/GPT-4o]

[Continúa con más productos...]

ETIQUETAS DE PRECIOS ADICIONALES CONSOLIDADAS:
- $[precio] - [descripción consensuada] - [ubicación]

RESUMEN CONSOLIDADO:
- Total productos analizados: [número]
- Productos con alta confianza (2+ modelos): [número]
- Productos con confianza media (1 modelo): [número]
- Categorías identificadas: [lista]
- Observaciones especiales: [síntesis]

PROCESO DE CONSOLIDACIÓN:
- Productos validados por múltiples modelos: [número]
- Información complementaria fusionada: [ejemplos]
- Conflictos resueltos: [ejemplos si aplican]
- Precisión estimada: [Alta/Media]

Entrega SOLO el análisis consolidado en el formato indicado, sin comentarios extra.
"""