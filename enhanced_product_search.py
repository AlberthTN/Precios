"""
Sistema de búsqueda mejorado de productos que integra el motor de búsqueda
con normalización, fuzzy matching y múltiples estrategias.
"""

import asyncio
import logging
import inspect
import hashlib
import time
from typing import List, Dict, Any, Optional, Tuple
from enhanced_search_engine import EnhancedSearchEngine

# Diccionario expandido de sinónimos para mejorar búsquedas
SYNONYMS = {
    # Quesos y lácteos
    'philadelphia': ['queso crema', 'cream cheese', 'queso philadelphia', 'philadelphia original'],
    'queso crema': ['philadelphia', 'cream cheese', 'queso para untar'],
    'cream cheese': ['philadelphia', 'queso crema', 'queso para untar'],
    'oaxaca': ['queso oaxaca', 'quesillo', 'queso de hebra'],
    'panela': ['queso panela', 'queso fresco'],
    'manchego': ['queso manchego', 'queso amarillo'],
    
    # Leches y lácteos
    'lala': ['leche lala', 'lacteos lala'],
    'alpura': ['leche alpura', 'lacteos alpura'],
    'santa clara': ['leche santa clara', 'lacteos santa clara'],
    
    # Bebidas
    'coca cola': ['coca-cola', 'coke', 'refresco cola'],
    'coca-cola': ['coca cola', 'coke', 'refresco cola'],
    'pepsi': ['pepsi cola', 'refresco pepsi'],
    'sprite': ['refresco sprite', 'refresco lima limon'],
    
    # Panadería
    'bimbo': ['pan bimbo', 'productos bimbo'],
    'wonder': ['pan wonder', 'pan de caja wonder'],
    'marinela': ['productos marinela', 'pastelitos marinela'],
    
    # Botanas
    'sabritas': ['papas sabritas', 'frituras sabritas'],
    'doritos': ['tortillas doritos', 'nachos doritos'],
    'cheetos': ['botana cheetos', 'frituras cheetos'],
    
    # Cereales
    'kelloggs': ['cereales kelloggs', 'kellogg'],
    'nestle': ['cereales nestle', 'productos nestle'],
    
    # Limpieza
    'ariel': ['detergente ariel', 'jabon ariel'],
    'ace': ['blanqueador ace', 'cloro ace'],
    'fabuloso': ['limpiador fabuloso', 'desinfectante fabuloso'],
    
    # Términos genéricos
    'leche': ['lacteo', 'producto lacteo'],
    'queso': ['lacteo', 'producto lacteo', 'dairy'],
    'refresco': ['bebida', 'soda', 'gaseosa'],
    'pan': ['panaderia', 'producto de panaderia'],
    'cereal': ['cereales', 'desayuno'],
    'detergente': ['jabon', 'limpieza', 'lavanderia'],
}

def expand_search_terms(product_name: str) -> List[str]:
    """
    Expandir términos de búsqueda usando sinónimos y marcas populares.
    
    Args:
        product_name: Nombre del producto original
        
    Returns:
        List[str]: Lista de términos expandidos para búsqueda
    """
    terms = [product_name.lower().strip()]
    
    # Buscar sinónimos para palabras clave en el nombre del producto
    for word in product_name.lower().split():
        if word in SYNONYMS:
            terms.extend(SYNONYMS[word])
    
    # Buscar coincidencias parciales en las claves de sinónimos (mejorado)
    product_lower = product_name.lower()
    for key, synonyms in SYNONYMS.items():
        # Buscar en la clave
        if key in product_lower:
            terms.extend(synonyms)
            terms.append(key)
        
        # Buscar en los valores de sinónimos también
        for synonym in synonyms:
            if synonym in product_lower:
                terms.extend(synonyms)
                terms.append(key)
                break
    
    # Eliminar duplicados manteniendo el orden
    unique_terms = []
    for term in terms:
        if term not in unique_terms:
            unique_terms.append(term)
    
    return unique_terms

logger = logging.getLogger(__name__)

# Cache global para evitar consultas repetidas
_search_cache = {}
_cache_expiry = 3600  # 1 hora en segundos

def _get_cache_key(product_name: str, store_name: str, detected_price: Optional[float] = None) -> str:
    """Generar clave única para el cache"""
    cache_data = f"{product_name.lower().strip()}|{store_name.lower().strip()}|{detected_price or 0}"
    return hashlib.md5(cache_data.encode()).hexdigest()

def _is_cache_valid(timestamp: float) -> bool:
    """Verificar si el cache sigue siendo válido"""
    return (time.time() - timestamp) < _cache_expiry

async def enhanced_product_search(products_detected: List[str], store_name: str, 
                                bq_client, detected_prices: Optional[List[float]] = None) -> Dict[str, Any]:
    """
    Realizar búsqueda mejorada de productos usando múltiples estrategias.
    
    Args:
        products_detected: Lista de nombres de productos detectados
        store_name: Nombre de la tienda (ej: "SUCURSAL NETO #100")
        bq_client: Cliente de BigQuery
        detected_prices: Lista opcional de precios detectados
        
    Returns:
        Dict: Resultados de búsqueda con estadísticas y productos encontrados
    """
    if not products_detected or not bq_client:
        return {
            "success": False,
            "message": "No hay productos para buscar o cliente BigQuery no disponible",
            "products_found": [],
            "search_stats": {}
        }
    
    # Extraer ID de tienda
    store_id = None
    if store_name:
        import re
        store_match = re.search(r'#?(\d{2,4})', store_name)
        if store_match:
            store_id = int(store_match.group(1))
    
    logger.info(f"🔍 Iniciando búsqueda mejorada para {len(products_detected)} productos")
    logger.info(f"🏪 Tienda: {store_name} (ID: {store_id})")
    
    # Inicializar motor de búsqueda
    search_engine = EnhancedSearchEngine()
    
    # Resultados consolidados
    all_results = []
    search_stats = {
        "total_products_searched": len(products_detected),
        "products_found": 0,
        "total_queries_executed": 0,
        "successful_strategies": {},
        "failed_searches": []
    }
    
    # Procesar cada producto
    for i, product_name in enumerate(products_detected):
        logger.info(f"\n📦 [{i+1}/{len(products_detected)}] Buscando: '{product_name}'")
        
        # Obtener precio detectado si está disponible
        detected_price = detected_prices[i] if detected_prices and i < len(detected_prices) else None
        
        # Verificar cache primero
        cache_key = _get_cache_key(product_name, store_name, detected_price)
        if cache_key in _search_cache:
            cache_entry = _search_cache[cache_key]
            if _is_cache_valid(cache_entry['timestamp']):
                logger.info(f"   💾 Usando resultado desde cache")
                cached_results = cache_entry['results']
                all_results.extend(cached_results)
                search_stats["products_found"] += 1 if cached_results else 0
                continue
        
        # Generar estrategias de búsqueda
        search_queries = search_engine.generate_search_queries(
            product_name, 
            store_id=store_id, 
            price=detected_price
        )
        
        product_results = []
        successful_strategy = None
        
        # Ejecutar estrategias en orden de prioridad
        for query_info in search_queries:
            try:
                logger.info(f"   🎯 Estrategia: {query_info['strategy']}")
                
                # Ejecutar consulta en BigQuery
                results = bq_client.execute_query(query_info['query'])
                search_stats["total_queries_executed"] += 1
                
                # Verificar y manejar si results es awaitable ANTES de usar len()
                if inspect.isawaitable(results):
                    logger.warning(f"   ⚠️ execute_query devolvió un objeto awaitable, intentando resolverlo...")
                    try:
                        results = await results
                        logger.info(f"   ✅ Awaitable resuelto exitosamente")
                    except Exception as coroutine_error:
                        logger.error(f"   ❌ Error resolviendo awaitable: {coroutine_error}")
                        continue
                
                # Normalizar a lista si es iterable pero no lista/tupla
                if results is None:
                    logger.info(f"   ℹ️ Sin resultados para la estrategia {query_info['strategy']}")
                    continue
                if not isinstance(results, (list, tuple)):
                    try:
                        results = list(results)
                    except Exception as conv_err:
                        logger.error(f"   ❌ 'results' no es iterable: {type(results)} ({conv_err})")
                        continue
                
                # Ahora verificar len() después de todas las validaciones
                logger.info(f"   📊 Encontrados {len(results)} resultados con estrategia {query_info['strategy']}")
                
                if len(results) > 0:  # Cambiar condición para aceptar CUALQUIER resultado
                    # Clasificar resultados por relevancia
                    ranked_results = search_engine.rank_results(
                        results, product_name, detected_price
                    )
                    
                    # Tomar TODOS los resultados relevantes (no solo 5)
                    max_results = min(len(ranked_results), 50)  # Máximo 50 por estrategia
                    best_results = ranked_results[:max_results]
                    
                    for result, score in best_results:
                        try:
                            result['relevance_score'] = float(score * 100.0)
                        except Exception:
                            result['relevance_score'] = 0.0
                        product_results.append(result)
                    
                    successful_strategy = query_info['strategy']
                    
                    # Actualizar estadísticas
                    if successful_strategy not in search_stats["successful_strategies"]:
                        search_stats["successful_strategies"][successful_strategy] = 0
                    search_stats["successful_strategies"][successful_strategy] += len(best_results)
                    
                    # NO ROMPER EL LOOP - Continuar con más estrategias para obtener más resultados
                    logger.info(f"   ✅ Estrategia {query_info['strategy']} agregó {len(best_results)} resultados")
                else:
                    logger.info(f"   ❌ Sin resultados para estrategia {query_info['strategy']}")
                    
            except Exception as e:
                logger.error(f"   ❌ Error en estrategia {query_info['strategy']}: {e}")
                continue
        
        # Procesar resultados del producto
        if product_results:
            search_stats["products_found"] += 1
            
            # Eliminar duplicados por nombre de producto pero mantener variaciones
            seen_products = {}
            unique_results = []
            for result in product_results:
                product_key = result.get('Nombre_Sku', '').upper().strip()
                if product_key:
                    # Mantener el resultado con mejor relevancia para cada producto único
                    current_score = result.get('relevance_score', 0)
                    if product_key not in seen_products or current_score > seen_products[product_key]['relevance_score']:
                        seen_products[product_key] = result
            
            # Convertir a lista y ordenar por relevancia
            unique_results = list(seen_products.values())
            unique_results.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
            
            # Agregar metadatos
            for result in unique_results:
                result['original_search'] = product_name
                result['successful_strategy'] = successful_strategy or "MULTIPLE_STRATEGIES"
                result['detected_price'] = detected_price
            
            all_results.extend(unique_results)
            logger.info(f"   ✅ {len(unique_results)} productos únicos encontrados para '{product_name}'")
            
            # Guardar en cache
            _search_cache[cache_key] = {
                'results': unique_results.copy(),
                'timestamp': time.time()
            }
        else:
            search_stats["failed_searches"].append({
                "product": product_name,
                "detected_price": detected_price,
                "strategies_tried": len(search_queries)
            })
            logger.info(f"   ❌ Producto no encontrado después de {len(search_queries)} estrategias")
            
            # Guardar resultado vacío en cache para evitar repetir búsquedas fallidas
            _search_cache[cache_key] = {
                'results': [],
                'timestamp': time.time()
            }
    
    # Calcular estadísticas finales
    total_unique_products = len(set(result.get('Nombre_Sku', '') for result in all_results))
    success_rate = (search_stats["products_found"] / search_stats["total_products_searched"]) * 100
    
    logger.info(f"\n📊 RESUMEN DE BÚSQUEDA OPTIMIZADA:")
    logger.info(f"   • Productos buscados: {search_stats['total_products_searched']}")
    logger.info(f"   • Productos con resultados: {search_stats['products_found']}")
    logger.info(f"   • Total resultados encontrados: {len(all_results)}")
    logger.info(f"   • Productos únicos: {total_unique_products}")
    logger.info(f"   • Tasa de éxito: {success_rate:.1f}%")
    logger.info(f"   • Consultas ejecutadas: {search_stats['total_queries_executed']}")
    logger.info(f"   • Estrategias exitosas: {list(search_stats['successful_strategies'].keys())}")
    
    return {
        "success": len(all_results) > 0,  # Éxito si hay CUALQUIER resultado
        "message": f"Búsqueda completada. {len(all_results)} resultados encontrados para {search_stats['products_found']}/{search_stats['total_products_searched']} productos",
        "products_found": all_results,
        "search_stats": search_stats,
        "success_rate": success_rate,
        "total_results": len(all_results),
        "unique_products": total_unique_products
    }

def format_enhanced_search_results(search_results: Dict[str, Any], store_name: str) -> str:
    """
    Formatear los resultados de búsqueda mejorada para mostrar en Slack.
    
    Args:
        search_results: Resultados de la búsqueda mejorada
        store_name: Nombre de la tienda
        
    Returns:
        str: Mensaje formateado para Slack
    """
    if not search_results.get("success"):
        return f"""🔍 **BÚSQUEDA MEJORADA - {store_name}**

❌ **No se encontraron productos en la base de datos**

🎯 **ESTADÍSTICAS:**
• Productos buscados: {search_results.get('search_stats', {}).get('total_products_searched', 0)}
• Consultas ejecutadas: {search_results.get('search_stats', {}).get('total_queries_executed', 0)}

💡 **POSIBLES CAUSAS:**
• Los productos pueden no estar registrados en esta sucursal
• Los nombres pueden diferir significativamente de los registrados
• La base de datos puede no estar actualizada para esta ubicación"""

    products = search_results.get("products_found", [])
    stats = search_results.get("search_stats", {})
    
    # Agrupar productos por búsqueda original
    grouped_products = {}
    for product in products:
        original = product.get('original_search', 'Desconocido')
        if original not in grouped_products:
            grouped_products[original] = []
        grouped_products[original].append(product)
    
    # Construir mensaje
    message_lines = [
        f"🔍 **BÚSQUEDA MEJORADA - {store_name}**",
        "",
        f"✅ **Productos encontrados:** {len(products)}",
        "",
    ]
    
    for original, items in grouped_products.items():
        message_lines.append(f"• **Búsqueda:** {original}")
        for item in items[:5]:  # Mostrar hasta 5 por grupo
            nombre = item.get('Nombre_Sku', item.get('Descripcion', 'Desconocido'))
            precio_bd = item.get('Precio_Neto', item.get('precio'))
            precio_img = item.get('detected_price')
            estrategia = item.get('successful_strategy', 'N/A')
            # Normalizar precios
            try:
                precio_bd_val = float(precio_bd) if precio_bd is not None else None
            except Exception:
                precio_bd_val = None
            try:
                precio_img_val = float(precio_img) if precio_img is not None else None
            except Exception:
                precio_img_val = None
            # Calcular diferencia
            diff_str = "N/D"
            if precio_bd_val is not None and precio_img_val is not None:
                diff = precio_img_val - precio_bd_val
                sign = "+" if diff > 0 else "-" if diff < 0 else "±"
                diff_str = f"{sign}${abs(diff):.2f}"
            # Formatear precios
            precio_bd_str = f"${precio_bd_val:.2f}" if precio_bd_val is not None else "N/D"
            precio_img_str = f"${precio_img_val:.2f}" if precio_img_val is not None else "No detectado"
            # Relevancia
            try:
                relevance = float(item.get('relevance_score', 0.0))
            except Exception:
                relevance = 0.0
            message_lines.append(f"   - {nombre} — BD: {precio_bd_str} | IMG: {precio_img_str} | DIF: {diff_str} ({estrategia})")
            message_lines.append(f"      • :star: Relevancia: {relevance:.1f}/100")
        message_lines.append("")
    
    message_lines.append("📊 **RESUMEN:**")
    message_lines.append(f"• Búsquedas: {stats.get('total_products_searched', 0)}")
    message_lines.append(f"• Encontrados: {stats.get('products_found', 0)}")
    message_lines.append(f"• Consultas: {stats.get('total_queries_executed', 0)}")
    message_lines.append(f"• Tasa de éxito: {search_results.get('success_rate', 0):.1f}%")
    
    return "\n".join(message_lines)

# Función de prueba
async def test_enhanced_search():
    """Función de prueba para el sistema de búsqueda mejorado."""
    print("🧪 PROBANDO SISTEMA DE BÚSQUEDA MEJORADO")
    print("=" * 60)
    
    # Simular productos detectados del ejemplo del usuario
    test_products = [
        "TRAPO DE COCINA",
        "SCOTCH-BRITE",
        "JUMBO ESPONJAS DE METAL", 
        "DETERGENTE LIQUIDO LAVATRASTES",
        "AXION",
        "BOLSAS BASURA"
    ]
    
    test_prices = [12.0, None, 12.90, 24.90, 45.0, 20.0]
    
    # Simular cliente BigQuery (en prueba real usaríamos el cliente real)
    class MockBQClient:
        def execute_query(self, query):
            # Simular algunos resultados con más campos y scoring de relevancia
            return [
                {"Nombre_Sku": "TRAPO COCINA MULTICOLOR 15 PZS", "Precio_Neto": 12.50, "Articulo_BAE": "TRC001", "categoria": "LIMPIEZA", "marca": "GENERICA", "relevance_score": 3},
                {"Nombre_Sku": "SCOTCH BRITE FIBRA AMARILLA", "Precio_Neto": 8.90, "Articulo_BAE": "SCB001", "categoria": "LIMPIEZA", "marca": "3M", "relevance_score": 2}
            ]
    
    mock_client = MockBQClient()
    
    # Ejecutar búsqueda
    results = await enhanced_product_search(
        test_products, 
        "SUCURSAL NETO #100", 
        mock_client, 
        test_prices
    )
    
    # Mostrar resultados
    formatted_message = format_enhanced_search_results(results, "SUCURSAL NETO #100")
    print(formatted_message)

if __name__ == "__main__":
    asyncio.run(test_enhanced_search())