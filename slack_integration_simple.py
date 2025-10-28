import os
import json
import base64
import time
import asyncio
import concurrent.futures
import uuid
import threading
import re
import traceback
from datetime import datetime
from flask import Flask, request, jsonify
from slack_sdk import WebClient
from slack_sdk.signature import SignatureVerifier
import google.generativeai as genai
from mistralai import Mistral
from openai import OpenAI
from dotenv import load_dotenv
import requests
import sys
from urllib.parse import urlparse
# sys.path.append('/app')  # Comentado para evitar conflictos en entorno local
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from bigquery_client import BigQueryClient
from price_calculator import PriceCalculator, calculate_product_prices
from price_label_detector import PriceLabelDetector
from product_extractor import extract_products_from_analysis
from enhanced_search_engine import EnhancedSearchEngine
from price_comparison_formatter import create_price_comparison
# Prompts centralizados: edita `prompts.py` para ajustar formato y texto
from prompts import build_unified_vision_prompt, build_unified_consolidation_prompt
# Importar nueva funcionalidad de tabla PNG
from table_response_generator import TableResponseGenerator, send_analysis_as_table
# Importar endpoint de diagnóstico
from diagnostic_endpoint import create_diagnostic_endpoint
# Importar sistema de monitoreo en tiempo real
from monitoring_dashboard import create_monitoring_endpoints, get_monitor

# Cargar variables de entorno
load_dotenv()

# Helper para detectar variables con nombres alternativos
def _get_env_any(*names):
    for n in names:
        v = os.getenv(n)
        if v and str(v).strip():
            print(f"ℹ️ Variable de entorno detectada: {n}")
            return v
    return None

# Configuración de Slack
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
SLACK_SIGNING_SECRET = os.getenv("SLACK_SIGNING_SECRET")

if not SLACK_BOT_TOKEN or not SLACK_SIGNING_SECRET:
    raise ValueError("❌ Faltan credenciales de Slack en .env")

# Configurar Google/Gemini API (acepta múltiples nombres)
# Antes: gemini_api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
# Ahora aceptamos variantes comunes usadas en despliegues
gemini_api_key = _get_env_any("GOOGLE_API_KEY", "GEMINI_API_KEY", "GOOGLE_AI_API_KEY", "GEMINI_TOKEN", "GOOGLE_API_TOKEN")
GEMINI_ENABLED = bool(gemini_api_key)
if GEMINI_ENABLED:
    genai.configure(api_key=gemini_api_key)
else:
    print("⚠️ Gemini/Google API key no configurada; se desactiva Gemini.")

# Configurar Mistral AI (acepta múltiples nombres)
# Antes: mistral_api_key = os.getenv("MISTRAL_API_KEY")
mistral_api_key = _get_env_any("MISTRAL_API_KEY", "MISTRAL_TOKEN")
MISTRAL_ENABLED = bool(mistral_api_key)
mistral_client = Mistral(api_key=mistral_api_key) if MISTRAL_ENABLED else None
if not MISTRAL_ENABLED:
    print("⚠️ Mistral API key no configurada; se desactiva Mistral.")

# Configurar OpenAI GPT-4o Vision (acepta múltiples nombres)
# Antes: openai_api_key = os.getenv("OPENAI_API_KEY")
openai_api_key = _get_env_any("OPENAI_API_KEY", "OPENAI_KEY", "OPENAI_TOKEN")
OPENAI_ENABLED = bool(openai_api_key)
openai_client = OpenAI(api_key=openai_api_key) if OPENAI_ENABLED else None
if not OPENAI_ENABLED:
    print("⚠️ OpenAI API key no configurada; se desactiva GPT-4o.")

# Initialize BigQuery client
try:
    bq_client = BigQueryClient()
    print("✅ BigQuery client initialized successfully")
except Exception as e:
    print(f"⚠️ Warning: BigQuery client initialization failed: {e}")
    bq_client = None

# Inicializar clientes
slack_client = WebClient(token=SLACK_BOT_TOKEN)
signature_verifier = SignatureVerifier(SLACK_SIGNING_SECRET)

# Inicializar generador de tablas PNG
table_generator = TableResponseGenerator(slack_client)
print("✅ Generador de tablas PNG inicializado")

# Inicializar detector de etiquetas de precios
price_label_detector = PriceLabelDetector()
print("✅ Detector de etiquetas de precios inicializado")

# Inicializar motor de búsqueda mejorado
enhanced_search_engine = EnhancedSearchEngine()
print("✅ Motor de búsqueda mejorado inicializado")

# Inicializar Flask
app = Flask(__name__)

@app.after_request
def add_security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none';"
    return resp

# Almacenamiento de contextos de usuarios
user_contexts = {}

# Control de procesamiento para evitar duplicados y bucles
processing_messages = set()

print("🚀 INICIANDO INTEGRACIÓN SLACK - AGENTE ANALIZADOR DE PRODUCTOS (SIMPLIFICADO)")
print("=" * 70)

# Seguridad: configuración y utilidades
SAFE_LOGGING = str(os.getenv("SAFE_LOGGING", "true")).lower() in ("true","1","yes")
MAX_IMAGE_BYTES = int(os.getenv("MAX_IMAGE_BYTES", "10485760"))  # 10 MB

def _redact_text(text, limit=120):
    try:
        if not text:
            return ""
        s = str(text).replace("\r", " ").replace("\n", " ")
        return s[:limit] + ("..." if len(s) > limit else "")
    except Exception:
        return ""

def _is_allowed_slack_url(url: str) -> bool:
    try:
        # Permitir imágenes base64 (data URLs)
        if url.startswith('data:image'):
            return True
        
        # Permitir URLs de Slack
        p = urlparse(url)
        if p.scheme == "https" and (p.netloc == "files.slack.com" or p.netloc.endswith(".slack.com")):
            return True
            
        # Para desarrollo/testing, permitir URLs locales y de prueba
        if p.netloc in ["localhost", "127.0.0.1", "via.placeholder.com"]:
            return True
            
        return False
    except Exception:
        return False

def _download_with_cap(url: str, headers: dict = None):
    import requests
    try:
        r = requests.get(url, headers=headers or {}, timeout=(5, 15), allow_redirects=False, stream=True)
        if r.status_code != 200:
            print(f"❌ Descarga fallida: {r.status_code}")
            return None, None
        cl = r.headers.get("Content-Length")
        if cl and int(cl) > MAX_IMAGE_BYTES:
            print(f"❌ Imagen demasiado grande: {cl} bytes")
            return None, None
        data = bytearray()
        for chunk in r.iter_content(8192):
            data.extend(chunk)
            if len(data) > MAX_IMAGE_BYTES:
                print("❌ Imagen sobrepasa límite de tamaño")
                return None, None
        content_type = r.headers.get("content-type", "image/jpeg")
        return bytes(data), content_type
    except Exception as e:
        print(f"❌ Error descargando recurso: {e}")
        return None, None

# build_unified_vision_prompt y build_unified_consolidation_prompt ahora viven en prompts.py
print("✅ Slack Bot Token: Configurado")
print("✅ Slack Signing Secret: Configurado") 
print(f"{'✅' if GEMINI_ENABLED else '⚠️'} Google AI Studio: {'Configurado' if GEMINI_ENABLED else 'Desactivado'}")
print(f"{'✅' if MISTRAL_ENABLED else '⚠️'} Mistral: {'Configurado' if MISTRAL_ENABLED else 'Desactivado'}")
print(f"{'✅' if OPENAI_ENABLED else '⚠️'} OpenAI: {'Configurado' if OPENAI_ENABLED else 'Desactivado'}")
print("✅ BigQuery: Configurado")
print("=" * 70)

def download_slack_image(file_info):
    """Descargar imagen de Slack y convertir a base64 con límites y validación."""
    try:
        url = file_info.get("url_private", "")
        if not _is_allowed_slack_url(url):
            print("❌ URL de imagen no permitida")
            return None
        headers = {"Authorization": f"Bearer {SLACK_BOT_TOKEN}"}
        data, content_type = _download_with_cap(url, headers=headers)
        if data:
            image_base64 = base64.b64encode(data).decode("utf-8")
            print(f"✅ Imagen descargada: {file_info.get('name','(sin nombre)')} ({len(image_base64)} caracteres base64)")
            return image_base64
        else:
            return None
    except Exception as e:
        print(f"❌ Error en download_slack_image: {e}")
        return None

async def analyze_with_gemini_flash(image_url, store_name):
    """Analiza imagen usando Gemini 2.0 Flash"""
    try:
        if not GEMINI_ENABLED:
            print("⚠️ Gemini desactivado; omitiendo análisis.")
            return None
        print(f"🔍 Iniciando análisis Gemini 2.0 Flash para tienda: {store_name}")
        
        # Configurar el modelo
        model = genai.GenerativeModel('gemini-2.0-flash-exp')
        
        # Prompt unificado para modelos
        prompt = build_unified_vision_prompt(store_name)

        # Procesar imagen con validación y límites
        if image_url.startswith('data:image'):
            # Es base64
            try:
                image_data = image_url.split(',')[1]
                image_bytes = base64.b64decode(image_data)
                content_type = "image/jpeg"
            except Exception as e:
                print(f"❌ Error decodificando imagen base64: {e}")
                return None
        else:
            # Validar y descargar solo URLs de Slack con límites de tamaño
            if not _is_allowed_slack_url(image_url):
                print("❌ URL de imagen no permitida")
                return None
            headers = {"Authorization": f"Bearer {SLACK_BOT_TOKEN}"}
            data, content_type = _download_with_cap(image_url, headers=headers)
            if not data:
                return None
            image_bytes = data
            if not content_type:
                content_type = "image/jpeg"

        # Crear objeto de imagen para Gemini
        image_part = {
            "mime_type": content_type,
            "data": image_bytes
        }

        # Generar respuesta
        response = model.generate_content([prompt, image_part])
        result = response.text
        
        print(f"✅ Análisis Gemini 2.0 Flash completado. Longitud: {len(result)} caracteres")
        return result
        
    except Exception as e:
        print(f"❌ Error en análisis Gemini 2.0 Flash: {e}")
        return None

async def process_image_for_mistral(image_url):
    """Procesa imagen para Mistral (convierte Slack URLs a base64) con seguridad."""
    try:
        # Si la URL ya es base64
        if image_url.startswith("data:image"):
            return image_url
        
        # Solo permitir URLs de Slack; otras se rechazan
        if _is_allowed_slack_url(image_url):
            headers = {"Authorization": f"Bearer {SLACK_BOT_TOKEN}"}
            data, content_type = _download_with_cap(image_url, headers=headers)
            if data:
                image_base64 = base64.b64encode(data).decode("utf-8")
                return f"data:{content_type};base64,{image_base64}"
            else:
                return None
        else:
            print("❌ URL de imagen no permitida para Mistral")
            return None
    except Exception as e:
        print(f"❌ Error procesando imagen para Mistral: {e}")
        return None

async def analyze_with_mistral_full(image_url, store_name):
    """Analiza imagen usando Mistral Pixtral"""
    try:
        if not MISTRAL_ENABLED or mistral_client is None:
            print("⚠️ Mistral desactivado; omitiendo análisis.")
            return None
        print(f"🔍 Iniciando análisis Mistral para tienda: {store_name}")
        
        # Procesar imagen para Mistral
        processed_image_url = await process_image_for_mistral(image_url)
        if not processed_image_url:
            return None
        
        # Prompt unificado para modelos
        prompt = build_unified_vision_prompt(store_name)

        # Realizar llamada a Mistral
        response = mistral_client.chat.complete(
            model="pixtral-12b-2409",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": processed_image_url
                        }
                    ]
                }
            ],
            max_tokens=2000,
            temperature=0.1
        )
        
        result = response.choices[0].message.content
        print(f"✅ Análisis Mistral completado. Longitud: {len(result)} caracteres")
        return result
        
    except Exception as e:
        print(f"❌ Error en análisis Mistral: {e}")
        return None

async def process_image_for_gpt4o(image_url):
    """Procesa imagen para GPT-4o Vision (convierte Slack URLs a base64) con seguridad."""
    try:
        # Si la URL ya es base64
        if image_url.startswith("data:image"):
            return image_url

        # Solo permitir URLs de Slack; otras se rechazan
        if _is_allowed_slack_url(image_url):
            headers = {"Authorization": f"Bearer {SLACK_BOT_TOKEN}"}
            data, content_type = _download_with_cap(image_url, headers=headers)
            if data:
                image_base64 = base64.b64encode(data).decode("utf-8")
                return f"data:{content_type};base64,{image_base64}"
            else:
                return None
        else:
            print("❌ URL de imagen no permitida para GPT-4o")
            return None
    except Exception as e:
        print(f"❌ Error procesando imagen para GPT-4o: {e}")
        return None

# Usa `build_unified_vision_prompt` desde `prompts.py`. Modifica ese módulo para cambiar campos o estilo.
async def analyze_with_gpt4o_vision(image_url, store_name):
    """Analiza imagen usando GPT-4o Vision"""
    try:
        if not OPENAI_ENABLED or openai_client is None:
            print("⚠️ GPT-4o desactivado; omitiendo análisis.")
            return None
        print(f"🔍 Iniciando análisis GPT-4o Vision para tienda: {store_name}")
        
        # Procesar imagen para GPT-4o
        processed_image_url = await process_image_for_gpt4o(image_url)
        if not processed_image_url:
            return None
        
        # Prompt unificado para modelos
        prompt = build_unified_vision_prompt(store_name)

        # Realizar llamada a GPT-4o Vision
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": processed_image_url,
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
            max_tokens=2000,
            temperature=0.1
        )
        
        result = response.choices[0].message.content
        print(f"✅ Análisis GPT-4o Vision completado. Longitud: {len(result)} caracteres")
        return result
        
    except Exception as e:
        print(f"❌ Error en análisis GPT-4o Vision: {e}")
        return None

# Usa `build_unified_consolidation_prompt` de `prompts.py`. Ajusta ahí el formato consolidado y reglas.
async def consolidate_vision_analyses_with_gpt4o(gemini_analysis, mistral_analysis, gpt4o_analysis, store_name):
    """
    Consolida los análisis de los tres modelos de visión usando GPT-4o como inteligencia consolidadora.
    
    Esta función toma los resultados de Gemini, Mistral y GPT-4o Vision y los fusiona en una
    respuesta única más precisa, aprovechando las fortalezas de cada modelo.
    """
    try:
        if not OPENAI_ENABLED or openai_client is None:
            print("⚠️ Consolidación GPT-4o desactivada; usando consolidación simple.")
            parts = []
            if gemini_analysis:
                parts.append(f":robot_face: **ANÁLISIS GEMINI 2.0 FLASH - {store_name}**\n\n{gemini_analysis}")
            if mistral_analysis:
                parts.append(f":robot_face: **ANÁLISIS MISTRAL - {store_name}**\n\n{mistral_analysis}")
            if gpt4o_analysis:
                parts.append(f":robot_face: **ANÁLISIS GPT-4o VISION - {store_name}**\n\n{gpt4o_analysis}")
            return "\n\n".join(parts) if parts else None
        
        consolidation_prompt = build_unified_consolidation_prompt(store_name, gemini_analysis, mistral_analysis, gpt4o_analysis)

        # Realizar consolidación con GPT-4o
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": consolidation_prompt
                }
            ],
            max_tokens=3000,
            temperature=0.1
        )
        
        consolidated_result = response.choices[0].message.content
        print(f"✅ Consolidación completada. Longitud: {len(consolidated_result)} caracteres")
        return consolidated_result
        
    except Exception as e:
        print(f"❌ Error en consolidación: {e}")
        return None

async def analyze_with_mistral_ocr(image_url, store_name):
    """
    Función principal que ejecuta el SISTEMA DE VERIFICACIÓN TRIPLE CONSOLIDADO
    """
    try:
        print(f"🚀 INICIANDO SISTEMA DE VERIFICACIÓN TRIPLE CONSOLIDADO")
        print(f"📍 Tienda: {store_name}")
        print(f"🖼️ Imagen: {image_url[:50]}...")
        
        # Ejecutar los tres análisis en paralelo
        print("🔄 Ejecutando análisis paralelo con los 3 modelos de visión...")
        
        tasks = [
            analyze_with_gemini_flash(image_url, store_name),
            analyze_with_mistral_full(image_url, store_name),
            analyze_with_gpt4o_vision(image_url, store_name)
        ]
        
        # Esperar a que todos los análisis terminen
        gemini_result, mistral_result, gpt4o_result = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Verificar resultados
        valid_results = 0
        if gemini_result and not isinstance(gemini_result, Exception):
            valid_results += 1
            print("✅ Gemini 2.0 Flash: Análisis completado")
        else:
            print("❌ Gemini 2.0 Flash: Error en análisis")
            gemini_result = "Error en análisis Gemini"
            
        if mistral_result and not isinstance(mistral_result, Exception):
            valid_results += 1
            print("✅ Mistral Pixtral: Análisis completado")
        else:
            print("❌ Mistral Pixtral: Error en análisis")
            mistral_result = "Error en análisis Mistral"
            
        if gpt4o_result and not isinstance(gpt4o_result, Exception):
            valid_results += 1
            print("✅ GPT-4o Vision: Análisis completado")
        else:
            print("❌ GPT-4o Vision: Error en análisis")
            gpt4o_result = "Error en análisis GPT-4o"
        
        print(f"📊 Análisis válidos: {valid_results}/3")
        
        # Fallback OCR cuando no hay análisis válidos
        if valid_results == 0:
            print("⚠️ No hay análisis válidos; activando Fallback OCR de etiquetas de precios")
            try:
                labels = await price_label_detector.detect_price_labels(image_url)
                if labels:
                    lines = [
                        f"🔎 **ANÁLISIS OCR DE ETIQUETAS DE PRECIOS** — {store_name}",
                        "",
                        f"✅ Etiquetas detectadas: {len(labels)}",
                        ""
                    ]
                    for label in labels[:5]:
                        prices = label.get('prices', [])
                        price_text = ", ".join([f"${p:.2f}" for p in prices]) if prices else "N/A"
                        conf = label.get('confidence', 0.0)
                        snippet = label.get('text', '').strip()
                        if len(snippet) > 120:
                            snippet = snippet[:117] + "..."
                        lines.append(f"- Precio(s): {price_text} — Confianza: {conf:.2f}")
                        lines.append(f"  Texto: {snippet}")
                        lines.append("")

                    # Búsqueda en BigQuery basada en textos OCR (si está disponible)
                    search_formatted = ""
                    if bq_client:
                        try:
                            product_names = []
                            for label in labels[:5]:
                                text_clean = enhanced_search_engine.normalize_text(label.get('text', ''))
                                key_terms = enhanced_search_engine.extract_key_terms(text_clean)
                                candidate = " ".join(key_terms[:3]) if key_terms else text_clean[:30]
                                if candidate:
                                    product_names.append(candidate)
                            from enhanced_product_search import enhanced_product_search, format_enhanced_search_results
                            search_results = await enhanced_product_search(product_names, store_name, bq_client)
                            search_formatted = format_enhanced_search_results(search_results, store_name)
                        except Exception as e:
                            print(f"⚠️ Error en búsqueda BigQuery (OCR fallback): {e}")

                    final_text = "\n".join(lines)
                    if search_formatted:
                        final_text = f"{final_text}\n\n{search_formatted}"
                        # Si hay search_results del OCR fallback, incluirlos
                        return {"text": final_text, "search_results": search_results if 'search_results' in locals() else {}}
                    else:
                        return {"text": final_text, "search_results": {}}
                else:
                    print("❌ OCR fallback no encontró etiquetas")
                    return {"text": "❌ No se detectaron etiquetas de precios en la imagen.", "search_results": {}}
            except Exception as e:
                print(f"❌ Error en OCR fallback: {e}")
                return {"text": "❌ Error en análisis OCR de emergencia.", "search_results": {}}

        # Si tenemos al menos un análisis válido, proceder con la consolidación
        if valid_results > 0:
            print("🧠 Iniciando consolidación inteligente con GPT-4o...")
            consolidated_analysis = await consolidate_vision_analyses_with_gpt4o(
                gemini_result, mistral_result, gpt4o_result, store_name
            )
            
            if consolidated_analysis:
                print("✅ SISTEMA DE VERIFICACIÓN TRIPLE CONSOLIDADO COMPLETADO")
                
                # AGREGAR BÚSQUEDA DE PRODUCTOS EN BIGQUERY
                print("🔍 Iniciando búsqueda de productos en BigQuery...")
                try:
                    # Extraer productos del análisis consolidado
                    print("🔄 Extrayendo productos del análisis consolidado...")
                    
                    # Ejecutar extract_products_from_analysis de forma completamente sincrónica
                    try:
                        print("🔄 DEBUG: Llamando extract_products_from_analysis...")
                        print(f"   - consolidated_analysis type: {type(consolidated_analysis)}")
                        
                        # Suprimir específicamente el RuntimeWarning de corrutina no esperada
                        import warnings
                        with warnings.catch_warnings():
                            warnings.filterwarnings("ignore", category=RuntimeWarning, 
                                                   message=".*coroutine.*was never awaited.*")
                            
                            # Ejecutar directamente la función sincrónica sin wrappers async
                            # Esto evita cualquier conflicto de contexto asíncrono
                            products_data = extract_products_from_analysis(consolidated_analysis)
                        
                        # Verificar que el resultado no sea una corrutina inesperada
                        if asyncio.iscoroutine(products_data):
                            print("⚠️ WARNING: extract_products_from_analysis devolvió una corrutina inesperada")
                            products_data = await products_data
                        
                        print(f"🔄 DEBUG: extract_products_from_analysis ejecutada exitosamente")
                        print(f"   - products_data type: {type(products_data)}")
                        print(f"📦 Productos extraídos: {len(products_data) if products_data else 0}")
                        
                    except Exception as e:
                        print(f"❌ Error en extract_products_from_analysis: {e}")
                        import traceback
                        traceback.print_exc()
                        products_data = []
                    
                    if bq_client:
                        # Preparar nombres de productos y precios para la búsqueda (con fallback)
                        product_names = []
                        detected_prices = []
                        
                        if products_data:
                            for product in products_data:
                                # Priorizar nombre y marca para búsquedas más efectivas
                                search_terms = []
                                
                                # Agregar nombre del producto
                                if product.get('name'):
                                    search_terms.append(product['name'])
                                
                                # Agregar marca si es diferente del nombre
                                if product.get('brand') and product.get('brand') != product.get('name'):
                                    search_terms.append(product['brand'])
                                
                                # Agregar categoría para contexto
                                if product.get('category'):
                                    search_terms.append(product['category'])
                                
                                # Combinar términos o usar texto como fallback
                                if search_terms:
                                    product_names.append(' '.join(search_terms))
                                elif product.get('text'):
                                    product_names.append(product.get('text', '')[:100])
                                else:
                                    continue  # Saltar productos sin información útil
                                
                                # Agregar precio si está disponible
                                if product.get('price'):
                                    detected_prices.append(product['price'])
                                else:
                                    detected_prices.append(None)
                                
                                print(f"🔍 Término de búsqueda preparado: {product_names[-1][:50]}...")
                        else:
                            # Fallback: construir términos clave desde el análisis consolidado
                            print("ℹ️ Fallback: construyendo términos de búsqueda desde el análisis consolidado")
                            try:
                                normalized_text = enhanced_search_engine.normalize_text(consolidated_analysis)
                                key_terms = enhanced_search_engine.extract_key_terms(normalized_text)
                                # Filtrar términos relevantes y limitar cantidad
                                fallback_terms = []
                                for term in key_terms:
                                    t = term.strip()
                                    if t and len(t) >= 3 and not t.isdigit():
                                        fallback_terms.append(t)
                                    if len(fallback_terms) >= 6:
                                        break
                                # Si no hay términos, usar un genérico
                                if not fallback_terms:
                                    fallback_terms = [store_name] if store_name else ["PRODUCTO"]
                                product_names = fallback_terms
                                detected_prices = [None] * len(product_names)
                            except Exception as e:
                                print(f"⚠️ Error generando términos de fallback: {e}")
                                product_names = [store_name] if store_name else ["PRODUCTO"]
                                detected_prices = [None] * len(product_names)
                        
                        print(f"🏷️ Nombres de productos para búsqueda: {product_names}")
                        print(f"💰 Precios detectados: {detected_prices}")
                        
                        # Importar la función de búsqueda mejorada
                        from enhanced_product_search import enhanced_product_search, format_enhanced_search_results
                        
                        # Ejecutar búsqueda mejorada con nombres y precios
                        print(f"🔍 DEBUG: Iniciando enhanced_product_search con:")
                        print(f"   - product_names type: {type(product_names)}")
                        print(f"   - product_names: {product_names}")
                        print(f"   - store_name type: {type(store_name)}")
                        print(f"   - store_name: {store_name}")
                        print(f"   - bq_client type: {type(bq_client)}")
                        print(f"   - detected_prices type: {type(detected_prices)}")
                        print(f"   - detected_prices: {detected_prices}")
                        
                        try:
                            search_results = await enhanced_product_search(
                                product_names, 
                                store_name, 
                                bq_client,
                                detected_prices
                            )
                            print(f"🔍 DEBUG: enhanced_product_search completado exitosamente")
                            print(f"   - search_results type: {type(search_results)}")
                            print(f"   - search_results keys: {search_results.keys() if isinstance(search_results, dict) else 'No es dict'}")
                        except Exception as search_error:
                            print(f"❌ ERROR DETALLADO en enhanced_product_search:")
                            print(f"   - Error type: {type(search_error)}")
                            print(f"   - Error message: {str(search_error)}")
                            import traceback
                            print(f"   - Traceback completo:")
                            traceback.print_exc()
                            raise search_error
                        
                        # Formatear resultados de búsqueda
                        if search_results.get("success") and search_results.get("products_found"):
                            search_formatted = format_enhanced_search_results(search_results, store_name)
                            print(f"✅ Búsqueda completada: {len(search_results['products_found'])} productos encontrados")
                            
                            # Solo usar análisis consolidado y búsqueda - la comparación se hace en la tabla
                            try:
                                print("✅ Datos estructurados preparados para tabla")
                                
                                # Combinar análisis consolidado y búsqueda (sin comparación de texto)
                                final_response = f"{consolidated_analysis}\n\n{search_formatted}"
                                # Retornar tanto el texto como los search_results para la tabla PNG
                                return {"text": final_response, "search_results": search_results}
                            except Exception as response_error:
                                print(f"⚠️ Error preparando respuesta: {response_error}")
                                # Fallback: devolver análisis básico
                                return {"text": consolidated_analysis, "search_results": search_results}
                        else:
                            print("ℹ️ No se encontraron productos en BigQuery")
                            # Agregar mensaje informativo sobre la búsqueda
                            search_info = f"\n\n🔍 **BÚSQUEDA EN BASE DE DATOS - {store_name}**\n\n❌ No se encontraron productos coincidentes en la base de datos.\n💡 Los productos pueden no estar registrados en esta sucursal o tener nombres diferentes."
                            return {"text": f"{consolidated_analysis}{search_info}", "search_results": search_results}
                    else:
                        print("ℹ️ BigQuery no disponible")
                        return {"text": consolidated_analysis, "search_results": {}}
                        
                except Exception as search_error:
                    print(f"⚠️ Error en búsqueda BigQuery: {search_error}")
                    # Devolver análisis consolidado sin búsqueda
                    return {"text": consolidated_analysis, "search_results": {}}
                
            else:
                print("❌ Error en consolidación, devolviendo análisis individual")
                # Fallback: devolver el mejor análisis individual
                if gpt4o_result and not isinstance(gpt4o_result, Exception):
                    return {"text": f":robot_face: **ANÁLISIS GPT-4o VISION - {store_name}**\n\n{gpt4o_result}", "search_results": {}}
                elif gemini_result and not isinstance(gemini_result, Exception):
                    return {"text": f":robot_face: **ANÁLISIS GEMINI 2.0 FLASH - {store_name}**\n\n{gemini_result}", "search_results": {}}
                elif mistral_result and not isinstance(mistral_result, Exception):
                    return {"text": f":robot_face: **ANÁLISIS MISTRAL - {store_name}**\n\n{mistral_result}", "search_results": {}}
        
        return {"text": "❌ Error: No se pudo completar ningún análisis de visión", "search_results": {}}
        
    except Exception as e:
        print(f"❌ Error en sistema de verificación triple: {e}")
        return {"text": f"❌ Error en análisis: {str(e)}", "search_results": {}}

def format_response_text(text):
    """Mejorar formato del texto para Slack"""
    if not text:
        return text
    
    # Reemplazar emojis de texto con emojis de Slack
    text = text.replace("🤖", ":robot_face:")
    text = text.replace("📸", ":camera:")
    text = text.replace("🏪", ":convenience_store:")
    text = text.replace("✅", ":white_check_mark:")
    text = text.replace("❌", ":x:")
    text = text.replace("🔍", ":mag:")
    text = text.replace("💰", ":moneybag:")
    text = text.replace("📊", ":bar_chart:")
    text = text.replace("🎯", ":dart:")
    text = text.replace("👀", ":eyes:")
    
    return text

# Helpers de reacciones en Slack

def add_reaction_eyes(channel: str, timestamp: str):
    """Añade reacción de ojitos al mensaje del usuario."""
    try:
        slack_client.reactions_add(channel=channel, name="eyes", timestamp=timestamp)
    except Exception as e:
        print(f"⚠️ Error agregando reacción ojitos: {e}")


def set_reaction_success(channel: str, timestamp: str):
    """Sustituye ojos por paloma blanco con fondo verde (white_check_mark)."""
    try:
        slack_client.reactions_remove(channel=channel, name="eyes", timestamp=timestamp)
    except Exception:
        # Si no existe la reacción, continuar
        pass
    try:
        slack_client.reactions_add(channel=channel, name="white_check_mark", timestamp=timestamp)
    except Exception as e:
        print(f"⚠️ Error agregando reacción de éxito: {e}")


def set_reaction_error(channel: str, timestamp: str):
    """Sustituye ojos por X roja en caso de error."""
    try:
        slack_client.reactions_remove(channel=channel, name="eyes", timestamp=timestamp)
    except Exception:
        pass
    try:
        slack_client.reactions_add(channel=channel, name="x", timestamp=timestamp)
    except Exception as e:
        print(f"⚠️ Error agregando reacción de error: {e}")

def smart_text_split(text, max_length):
    """Dividir texto inteligentemente respetando secciones"""
    if len(text) <= max_length:
        return [text]
    
    chunks = []
    current_chunk = ""
    
    # Dividir por líneas para mantener estructura
    lines = text.split('\n')
    
    for line in lines:
        # Si agregar esta línea excede el límite
        if len(current_chunk) + len(line) + 1 > max_length:
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = line + '\n'
            else:
                # Línea muy larga, dividir por palabras
                words = line.split(' ')
                for word in words:
                    if len(current_chunk) + len(word) + 1 > max_length:
                        if current_chunk:
                            chunks.append(current_chunk.strip())
                            current_chunk = word + ' '
                        else:
                            chunks.append(word)
                    else:
                        current_chunk += word + ' '
        else:
            current_chunk += line + '\n'
    
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks

def send_slack_message(channel, text, thread_ts=None):
    """Enviar mensaje a Slack con división automática si es muy largo"""
    try:
        MAX_SLACK_MESSAGE_LENGTH = 3800
        
        formatted_text = format_response_text(text)
        
        if len(formatted_text) <= MAX_SLACK_MESSAGE_LENGTH:
            response = slack_client.chat_postMessage(
                channel=channel,
                text=formatted_text,
                thread_ts=thread_ts
            )
            return response["ts"] if response["ok"] else None
        else:
            print(f"📝 Mensaje largo detectado ({len(formatted_text)} caracteres), dividiendo...")
            
            chunks = smart_text_split(formatted_text, MAX_SLACK_MESSAGE_LENGTH)
            
            all_sent = True
            last_ts = None
            for i, chunk in enumerate(chunks):
                try:
                    if len(chunks) > 1:
                        chunk_text = f"📄*Parte {i+1}/{len(chunks)}:*\n\n{chunk}"
                    else:
                        chunk_text = chunk
                    
                    response = slack_client.chat_postMessage(
                        channel=channel,
                        text=chunk_text,
                        thread_ts=thread_ts
                    )
                    
                    if response["ok"]:
                        last_ts = response["ts"]
                        print(f"✅ Parte {i+1}/{len(chunks)} enviada")
                    else:
                        print(f"❌ Error enviando parte {i+1}: {response}")
                        all_sent = False
                        
                except Exception as chunk_error:
                    print(f"❌ Error enviando chunk {i+1}: {chunk_error}")
                    all_sent = False
            
            return last_ts if all_sent else None
            
    except Exception as e:
        print(f"❌ Error enviando mensaje a Slack: {e}")
        return None

# Inicializar monitor global
monitor = get_monitor()

@app.route("/slack/events", methods=["POST"])
def slack_events():
    """Endpoint principal para eventos de Slack"""
    request_start_time = time.time()
    request_id = str(uuid.uuid4())[:8]
    
    try:
        print("🔄 PETICIÓN RECIBIDA EN /slack/events")
        print(f"📋 Headers: {dict(request.headers)}")
        print(f"📦 Content-Type: {request.content_type}")
        print(f"📏 Content-Length: {request.content_length}")
        
        # Registrar request en el monitor
        monitor.log_request({
            'method': request.method,
            'path': request.path,
            'content_length': request.content_length or 0,
            'user_agent': request.headers.get('User-Agent', ''),
            'remote_addr': request.remote_addr,
            'request_id': request_id
        })
        
        # Verificar firma de Slack
        timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
        signature = request.headers.get("X-Slack-Signature", "")
        
        print(f"🕐 Timestamp: {timestamp}")
        print(f"🔐 Signature: {signature}")
        
        # Intentar obtener datos JSON
        try:
            data = request.json
            print(f"📄 JSON Data: {data}")
        except Exception as json_err:
            print(f"❌ Error parseando JSON: {json_err}")
            print(f"📄 Raw Data: {request.get_data()}")
            
            # Registrar error en el monitor
            monitor.log_error({
                'type': 'JSON_PARSE_ERROR',
                'message': str(json_err),
                'request_id': request_id,
                'traceback': traceback.format_exc()
            })
            
            return jsonify({"error": "Invalid JSON"}), 400
        
        if "challenge" not in data:
            print("🔍 Verificando firma de Slack...")
            try:
                is_valid = signature_verifier.is_valid_request(
                    body=request.get_data(),
                    headers={
                        "X-Slack-Request-Timestamp": timestamp,
                        "X-Slack-Signature": signature
                    }
                )
                print(f"✅ Resultado verificación firma: {is_valid}")
                
                if not is_valid:
                    print("❌ Firma de Slack inválida")
                    
                    # Registrar error de firma en el monitor
                    monitor.log_error({
                        'type': 'INVALID_SIGNATURE',
                        'message': 'Slack signature validation failed',
                        'request_id': request_id,
                        'traceback': ''
                    })
                    
                    return jsonify({"error": "Invalid signature"}), 403
            except Exception as sig_err:
                print(f"❌ Error verificando firma: {sig_err}")
                
                # Registrar error de verificación en el monitor
                monitor.log_error({
                    'type': 'SIGNATURE_VERIFICATION_ERROR',
                    'message': str(sig_err),
                    'request_id': request_id,
                    'traceback': traceback.format_exc()
                })
                
                return jsonify({"error": "Signature verification failed"}), 403
        
        # Manejar challenge de verificación
        if "challenge" in data:
            challenge_value = data["challenge"]
            print("✅ Challenge de Slack recibido")
            
            # Registrar éxito en el monitor
            response_time = (time.time() - request_start_time) * 1000  # en ms
            monitor.log_success(response_time)
            
            return challenge_value, 200, {'Content-Type': 'text/plain'}
        
        # Procesar eventos
        if data.get("type") == "event_callback":
            event = data["event"]
            
            print(f"📨 Evento recibido: {event.get('type')}")
            print(f"👤 Usuario: {event.get('user')}")
            print(f"📢 Canal: {event.get('channel')}")
            
            # Registrar información del evento en el monitor
            monitor.log_request({
                'event_type': event.get('type'),
                'channel': event.get('channel'),
                'user': event.get('user'),
                'request_id': request_id
            })
            
            # Ignorar mensajes del bot
            if event.get("bot_id"):
                print("🤖 Ignorando mensaje del bot")
                
                # Registrar éxito en el monitor
                response_time = (time.time() - request_start_time) * 1000
                monitor.log_success(response_time)
                
                return jsonify({"status": "ok"})
            
            # Procesar mensaje
            if event["type"] == "message":
                # Verificar que el evento tenga usuario (algunos eventos del sistema no lo tienen)
                if "user" not in event:
                    print(f"⚠️ [{request_id}] Evento de mensaje sin usuario, ignorando")
                    response_time = (time.time() - request_start_time) * 1000
                    monitor.log_success(response_time)
                    return jsonify({"status": "ok"})
                
                user_id = event["user"]
                channel = event["channel"]
                message_text = event.get("text", "")
                message_ts = event.get("ts", "")
                
                # Crear ID único para este mensaje
                message_id = f"{user_id}_{channel}_{message_ts}"
                
                # Evitar procesamiento duplicado
                if message_id in processing_messages:
                    print(f"⚠️ Mensaje {message_id} ya está siendo procesado, ignorando")
                    return jsonify({"status": "ok"})
                
                # Marcar mensaje como en procesamiento
                processing_messages.add(message_id)
                
                # Añadir reacción de ojitos para confirmar recepción
                try:
                    add_reaction_eyes(channel, message_ts)
                    print(f"👀 [{request_id}] Reacción de ojitos añadida")
                except Exception as react_err:
                    print(f"⚠️ [{request_id}] No se pudo añadir reacción ojitos: {react_err}")
                    print(f"🔍 Traceback reacción: {traceback.format_exc()}")
                
                if SAFE_LOGGING:
                    print(f"💬 [{request_id}] Mensaje recibido (contenido oculto por seguridad)")
                else:
                    print(f"💬 [{request_id}] Mensaje: '{_redact_text(message_text, 120)}'")
                
                # Procesar imágenes si existen
                images_data = []
                if "files" in event:
                    print(f"📎 [{request_id}] Procesando {len(event['files'])} archivos")
                    for i, file_info in enumerate(event["files"]):
                        try:
                            if file_info.get("mimetype", "").startswith("image/"):
                                print(f"📷 [{request_id}] Imagen {i+1}: {file_info.get('name', 'unnamed')}")
                                image_base64 = download_slack_image(file_info)
                                if image_base64:
                                    images_data.append({
                                        'name': file_info.get('name', f'image_{i+1}'),
                                        'data': f"data:image/jpeg;base64,{image_base64}",
                                        'url': file_info.get('url_private', '')
                                    })
                                    print(f"✅ [{request_id}] Imagen {i+1} procesada exitosamente")
                                else:
                                    print(f"❌ [{request_id}] Error descargando imagen {i+1}")
                            else:
                                print(f"⚠️ [{request_id}] Archivo {i+1} no es imagen: {file_info.get('mimetype', 'unknown')}")
                        except Exception as file_err:
                            print(f"❌ [{request_id}] Error procesando archivo {i+1}: {file_err}")
                            print(f"🔍 Traceback archivo: {traceback.format_exc()}")
                
                # Función asíncrona para procesar el mensaje
                async def process_message():
                    try:
                        print(f"🔄 [{request_id}] Iniciando procesamiento asíncrono del mensaje")
                        
                        if images_data:
                            # Procesar imagen con el sistema de verificación triple
                            print(f"🖼️ [{request_id}] Procesando {len(images_data)} imagen(es) con sistema consolidado")
                            
                            # Detectar posibles tiendas mencionadas en el texto
                            def detect_store_candidates(text):
                                t = (text or "").lower()
                                candidates = []
                                numbers = []
                                
                                # Buscar números de tienda con diferentes patrones
                                patterns = [
                                    r"(?:#\s*(\d+))",           # #102
                                    r"(?:tienda\s*(\d+))",      # tienda 102
                                    r"(?:sucursal\s*(\d+))",    # sucursal 102
                                    r"(?:store\s*(\d+))",       # store 102
                                    r"(?:no\.?\s*(\d+))",       # no. 102 o no 102
                                    r"(?:número\s*(\d+))",      # número 102
                                    r"(?:num\s*(\d+))"          # num 102
                                ]
                                
                                for pattern in patterns:
                                    for m in re.findall(pattern, t):
                                        if m and m not in numbers:
                                            numbers.append(m)
                                
                                print(f"🔍 Números de tienda detectados en '{text}': {numbers}")
                                
                                def add(base):
                                    if numbers:
                                        for n in numbers:
                                            label = f"{base} #{n}"
                                            if label not in candidates:
                                                candidates.append(label)
                                    else:
                                        if base not in candidates:
                                            candidates.append(base)
                                
                                # Detectar tipo de tienda
                                if "neto" in t:
                                    add("SUCURSAL NETO")
                                elif "walmart" in t:
                                    add("WALMART")
                                elif "soriana" in t:
                                    add("SORIANA")
                                elif "oxxo" in t:
                                    add("OXXO")
                                else:
                                    # Si no se detecta tipo específico pero hay números, usar NETO por defecto
                                    if numbers:
                                        add("SUCURSAL NETO")
                                
                                # Solo usar fallback si no se detectó nada
                                if not candidates:
                                    candidates.append("SUCURSAL NETO #102")
                                
                                return candidates
                            
                            store_candidates = detect_store_candidates(message_text)
                            print(f"🏪 [{request_id}] Tiendas candidatas detectadas: {store_candidates}")
                            
                            # Helper para asignar tienda por foto cuando hay múltiples
                            def store_for_index(i, total, candidates):
                                if not candidates:
                                    return "SUCURSAL NETO #100"
                                size = max(1, (total + len(candidates) - 1) // len(candidates))
                                idx_store = min((i - 1) // size, len(candidates) - 1)
                                return candidates[idx_store]
                            
                            # Nuevo: analizar cada imagen y enviar resultados por foto
                            total = len(images_data)
                            successes = 0
                            failures = 0
                            store_success = {s: 0 for s in store_candidates}
                            store_fail = {s: 0 for s in store_candidates}
                            
                            print(f"📊 [{request_id}] Iniciando análisis de {total} imágenes")
                            
                            for idx, img in enumerate(images_data, start=1):
                                try:
                                    image_url = img.get('url') or img.get('data')
                                    img_name = img.get('name', f'Imagen {idx}')
                                    print(f"🔄 [{request_id}] Analizando foto {idx}/{total}: {img_name}")
                                    store_name = store_for_index(idx, total, store_candidates)
                                    print(f"🏪 [{request_id}] Tienda asignada para imagen {idx}: {store_name}")
                                    
                                    # Usar el nuevo sistema de análisis completo
                                    print(f"🤖 [{request_id}] Llamando a analyze_with_mistral_ocr para imagen {idx}")
                                    image_url = img.get('url') or img.get('data')
                                    analysis_result = await analyze_with_mistral_ocr(image_url, store_name)
                                    
                                    # Extraer texto y search_results del resultado estructurado
                                    if isinstance(analysis_result, dict):
                                        consolidated_response = analysis_result.get("text", "")
                                        search_results = analysis_result.get("search_results", {})
                                    else:
                                        # Fallback para compatibilidad con respuestas de texto simple
                                        consolidated_response = analysis_result
                                        search_results = {}
                                    
                                    if consolidated_response:
                                        print(f"✅ [{request_id}] Análisis exitoso para imagen {idx}")
                                        print(f"📄 [{request_id}] Respuesta (primeros 200 chars): {consolidated_response[:200]}...")
                                        
                                        # El análisis consolidado se usa solo internamente, no se envía por Slack
                                        print(f"📝 [{request_id}] Análisis completado internamente para imagen {idx}")
                                        print(f"📄 [{request_id}] Análisis interno guardado (no se envía por Slack)")
                                        
                                        # Enviar confirmación básica por Slack
                                        link_url = img.get("url")
                                        link_line = f"• 🔗 Enlace: {link_url}" if link_url else "• 🔗 Enlace: N/A"
                                        header = f"📸 *Foto {idx}/{total} — {img_name}*\n• 🏪 Tienda: {store_name}\n{link_line}\n\n"
                                        simple_message = "✅ Imagen analizada correctamente"
                                        send_ok = send_slack_message(channel, header + simple_message)
                                        if send_ok:
                                            print(f"✅ [{request_id}] Mensaje de texto enviado exitosamente para imagen {idx}")
                                        else:
                                            print(f"❌ [{request_id}] Error enviando mensaje de texto para imagen {idx}")
                                        
                                        # Generar y enviar tabla PNG con los resultados
                                        try:
                                            print(f"🖼️ [{request_id}] Generando tabla PNG para imagen {idx}")
                                            # Pasar el analysis_result completo que contiene datos estructurados
                                            analysis_data = analysis_result  # Usar el resultado completo, no solo el texto
                                            # Usar los search_results reales obtenidos del análisis
                                            image_urls = [image_url] if image_url else []  # Lista con la URL de la imagen actual
                                            
                                            table_sent, table_message = table_generator.generate_and_send_table(
                                                channel=channel,
                                                analysis_results=analysis_data,
                                                search_results=search_results,  # Usar los resultados reales de BigQuery
                                                image_urls=image_urls,
                                                store_name=store_name
                                            )
                                            
                                            if table_sent:
                                                print(f"✅ [{request_id}] Tabla PNG enviada exitosamente para imagen {idx}: {table_message}")
                                                successes += 1
                                                store_success[store_name] = store_success.get(store_name, 0) + 1
                                            else:
                                                print(f"❌ [{request_id}] Error enviando tabla PNG para imagen {idx}: {table_message}")
                                                failures += 1
                                                store_fail[store_name] = store_fail.get(store_name, 0) + 1
                                                
                                        except Exception as table_err:
                                            print(f"❌ [{request_id}] Error generando tabla PNG para imagen {idx}: {table_err}")
                                            failures += 1
                                            store_fail[store_name] = store_fail.get(store_name, 0) + 1
                                    else:
                                        print(f"❌ [{request_id}] No se obtuvo respuesta del análisis para imagen {idx}")
                                        error_msg = f"❌ No pude analizar la foto {idx}/{total} ({img_name})."
                                        send_slack_message(channel, error_msg)
                                        failures += 1
                                        store_fail[store_name] = store_fail.get(store_name, 0) + 1
                                        
                                except Exception as per_image_err:
                                    print(f"❌ [{request_id}] Error procesando imagen {idx}: {per_image_err}")
                                    print(f"🔍 [{request_id}] Traceback imagen {idx}: {traceback.format_exc()}")
                                    error_msg = f"❌ Error procesando la foto {idx}/{total} ({img_name}): {str(per_image_err)}"
                                    send_slack_message(channel, error_msg)
                                    failures += 1
                                    if store_candidates:
                                        store_name = store_for_index(idx, total, store_candidates)
                                        store_fail[store_name] = store_fail.get(store_name, 0) + 1
                            
                            # Resumen final y actualización de reacción
                            print(f"📊 [{request_id}] Resumen final del procesamiento:")
                            print(f"   ✅ Éxitos: {successes}")
                            print(f"   ❌ Fallos: {failures}")
                            print(f"   🏪 Éxitos por tienda: {store_success}")
                            print(f"   🏪 Fallos por tienda: {store_fail}")
                            
                            base_summary = f"📊 Resultado: {successes} foto(s) analizada(s) correctamente, {failures} con error."
                            if len(store_candidates) > 1:
                                details = "\n".join([f"• {s}: {store_success.get(s, 0)} OK, {store_fail.get(s, 0)} error." for s in store_candidates])
                                summary = base_summary + f"\n\n🏪 Por tienda:\n{details}"
                            else:
                                s = store_candidates[0]
                                summary = base_summary + f"\n\n🏪 Tienda: {s} — {store_success.get(s, 0)} OK, {store_fail.get(s, 0)} error."
                            send_slack_message(channel, summary)
                            print(f"📤 [{request_id}] Resumen enviado a Slack")
                            
                            try:
                                if failures == 0 and successes > 0:
                                    print(f"✅ [{request_id}] Estableciendo reacción de éxito")
                                    set_reaction_success(channel, message_ts)
                                else:
                                    print(f"❌ [{request_id}] Estableciendo reacción de error")
                                    set_reaction_error(channel, message_ts)
                            except Exception as err:
                                print(f"⚠️ [{request_id}] No se pudo actualizar reacción: {err}")
                                print(f"🔍 [{request_id}] Traceback reacción: {traceback.format_exc()}")
                        else:
                            # Sin imagen, respuesta contextual
                            print(f"💬 [{request_id}] Procesando mensaje sin imágenes")
                            response = "¡Hola! 👀 Soy tu asistente de análisis de productos.\n\n📸 *Para ayudarte mejor, comparte una imagen de productos* y te daré un análisis detallado con:\n\n• 🔍 Identificación de productos y precios\n• 🏷️ Marcas y presentaciones\n• 💰 Comparación con base de datos\n• 📊 Diferencia de precios si aplica\n\nTambién puedo buscar productos detectados en tus imágenes en la base de datos de la sucursal para verificar precios y presentaciones."
                            send_ok = send_slack_message(channel, response)
                            print(f"📤 [{request_id}] Respuesta contextual enviada: {send_ok}")
                            try:
                                print(f"✅ [{request_id}] Estableciendo reacción de éxito para mensaje sin imagen")
                                set_reaction_success(channel, message_ts)
                            except Exception as err:
                                print(f"⚠️ [{request_id}] No se pudo actualizar reacción a éxito: {err}")
                                print(f"🔍 [{request_id}] Traceback reacción éxito: {traceback.format_exc()}")
                    
                    except Exception as e:
                        print(f"❌ [{request_id}] Error procesando mensaje: {e}")
                        print(f"🔍 [{request_id}] Traceback procesamiento: {traceback.format_exc()}")
                        error_msg = f"❌ Lo siento, hubo un error procesando tu mensaje: {str(e)}"
                        try:
                            send_slack_message(channel, error_msg)
                            print(f"📤 [{request_id}] Mensaje de error enviado a Slack")
                        except Exception as send_err:
                            print(f"❌ [{request_id}] Error enviando mensaje de error: {send_err}")
                            print(f"🔍 [{request_id}] Traceback envío error: {traceback.format_exc()}")
                    
                    finally:
                        # Remover el mensaje del conjunto de procesamiento
                        processing_messages.discard(message_id)
                        print(f"🧹 [{request_id}] Procesamiento completado para mensaje {message_id}")
                        print(f"📊 [{request_id}] Mensajes en procesamiento restantes: {len(processing_messages)}")
                
                # Ejecutar de forma asíncrona
                try:
                    print(f"🚀 [{request_id}] Iniciando hilo asíncrono para procesamiento")
                    def run_async_task():
                        try:
                            print(f"🔄 [{request_id}] Ejecutando asyncio.run(process_message())")
                            asyncio.run(process_message())
                            print(f"✅ [{request_id}] Procesamiento asíncrono completado exitosamente")
                        except Exception as async_err:
                            print(f"❌ [{request_id}] Error en run_async_task: {async_err}")
                            print(f"🔍 [{request_id}] Traceback async_task: {traceback.format_exc()}")
                    
                    thread = threading.Thread(target=run_async_task)
                    thread.daemon = True
                    thread.start()
                    print(f"🧵 [{request_id}] Hilo asíncrono iniciado exitosamente")
                    
                    print(f"✅ [{request_id}] Retornando respuesta OK inmediata")
                    
                    # Registrar éxito en el monitor
                    response_time = (time.time() - request_start_time) * 1000
                    monitor.log_success(response_time)
                    
                    return jsonify({"status": "ok", "request_id": request_id})
                    
                except Exception as e:
                    processing_messages.discard(message_id)
                    print(f"❌ [{request_id}] Error ejecutando proceso asíncrono: {e}")
                    print(f"🔍 [{request_id}] Traceback proceso asíncrono: {traceback.format_exc()}")
                    
                    # Registrar error en el monitor
                    monitor.log_error({
                        'type': 'ASYNC_PROCESS_ERROR',
                        'message': str(e),
                        'request_id': request_id,
                        'traceback': traceback.format_exc()
                    })
                    
                    return jsonify({"error": str(e), "request_id": request_id}), 500
        
        # Registrar éxito para eventos no procesados
        response_time = (time.time() - request_start_time) * 1000
        monitor.log_success(response_time)
        
        return jsonify({"status": "ok", "message": "Event processed successfully"})
        
    except Exception as e:
        print(f"❌ [{request_id if 'request_id' in locals() else 'UNKNOWN'}] Error crítico en slack_events: {e}")
        print(f"🔍 [{request_id if 'request_id' in locals() else 'UNKNOWN'}] Traceback crítico: {traceback.format_exc()}")
        print(f"📊 [{request_id if 'request_id' in locals() else 'UNKNOWN'}] Estado del sistema:")
        print(f"   - Request method: {request.method}")
        print(f"   - Content type: {request.content_type}")
        print(f"   - Content length: {request.content_length}")
        print(f"   - Remote addr: {request.remote_addr}")
        print(f"   - User agent: {request.headers.get('User-Agent', 'N/A')}")
        
        # Registrar error crítico en el monitor
        try:
            if 'monitor' in locals():
                monitor.log_error({
                    'type': 'CRITICAL_ERROR',
                    'message': str(e),
                    'request_id': request_id if 'request_id' in locals() else 'UNKNOWN',
                    'traceback': traceback.format_exc()
                })
        except Exception as monitor_err:
            print(f"⚠️ Error registrando en monitor: {monitor_err}")
        
        # Intentar limpiar el estado si es posible
        try:
            if 'message_id' in locals() and message_id:
                processing_messages.discard(message_id)
                print(f"🧹 [{request_id if 'request_id' in locals() else 'UNKNOWN'}] Limpieza de estado completada")
        except Exception as cleanup_err:
            print(f"⚠️ [{request_id if 'request_id' in locals() else 'UNKNOWN'}] Error en limpieza: {cleanup_err}")
        
        return jsonify({
            "error": str(e), 
            "request_id": request_id if 'request_id' in locals() else None,
            "timestamp": datetime.now().isoformat()
        }), 500

@app.route("/health", methods=["GET"])
def health_check():
    """Endpoint de salud del servicio"""
    return jsonify({
        "status": "healthy",
        "service": "Slack Integration - Sistema de Verificación Triple Consolidado",
        "timestamp": time.time(),
        "features": {
            "gemini_2_0_flash": "✅ Activo" if GEMINI_ENABLED else "⚠️ Inactivo",
            "mistral_pixtral": "✅ Activo" if MISTRAL_ENABLED else "⚠️ Inactivo", 
            "gpt4o_vision": "✅ Activo" if OPENAI_ENABLED else "⚠️ Inactivo",
            "consolidation": "✅ Activo" if OPENAI_ENABLED else "⚠️ Limitado",
            "slack_integration": "✅ Activo"
        }
    })

@app.route("/debug/config", methods=["GET"])
def debug_config():
    """Endpoint de diagnóstico de configuración (no expone valores)"""
    try:
        check_vars = [
            "GOOGLE_API_KEY", "GEMINI_API_KEY", "GOOGLE_AI_API_KEY", "GEMINI_TOKEN", "GOOGLE_API_TOKEN",
            "MISTRAL_API_KEY", "MISTRAL_TOKEN",
            "OPENAI_API_KEY", "OPENAI_KEY", "OPENAI_TOKEN",
            "SLACK_BOT_TOKEN", "SLACK_SIGNING_SECRET"
        ]
        present = [name for name in check_vars if os.getenv(name)]
        return jsonify({
            "present_env_vars": present,
            "providers": {
                "gemini_enabled": GEMINI_ENABLED,
                "mistral_enabled": MISTRAL_ENABLED,
                "openai_enabled": OPENAI_ENABLED
            },
            "bigquery_enabled": bool(bq_client),
            "slack_configured": bool(SLACK_BOT_TOKEN and SLACK_SIGNING_SECRET)
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/", methods=["GET"])
def home():
    """Página de inicio con información del bot"""
    vision_models = []
    if GEMINI_ENABLED:
        vision_models.append("Gemini 2.0 Flash")
    if MISTRAL_ENABLED:
        vision_models.append("Mistral Pixtral")
    if OPENAI_ENABLED:
        vision_models.append("GPT-4o Vision")

    features_list = [
        "✅ Verificación de firma Slack",
        ("✅ SISTEMA DE VERIFICACIÓN TRIPLE CONSOLIDADO" if (GEMINI_ENABLED or MISTRAL_ENABLED or OPENAI_ENABLED) else "⚠️ SISTEMA DE VERIFICACIÓN TRIPLE CONSOLIDADO (limitado)"),
        ("✅ Análisis con Gemini 2.0 Flash" if GEMINI_ENABLED else "⚠️ Análisis con Gemini 2.0 Flash inactivo"),
        ("✅ Análisis con Mistral Pixtral" if MISTRAL_ENABLED else "⚠️ Análisis con Mistral Pixtral inactivo"),
        ("✅ Análisis con GPT-4o Vision" if OPENAI_ENABLED else "⚠️ Análisis con GPT-4o Vision inactivo"),
        ("✅ Consolidación inteligente con GPT-4o" if OPENAI_ENABLED else "⚠️ Consolidación con GPT-4o inactiva"),
        "✅ Validación cruzada de productos",
        "✅ Fusión de información complementaria",
        "✅ Resolución inteligente de conflictos",
        "✅ División automática de mensajes largos"
    ]

    return jsonify({
        "service": "Slack Integration - Sistema de Verificación Triple Consolidado",
        "version": "3.0",
        "status": "running",
        "features": features_list,
        "endpoints": {
            "/": "Información del servicio",
            "/health": "Estado de salud del servicio",
            "/slack/events": "Webhook para eventos de Slack"
        },
        "models": {
            "vision_analysis": vision_models,
            "consolidation": ("GPT-4o" if OPENAI_ENABLED else "Simple"),
            "confidence_levels": ["Alta (2+ modelos)", "Media (1 modelo)"]
        },
        "timestamp": time.time()
    })

# Integrar endpoint de diagnóstico
app = create_diagnostic_endpoint(
    app, processing_messages, signature_verifier, bq_client,
    GEMINI_ENABLED, MISTRAL_ENABLED, OPENAI_ENABLED,
    SLACK_BOT_TOKEN, SLACK_SIGNING_SECRET
)

# Integrar endpoints de monitoreo
print("🔧 Integrando endpoints de monitoreo...")
app = create_monitoring_endpoints(app, monitor)
print("✅ Endpoints de monitoreo integrados")

if __name__ == "__main__":
    print("\n🎯 Configuración del servidor:")
    print("   • Puerto interno: 3000")
    print("   • Puerto externo: 3005")
    print("   • Host: 0.0.0.0 (accesible externamente)")
    print("   • Endpoint Slack: /slack/events")
    print("   • Salud: /health")
    print("   • Diagnóstico: /diagnostic")
    print("   • Prueba Slack: /diagnostic/test-slack")
    print("   • Monitoreo: /monitoring/metrics")
    print("   • Dashboard: /monitoring/dashboard")
    print("   • Estado Monitor: /monitoring/health")

    print("\n📱 Funcionalidades activas:")
    print("   • ✅ Verificación de firma Slack")
    print(f"   • {'✅' if (GEMINI_ENABLED or MISTRAL_ENABLED or OPENAI_ENABLED) else '⚠️'} SISTEMA DE VERIFICACIÓN TRIPLE CONSOLIDADO")
    print(f"   • {'✅' if GEMINI_ENABLED else '⚠️'} Análisis con Gemini 2.0 Flash")
    print(f"   • {'✅' if MISTRAL_ENABLED else '⚠️'} Análisis con Mistral Pixtral")
    print(f"   • {'✅' if OPENAI_ENABLED else '⚠️'} Análisis con GPT-4o Vision")
    print(f"   • {'✅' if OPENAI_ENABLED else '⚠️'} Consolidación inteligente con GPT-4o")
    print(f"   • {'✅' if bq_client else '⚠️'} Integración con BigQuery")
    print("   • ✅ Contexto de usuarios")
    print("   • ✅ División automática de mensajes largos")
    print("   • ✅ Logging detallado y manejo de errores avanzado")
    print("   • ✅ Monitoreo en tiempo real de requests")
    print("   • ✅ Dashboard de métricas y estadísticas")

    print("\n🚀 Iniciando servidor...")
    app.run(host="0.0.0.0", port=3000, debug=False, threaded=True)