import os
import json
import base64
import time
import asyncio
import concurrent.futures
import uuid
import threading
import re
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
        p = urlparse(url)
        return p.scheme == "https" and (p.netloc == "files.slack.com" or p.netloc.endswith(".slack.com"))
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
                    return final_text
                else:
                    print("❌ OCR fallback no encontró etiquetas")
                    return "❌ No se detectaron etiquetas de precios en la imagen."
            except Exception as e:
                print(f"❌ Error en OCR fallback: {e}")
                return "❌ Error en análisis OCR de emergencia."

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
                                # Usar el texto completo o construir nombre del producto
                                if product.get('name'):
                                    product_names.append(product['name'])
                                elif product.get('brand') and product.get('text'):
                                    # Usar marca + texto si está disponible
                                    product_names.append(f"{product['brand']} {product['text'][:50]}")
                                else:
                                    # Usar el texto completo como fallback
                                    product_names.append(product.get('text', '')[:100])
                                
                                # Agregar precio si está disponible
                                if product.get('price'):
                                    detected_prices.append(product['price'])
                                else:
                                    detected_prices.append(None)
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
                            
                            # Generar comparación de precios entre imagen y base de datos
                            try:
                                price_comparison = create_price_comparison(search_results['products_found'], consolidated_analysis, products_data)
                                print("✅ Comparación de precios generada")
                                
                                # Combinar análisis consolidado, búsqueda y comparación de precios
                                final_response = f"{consolidated_analysis}\n\n{search_formatted}\n\n{price_comparison}"
                                return final_response
                            except Exception as comparison_error:
                                print(f"⚠️ Error generando comparación de precios: {comparison_error}")
                                # Fallback: devolver sin comparación de precios
                                final_response = f"{consolidated_analysis}\n\n{search_formatted}"
                                return final_response
                        else:
                            print("ℹ️ No se encontraron productos en BigQuery")
                            # Agregar mensaje informativo sobre la búsqueda
                            search_info = f"\n\n🔍 **BÚSQUEDA EN BASE DE DATOS - {store_name}**\n\n❌ No se encontraron productos coincidentes en la base de datos.\n💡 Los productos pueden no estar registrados en esta sucursal o tener nombres diferentes."
                            return f"{consolidated_analysis}{search_info}"
                    else:
                        print("ℹ️ BigQuery no disponible")
                        return consolidated_analysis
                        
                except Exception as search_error:
                    print(f"⚠️ Error en búsqueda BigQuery: {search_error}")
                    # Devolver análisis consolidado sin búsqueda
                    return consolidated_analysis
                
            else:
                print("❌ Error en consolidación, devolviendo análisis individual")
                # Fallback: devolver el mejor análisis individual
                if gpt4o_result and not isinstance(gpt4o_result, Exception):
                    return f":robot_face: **ANÁLISIS GPT-4o VISION - {store_name}**\n\n{gpt4o_result}"
                elif gemini_result and not isinstance(gemini_result, Exception):
                    return f":robot_face: **ANÁLISIS GEMINI 2.0 FLASH - {store_name}**\n\n{gemini_result}"
                elif mistral_result and not isinstance(mistral_result, Exception):
                    return f":robot_face: **ANÁLISIS MISTRAL - {store_name}**\n\n{mistral_result}"
        
        return "❌ Error: No se pudo completar ningún análisis de visión"
        
    except Exception as e:
        print(f"❌ Error en sistema de verificación triple: {e}")
        return f"❌ Error en análisis: {str(e)}"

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

@app.route("/slack/events", methods=["POST"])
def slack_events():
    """Endpoint principal para eventos de Slack"""
    try:
        # Verificar firma de Slack
        timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
        signature = request.headers.get("X-Slack-Signature", "")
        
        data = request.json
        if "challenge" not in data:
            if not signature_verifier.is_valid_request(
                body=request.get_data(),
                headers={
                    "X-Slack-Request-Timestamp": timestamp,
                    "X-Slack-Signature": signature
                }
            ):
                print("❌ Firma de Slack inválida")
                return jsonify({"error": "Invalid signature"}), 403
        
        # Manejar challenge de verificación
        if "challenge" in data:
            challenge_value = data["challenge"]
            print("✅ Challenge de Slack recibido")
            return challenge_value, 200, {'Content-Type': 'text/plain'}
        
        # Procesar eventos
        if data.get("type") == "event_callback":
            event = data["event"]
            
            print(f"📨 Evento recibido: {event.get('type')}")
            print(f"👤 Usuario: {event.get('user')}")
            print(f"📢 Canal: {event.get('channel')}")
            
            # Ignorar mensajes del bot
            if event.get("bot_id"):
                print("🤖 Ignorando mensaje del bot")
                return jsonify({"status": "ok"})
            
            # Procesar mensaje
            if event["type"] == "message":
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
                except Exception as react_err:
                    print(f"⚠️ No se pudo añadir reacción ojitos: {react_err}")
                
                if SAFE_LOGGING:
                    print("💬 Mensaje recibido (contenido oculto)")
                else:
                    print(f"💬 Mensaje: '{_redact_text(message_text, 120)}'")
                
                # Procesar imágenes si existen
                images_data = []
                if "files" in event:
                    for file_info in event["files"]:
                        if file_info["mimetype"].startswith("image/"):
                            print(f"📎 Imagen detectada: {file_info['name']}")
                            image_base64 = download_slack_image(file_info)
                            if image_base64:
                                images_data.append({
                                    'name': file_info['name'],
                                    'data': f"data:image/jpeg;base64,{image_base64}",
                                    'url': file_info.get('url_private', '')
                                })
                
                # Función asíncrona para procesar el mensaje
                async def process_message():
                    try:
                        if images_data:
                            # Procesar imagen con el sistema de verificación triple
                            print(f"🖼️ Procesando {len(images_data)} imagen(es) con sistema consolidado")
                            
                            # Detectar posibles tiendas mencionadas en el texto
                            def detect_store_candidates(text):
                                t = (text or "").lower()
                                candidates = []
                                numbers = []
                                for m in re.findall(r"(?:#\s*(\d+)|tienda\s*(\d+)|sucursal\s*(\d+))", t):
                                    numbers.extend([n for n in m if n])
                                def add(base):
                                    if numbers:
                                        for n in numbers:
                                            label = f"{base} #{n}"
                                            if label not in candidates:
                                                candidates.append(label)
                                    else:
                                        if base not in candidates:
                                            candidates.append(base)
                                if "neto" in t:
                                    add("SUCURSAL NETO")
                                if "walmart" in t:
                                    add("WALMART")
                                if "soriana" in t:
                                    add("SORIANA")
                                if "oxxo" in t:
                                    add("OXXO")
                                if not candidates:
                                    candidates.append("SUCURSAL NETO #100")
                                return candidates
                            
                            store_candidates = detect_store_candidates(message_text)
                            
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
                            for idx, img in enumerate(images_data, start=1):
                                try:
                                    image_url = img.get('url') or img.get('data')
                                    img_name = img.get('name', f'Imagen {idx}')
                                    print(f"🔄 Analizando foto {idx}/{total}: {img_name}")
                                    store_name = store_for_index(idx, total, store_candidates)
                                    consolidated_response = await analyze_with_mistral_ocr(image_url, store_name)
                                    
                                    if consolidated_response:
                                        link_url = img.get("url")
                                        link_line = f"• 🔗 Enlace: {link_url}" if link_url else "• 🔗 Enlace: N/A"
                                        header = f"📸 *Foto {idx}/{total} — {img_name}*\n• 🏪 Tienda: {store_name}\n{link_line}\n\n"
                                        print(f"📤 Enviando respuesta {idx}/{total} ({len(consolidated_response)} caracteres)...")
                                        send_ok = send_slack_message(channel, header + consolidated_response)
                                        if send_ok:
                                            print("✅ Respuesta enviada exitosamente")
                                            successes += 1
                                            store_success[store_name] = store_success.get(store_name, 0) + 1
                                        else:
                                            print("❌ Error enviando respuesta")
                                            failures += 1
                                            store_fail[store_name] = store_fail.get(store_name, 0) + 1
                                    else:
                                        error_msg = f"❌ No pude analizar la foto {idx}/{total} ({img_name})."
                                        send_slack_message(channel, error_msg)
                                        failures += 1
                                        store_fail[store_name] = store_fail.get(store_name, 0) + 1
                                except Exception as per_image_err:
                                    print(f"❌ Error procesando foto {idx}: {per_image_err}")
                                    error_msg = f"❌ Error procesando la foto {idx}/{total} ({img_name}): {str(per_image_err)}"
                                    send_slack_message(channel, error_msg)
                                    failures += 1
                                    store_fail[store_name] = store_fail.get(store_name, 0) + 1
                            
                            # Resumen final y actualización de reacción
                            base_summary = f"📊 Resultado: {successes} foto(s) analizada(s) correctamente, {failures} con error."
                            if len(store_candidates) > 1:
                                details = "\n".join([f"• {s}: {store_success.get(s, 0)} OK, {store_fail.get(s, 0)} error." for s in store_candidates])
                                summary = base_summary + f"\n\n🏪 Por tienda:\n{details}"
                            else:
                                s = store_candidates[0]
                                summary = base_summary + f"\n\n🏪 Tienda: {s} — {store_success.get(s, 0)} OK, {store_fail.get(s, 0)} error."
                            send_slack_message(channel, summary)
                            try:
                                if failures == 0 and successes > 0:
                                    set_reaction_success(channel, message_ts)
                                else:
                                    set_reaction_error(channel, message_ts)
                            except Exception as err:
                                print(f"⚠️ No se pudo actualizar reacción: {err}")
                        else:
                            # Sin imagen, respuesta contextual
                            response = "¡Hola! 👀 Soy tu asistente de análisis de productos.\n\n📸 *Para ayudarte mejor, comparte una imagen de productos* y te daré un análisis detallado con:\n\n• 🔍 Identificación de productos y precios\n• 🏷️ Marcas y presentaciones\n• 💰 Comparación con base de datos\n• 📊 Diferencia de precios si aplica\n\nTambién puedo buscar productos detectados en tus imágenes en la base de datos de la sucursal para verificar precios y presentaciones."
                            send_slack_message(channel, response)
                            try:
                                set_reaction_success(channel, message_ts)
                            except Exception as err:
                                print(f"⚠️ No se pudo actualizar reacción a éxito: {err}")
                    
                    except Exception as e:
                        print(f"❌ Error procesando mensaje: {e}")
                        error_msg = f"❌ Lo siento, hubo un error procesando tu mensaje: {str(e)}"
                        send_slack_message(channel, error_msg)
                    
                    finally:
                        # Remover el mensaje del conjunto de procesamiento
                        processing_messages.discard(message_id)
                        print(f"🧹 Procesamiento completado para mensaje {message_id}")
                
                # Ejecutar de forma asíncrona
                try:
                    def run_async_task():
                        asyncio.run(process_message())
                    
                    thread = threading.Thread(target=run_async_task)
                    thread.daemon = True
                    thread.start()
                    
                    return jsonify({"status": "ok"})
                    
                except Exception as e:
                    processing_messages.discard(message_id)
                    print(f"❌ Error ejecutando proceso asíncrono: {e}")
                    return jsonify({"error": str(e)}), 500
        
        return jsonify({"status": "ok"})
        
    except Exception as e:
        print(f"❌ Error en slack_events: {e}")
        return jsonify({"error": str(e)}), 500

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

if __name__ == "__main__":
    print("\n🎯 Configuración del servidor:")
    print("   • Puerto: 3000")
    print("   • Host: 0.0.0.0 (accesible externamente)")
    print("   • Endpoint Slack: /slack/events")
    print("   • Salud: /health")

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

    print("\n🚀 Iniciando servidor...")
    app.run(host="0.0.0.0", port=3000, debug=False, threaded=True)