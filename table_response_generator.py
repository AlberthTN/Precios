"""
Generador de respuestas en formato tabla PNG para Slack.
Integra la generación HTML, conversión a imagen y envío por Slack.
"""

import os
import tempfile
import logging
from typing import Dict, List, Optional, Any, Tuple
from html_table_generator import HTMLTableGenerator
from html_to_image_converter import HTMLToImageConverter

logger = logging.getLogger(__name__)

class TableResponseGenerator:
    """Generador de respuestas en formato tabla PNG para Slack."""
    
    def __init__(self, slack_client):
        """
        Inicializar el generador.
        
        Args:
            slack_client: Cliente de Slack para envío de archivos
        """
        self.slack_client = slack_client
        self.html_generator = HTMLTableGenerator()
        self.image_converter = HTMLToImageConverter()
        
    def generate_table_response(self, 
                              analysis_results: Dict[str, Any],
                              search_results: Dict[str, Any],
                              image_urls: List[str],
                              store_name: str = "Tienda") -> Tuple[bool, str, Optional[bytes]]:
        """
        Genera una tabla PNG con los resultados del análisis.
        
        Args:
            analysis_results: Resultados del análisis de IA
            search_results: Resultados de búsqueda en BigQuery
            image_urls: URLs de las imágenes analizadas
            store_name: Nombre de la tienda
        
        Returns:
            Tupla (éxito, mensaje, bytes_imagen)
        """
        try:
            # Preparar datos para la tabla
            table_data = self._prepare_table_data(
                analysis_results, 
                search_results, 
                image_urls, 
                store_name
            )
            
            # Generar HTML
            html_content = self.html_generator.generate_analysis_table(
                products_data=table_data['products'],
                search_results=search_results,
                store_name=store_name,
                image_urls=image_urls
            )
            
            # Convertir a PNG
            success, message, image_bytes = self.image_converter.convert_html_to_png(
                html_content, 
                width=1400, 
                height=None
            )
            
            if success:
                logger.info(f"Tabla PNG generada exitosamente: {message}")
                return True, message, image_bytes
            else:
                logger.error(f"Error generando tabla PNG: {message}")
                return False, message, None
                
        except Exception as e:
            error_msg = f"Error en generate_table_response: {e}"
            logger.error(error_msg)
            return False, error_msg, None
    
    def _prepare_table_data(self, 
                           analysis_results: Dict[str, Any],
                           search_results: Dict[str, Any],
                           image_urls: List[str],
                           store_name: str) -> Dict[str, Any]:
        """
        Prepara los datos para la generación de la tabla.
        
        Args:
            analysis_results: Resultados del análisis
            search_results: Resultados de búsqueda
            image_urls: URLs de imágenes
            store_name: Nombre de la tienda
        
        Returns:
            Diccionario con datos estructurados para la tabla
        """
        try:
            # Extraer productos del análisis
            products_from_analysis = self._extract_products_from_analysis(analysis_results)
            
            # Extraer productos de la búsqueda
            products_from_search = self._extract_products_from_search(search_results)
            
            # Combinar y estructurar datos
            combined_products = self._combine_product_data(
                products_from_analysis, 
                products_from_search, 
                image_urls
            )
            
            return {
                'store_name': store_name,
                'products': combined_products,
                'summary': {
                    'total_products_analyzed': len(products_from_analysis),
                    'total_products_found_db': len(products_from_search),
                    'total_images': len(image_urls)
                },
                'analysis_timestamp': self._get_current_timestamp()
            }
            
        except Exception as e:
            logger.error(f"Error preparando datos de tabla: {e}")
            return {
                'store_name': store_name,
                'products': [],
                'summary': {'error': str(e)},
                'analysis_timestamp': self._get_current_timestamp()
            }
    
    def _extract_products_from_analysis(self, analysis_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extrae productos del análisis de IA."""
        products = []
        
        try:
            # Si analysis_results es un string, intentar parsearlo
            if isinstance(analysis_results, str):
                # Buscar patrones de productos más específicos
                import re
                
                # Patrón mejorado para detectar productos con precios
                # Buscar líneas que contengan nombres de productos y precios
                lines = analysis_results.split('\n')
                
                # Primero, buscar productos en formato estructurado (PRODUCTO X: ... MARCA: ... PRECIO:)
                current_product = {}
                in_product_section = False
                
                for line in lines:
                    line = line.strip()
                    if not line:
                        continue
                    
                    # Detectar inicio de producto estructurado
                    product_header_match = re.match(r'PRODUCTO\s+\d+:', line, re.IGNORECASE)
                    if product_header_match:
                        # Si ya teníamos un producto en proceso, guardarlo
                        if current_product.get('name') and current_product.get('price'):
                            products.append({
                                'name': current_product['name'],
                                'price': current_product['price'],
                                'price_text': current_product['price_text'],
                                'source': 'analysis'
                            })
                        # Iniciar nuevo producto
                        current_product = {}
                        in_product_section = True
                        continue
                    
                    # Si estamos en una sección de producto, buscar MARCA y PRECIO
                    if in_product_section:
                        # Buscar MARCA: Nombre
                        marca_match = re.match(r'[-\s]*MARCA:\s*(.+)', line, re.IGNORECASE)
                        if marca_match:
                            current_product['name'] = marca_match.group(1).strip()
                            continue
                        
                        # Buscar PRECIO: $XX.XX
                        precio_match = re.match(r'[-\s]*PRECIO:\s*\$?(\d+\.?\d*)', line, re.IGNORECASE)
                        if precio_match:
                            try:
                                price_value = float(precio_match.group(1))
                                current_product['price'] = price_value
                                current_product['price_text'] = f"${precio_match.group(1)}"
                            except ValueError:
                                pass
                            continue
                        
                        # Si encontramos una línea que no es parte del producto actual, salir de la sección
                        if not line.startswith('-') and not re.match(r'(MARCA|PRECIO|CATEGORÍA|UBICACIÓN):', line, re.IGNORECASE):
                            in_product_section = False
                
                # Guardar el último producto si existe
                if current_product.get('name') and current_product.get('price'):
                    products.append({
                        'name': current_product['name'],
                        'price': current_product['price'],
                        'price_text': current_product['price_text'],
                        'source': 'analysis'
                    })
                
                # Si no encontramos productos estructurados, usar patrones de línea única
                if not products:
                    for line in lines:
                        line = line.strip()
                        if not line:
                            continue
                        
                        # Buscar patrones como "1. Scotch-Brite - Precio: $16.90" o "Axion $45.00"
                        product_price_patterns = [
                            # Patrón para "1. Scotch-Brite - Precio: $16.90" - captura solo el nombre antes de "Precio"
                            r'(\d+\.\s*)?([A-Za-z][A-Za-z0-9\s\-]+?)\s*[-–—]\s*Precio:?\s*\$(\d+\.?\d*)',
                            # Patrón para "Axion $45.00" - nombre seguido directamente de precio
                            r'([A-Za-z][A-Za-z0-9\s\-]+?)\s*\$(\d+\.?\d*)',
                            # Patrón para "Producto - $45.00" - nombre con guión antes del precio
                            r'([A-Za-z][A-Za-z0-9\s\-]+?)\s*[-–—]\s*\$(\d+\.?\d*)',
                            # Patrón para "1. Producto: $45.00" - nombre con dos puntos
                            r'(\d+\.\s*)?([A-Za-z][A-Za-z0-9\s\-]+?)\s*:\s*\$(\d+\.?\d*)'
                        ]
                        
                        for pattern in product_price_patterns:
                            matches = re.findall(pattern, line, re.IGNORECASE)
                            for match in matches:
                                if len(match) == 3:  # Patrón con número, nombre, precio
                                    _, name, price_str = match
                                elif len(match) == 2:  # Patrón con nombre, precio
                                    name, price_str = match
                                else:
                                    continue
                                
                                name = name.strip()
                                # Limpiar el nombre del producto removiendo palabras no deseadas
                                name = re.sub(r'\b(precio|price)\b', '', name, flags=re.IGNORECASE).strip()
                                name = re.sub(r'[-–—\s]+$', '', name).strip()  # Remover guiones y espacios al final
                                
                                if len(name) < 3:  # Nombre muy corto, probablemente no es válido
                                    continue
                                
                                try:
                                    price_value = float(price_str)
                                    products.append({
                                        'name': name,
                                        'price': price_value,
                                        'price_text': f"${price_str}",
                                        'source': 'analysis'
                                    })
                                    break  # Solo tomar el primer match por línea
                                except ValueError:
                                    continue
                
                # Si no encontramos productos con el método anterior, usar método de fallback
                if not products:
                    # Buscar secciones de productos estructuradas
                    product_section_match = re.search(r'PRODUCTOS DETECTADOS.*?(?=ETIQUETAS DE PRECIOS|RESUMEN|$)', analysis_results, re.DOTALL | re.IGNORECASE)
                    
                    if product_section_match:
                        product_section = product_section_match.group()
                        
                        # Buscar cada producto individual
                        product_matches = re.findall(r'PRODUCTO \d+:(.*?)(?=PRODUCTO \d+:|ETIQUETAS DE PRECIOS|RESUMEN|$)', product_section, re.DOTALL | re.IGNORECASE)
                        
                        for product_match in product_matches:
                            product_data = {'source': 'analysis'}
                            
                            # Extraer información específica del producto
                            name_match = re.search(r'(?:MARCA|NOMBRE):\s*([^\n]+)', product_match, re.IGNORECASE)
                            if name_match:
                                product_data['name'] = name_match.group(1).strip()
                            
                            # Mejorar extracción de precios
                            price_match = re.search(r'PRECIO:\s*\$?([\d,]+\.?\d*)', product_match, re.IGNORECASE)
                            if price_match:
                                price_str = price_match.group(1).replace(',', '')
                                try:
                                    product_data['price'] = float(price_str)
                                    product_data['price_text'] = f"${price_str}"
                                except ValueError:
                                    product_data['price'] = None
                                    product_data['price_text'] = 'No detectado'
                            else:
                                product_data['price'] = None
                                product_data['price_text'] = 'No detectado'
                            
                            # Solo agregar si tenemos al menos nombre o precio
                            if 'name' in product_data or product_data.get('price'):
                                if 'name' not in product_data:
                                    product_data['name'] = 'Producto detectado'
                                products.append(product_data)
            
            # Si es un diccionario, extraer productos estructurados
            elif isinstance(analysis_results, dict):
                # Priorizar productos estructurados si están disponibles
                if 'products' in analysis_results and analysis_results['products']:
                    for product in analysis_results['products']:
                        price_value = product.get('price')
                        if isinstance(price_value, str):
                            price_str = price_value.replace('$', '').replace(',', '')
                            try:
                                price_value = float(price_str)
                            except ValueError:
                                price_value = None
                        
                        products.append({
                            'name': product.get('name', 'Producto sin nombre'),
                            'price': price_value,
                            'price_text': product.get('price_text', product.get('price', 'No detectado')),
                            'source': 'analysis'
                        })
                # Solo si no hay productos estructurados, intentar extraer del texto
                elif 'text' in analysis_results and analysis_results['text']:
                    text_content = analysis_results['text']
                    # Usar el método de extracción de texto recursivamente
                    text_products = self._extract_products_from_analysis(text_content)
                    products.extend(text_products)
            
            # Log para debugging
            logger.info(f"Productos extraídos del análisis: {len(products)}")
            for i, product in enumerate(products[:3]):  # Log primeros 3 productos
                logger.info(f"  Producto {i+1}: {product.get('name', 'Sin nombre')} - {product.get('price_text', 'Sin precio')} (valor: {product.get('price')})")
            
        except Exception as e:
            logger.error(f"Error extrayendo productos del análisis: {e}")
        
        return products
    
    def _extract_products_from_search(self, search_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extrae productos de los resultados de búsqueda."""
        products = []
        
        # 🖨️ IMPRIMIR ESTRUCTURA COMPLETA DE search_results
        print("\n" + "="*60)
        print("🔍 DEBUG: ESTRUCTURA COMPLETA DE search_results")
        print("="*60)
        print(f"📊 search_results keys: {list(search_results.keys()) if search_results else 'None'}")
        print(f"✅ success: {search_results.get('success') if search_results else 'None'}")
        print(f"📝 message: {search_results.get('message') if search_results else 'None'}")
        print(f"📦 products_found count: {len(search_results.get('products_found', [])) if search_results else 0}")
        
        if search_results and search_results.get('products_found'):
            print(f"\n🏷️ PRIMER PRODUCTO ENCONTRADO:")
            first_product = search_results['products_found'][0]
            for key, value in first_product.items():
                print(f"   {key}: {value}")
        print("="*60 + "\n")
        
        try:
            if search_results and search_results.get('success'):
                products_found = search_results.get('products_found', [])
                
                for product in products_found:
                    # 🖨️ IMPRIMIR CADA PRODUCTO DE BIGQUERY
                    print(f"\n📦 PRODUCTO BigQuery #{len(products)+1}:")
                    print("-" * 40)
                    for field, value in product.items():
                        print(f"   {field}: {value}")
                    print("-" * 40)
                    
                    # CORREGIR: Usar los campos correctos de BigQuery
                    product_name = (product.get('Nombre_Sku') or 
                                  product.get('FCARTICULO') or 
                                  product.get('name') or 
                                  'Producto sin nombre')
                    
                    product_price = (product.get('Precio_Neto') or 
                                   product.get('FNPRECIO') or 
                                   product.get('price') or 
                                   'No disponible')
                    
                    products.append({
                        'name': product_name,
                        'Nombre_Sku': product.get('Nombre_Sku'),  # Mantener campo original
                        'original_search': product.get('original_search'),  # Campo de búsqueda original
                        'price_db': product_price,
                        'Precio_Neto': product.get('Precio_Neto'),  # Mantener campo original
                        'FNPRECIO': product.get('FNPRECIO'),  # Para compatibilidad
                        'cost_db': product.get('FNCOSTO', 'No disponible'),
                        'base_price_db': product.get('FNPRECIOBASE', 'No disponible'),
                        'store_id': product.get('FITIENDAID', 'N/A'),
                        'relevance_score': product.get('relevance_score'),
                        'successful_strategy': product.get('successful_strategy'),
                        'detected_price': product.get('detected_price'),
                        'source': 'database'
                    })
                    
        except Exception as e:
            logger.error(f"Error extrayendo productos de búsqueda: {e}")
        
        return products
    
    def _combine_product_data(self, 
                            analysis_products: List[Dict[str, Any]], 
                            search_products: List[Dict[str, Any]], 
                            image_urls: List[str]) -> List[Dict[str, Any]]:
        """Combina datos de productos del análisis y búsqueda."""
        combined = []
        
        try:
            import re
            
            # Función mejorada para normalizar nombres
            def normalize_name(name: str) -> str:
                if not name:
                    return ""
                # Convertir a minúsculas y limpiar
                normalized = name.lower().strip()
                # Reemplazar guiones y otros separadores por espacios
                normalized = re.sub(r'[-_/\\]', ' ', normalized)
                # Remover caracteres especiales excepto espacios
                normalized = re.sub(r'[^\w\s]', '', normalized)
                # Normalizar espacios múltiples
                normalized = re.sub(r'\s+', ' ', normalized)
                return normalized.strip()
            
            # Función mejorada para calcular similitud
            def calculate_similarity(name1: str, name2: str) -> float:
                if not name1 or not name2:
                    return 0.0
                
                norm1 = normalize_name(name1)
                norm2 = normalize_name(name2)
                
                # Similitud exacta
                if norm1 == norm2:
                    return 1.0
                
                # Verificar si uno contiene al otro
                if norm1 in norm2 or norm2 in norm1:
                    return 0.9
                
                # Verificar palabras clave comunes
                words1 = set(norm1.split())
                words2 = set(norm2.split())
                
                if words1 and words2:
                    intersection = words1.intersection(words2)
                    union = words1.union(words2)
                    jaccard = len(intersection) / len(union) if union else 0
                    
                    # Si hay al menos una palabra en común significativa
                    if intersection and any(len(word) > 3 for word in intersection):
                        return max(jaccard, 0.7)
                    
                    return jaccard
                
                return 0.0
            
            # Primero, procesar todos los productos del análisis
            for i, analysis_product in enumerate(analysis_products):
                analysis_name = analysis_product.get('name', 'Producto no identificado')
                
                product_data = {
                    'index': i + 1,
                    'name': analysis_name,
                    'price': analysis_product.get('price'),  # Valor numérico del precio
                    'price_text': analysis_product.get('price_text', 'No detectado'),  # Texto del precio
                    'price_image': analysis_product.get('price_text', 'No detectado'),  # Para compatibilidad
                    'price_db': 'No encontrado',
                    'price_difference': 'N/A',
                    'image_url': image_urls[i] if i < len(image_urls) else 'No disponible',
                    'match_quality': 'N/A',
                    'price_image_value': analysis_product.get('price')  # Para compatibilidad
                }
                
                # Buscar el mejor match usando similitud mejorada
                best_match = None
                best_similarity = 0.0
                
                if search_products:
                    logger.info(f"Buscando match para producto del análisis: '{analysis_name}'")
                    
                    for search_product in search_products:
                        # Verificar múltiples campos de nombre
                        search_names = [
                            search_product.get('name', ''),
                            search_product.get('Nombre_Sku', ''),
                            search_product.get('original_search', ''),
                            search_product.get('producto', ''),
                            search_product.get('marca', '')
                        ]
                        
                        max_similarity = 0.0
                        for search_name in search_names:
                            if search_name:
                                similarity = calculate_similarity(analysis_name, str(search_name))
                                max_similarity = max(max_similarity, similarity)
                        
                        logger.debug(f"  Comparando con '{search_product.get('name', search_product.get('Nombre_Sku', 'Sin nombre'))}': similitud = {max_similarity}")
                        
                        if max_similarity > best_similarity:
                            best_similarity = max_similarity
                            best_match = search_product
                
                # Si encontramos un match con suficiente similitud
                if best_match and best_similarity >= 0.5:  # Umbral reducido para ser más permisivo
                    # Obtener el nombre de la base de datos para referencia
                    db_product_name = (best_match.get('name') or 
                                     best_match.get('Nombre_Sku') or 
                                     best_match.get('producto') or 
                                     best_match.get('marca') or 
                                     'Producto de BD')
                    
                    logger.info(f"  ✓ Match encontrado: '{db_product_name}' (similitud: {best_similarity:.2f})")
                    
                    # USAR el nombre de la base de datos en lugar del nombre de la imagen
                    product_data['name'] = db_product_name  # Usar nombre de BD como nombre principal
                    product_data['image_product_name'] = analysis_name  # Guardar nombre de imagen como referencia
                    
                    # Obtener precio de BD usando los campos correctos de BigQuery
                    precio_bd = (best_match.get('Precio_Neto') or 
                               best_match.get('precio') or 
                               best_match.get('price_db') or
                               best_match.get('price') or
                               best_match.get('precio_unitario'))
                    
                    if precio_bd is not None:
                        try:
                            # Formatear precio de BD
                            if isinstance(precio_bd, (int, float)):
                                precio_bd_float = float(precio_bd)
                            else:
                                # Limpiar el precio string
                                price_str = str(precio_bd).replace('$', '').replace(',', '').strip()
                                precio_bd_float = float(price_str) if price_str else None
                            
                            if precio_bd_float is not None:
                                product_data['price_db'] = f"${precio_bd_float:.2f}"
                                product_data['match_quality'] = 'Encontrado'
                                
                                # Calcular diferencia de precios si ambos están disponibles
                                if analysis_product.get('price') is not None:
                                    image_price = analysis_product['price']
                                    difference = image_price - precio_bd_float
                                    product_data['price_difference'] = f"${difference:,.2f}"
                                    if difference > 0:
                                        product_data['price_difference'] += " (Más caro)"
                                    elif difference < 0:
                                        product_data['price_difference'] += " (Más barato)"
                                    else:
                                        product_data['price_difference'] += " (Igual)"
                                    
                                    logger.info(f"  Precios: Imagen=${image_price:.2f}, BD=${precio_bd_float:.2f}, Diferencia=${difference:.2f}")
                            
                        except (ValueError, TypeError) as e:
                            logger.warning(f"Error procesando precio de BD: {e}")
                            product_data['price_db'] = str(precio_bd)
                    else:
                        logger.warning(f"  No se pudo extraer precio de BD para el match encontrado")
                else:
                    logger.warning(f"  ✗ No se encontró match suficiente para '{analysis_name}' (mejor similitud: {best_similarity:.2f})")
                    # Si no hay match, mantener el nombre de la imagen
                    product_data['image_product_name'] = analysis_name  # Guardar nombre de imagen como referencia
                
                combined.append(product_data)
            
            # Si no hay productos del análisis pero sí de la búsqueda, agregarlos
            if not analysis_products and search_products:
                logger.info(f"🔍 NO hay productos de análisis, pero SÍ hay {len(search_products)} productos de búsqueda. Agregándolos todos...")
                for i, search_product in enumerate(search_products):
                    # Obtener precio de BD usando los campos correctos de BigQuery
                    precio_bd = (search_product.get('Precio_Neto') or 
                               search_product.get('FNPRECIO') or
                               search_product.get('precio') or 
                               search_product.get('price_db'))
                    
                    precio_bd_formatted = 'No encontrado'
                    if precio_bd is not None:
                        try:
                            precio_bd_float = float(precio_bd)
                            precio_bd_formatted = f"${precio_bd_float:.2f}"
                        except (ValueError, TypeError):
                            precio_bd_formatted = str(precio_bd)
                    
                    # Usar el nombre correcto de BigQuery
                    product_name = (search_product.get('Nombre_Sku') or 
                                  search_product.get('name') or 
                                  search_product.get('FCARTICULO') or
                                  'Producto no identificado')
                    
                    # Obtener el precio detectado si está disponible
                    detected_price = search_product.get('detected_price')
                    price_text = 'No detectado'
                    price_value = None
                    
                    if detected_price is not None:
                        try:
                            price_value = float(detected_price)
                            price_text = f"${price_value:.2f}"
                        except (ValueError, TypeError):
                            price_text = str(detected_price)
                    
                    # Calcular diferencia si ambos precios están disponibles
                    price_difference = 'N/A'
                    if price_value is not None and precio_bd is not None:
                        try:
                            difference = price_value - float(precio_bd)
                            price_difference = f"${difference:,.2f}"
                            if difference > 0:
                                price_difference += " (Más caro)"
                            elif difference < 0:
                                price_difference += " (Más barato)"
                            else:
                                price_difference += " (Igual)"
                        except (ValueError, TypeError):
                            price_difference = 'Error cálculo'
                    
                    product_data = {
                        'index': i + 1,
                        'name': product_name,
                        'price': price_value,  # Precio detectado como número
                        'price_text': price_text,  # Texto del precio detectado
                        'price_image': price_text,  # Para compatibilidad
                        'price_db': precio_bd_formatted,
                        'price_difference': price_difference,
                        'image_url': image_urls[i] if i < len(image_urls) else 'No disponible',
                        'match_quality': 'Solo en BD',
                        'price_image_value': price_value,  # Para compatibilidad
                        'original_search': search_product.get('original_search', ''),
                        'successful_strategy': search_product.get('successful_strategy', ''),
                        'relevance_score': search_product.get('relevance_score', 0)
                    }
                    
                    logger.info(f"  ✅ Producto #{i+1} agregado: '{product_name}' - Precio BD: {precio_bd_formatted} - Precio detectado: {price_text}")
                    combined.append(product_data)
            
            logger.info(f"Productos combinados creados: {len(combined)}")
            db_prices_found = sum(1 for p in combined if p['price_db'] != 'No encontrado')
            logger.info(f"Precios de BD encontrados: {db_prices_found}/{len(combined)}")
                
        except Exception as e:
            logger.error(f"Error combinando datos de productos: {e}")
        
        return combined
    
    def _clean_price(self, price_str: str) -> Optional[float]:
        """Limpia y convierte string de precio a float."""
        try:
            if not price_str or price_str in ['No detectado', 'No encontrado', 'No disponible']:
                return None
            
            # Remover símbolos y convertir
            import re
            clean_price = re.sub(r'[^\d,.]', '', str(price_str))
            clean_price = clean_price.replace(',', '')
            
            return float(clean_price) if clean_price else None
            
        except:
            return None
    
    def _get_current_timestamp(self) -> str:
        """Obtiene timestamp actual formateado."""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def send_table_to_slack(self, 
                           channel: str, 
                           image_bytes: bytes, 
                           filename: str = "analisis_productos.png",
                           thread_ts: Optional[str] = None,
                           initial_comment: str = "📊 Análisis de productos completado") -> bool:
        """
        Envía la tabla PNG a Slack.
        
        Args:
            channel: Canal de Slack
            image_bytes: Bytes de la imagen PNG
            filename: Nombre del archivo
            thread_ts: Timestamp del hilo (opcional)
            initial_comment: Comentario inicial
        
        Returns:
            True si se envió exitosamente
        """
        try:
            # Crear archivo temporal
            temp_path = os.path.join(tempfile.gettempdir(), filename)
            
            with open(temp_path, 'wb') as f:
                f.write(image_bytes)
            
            # Enviar archivo a Slack
            response = self.slack_client.files_upload_v2(
                channel=channel,
                file=temp_path,
                filename=filename,
                initial_comment=initial_comment,
                thread_ts=thread_ts
            )
            
            # Limpiar archivo temporal
            try:
                os.unlink(temp_path)
            except:
                pass
            
            if response.get("ok"):
                logger.info(f"Tabla enviada exitosamente a Slack: {filename}")
                return True
            else:
                logger.error(f"Error enviando tabla a Slack: {response}")
                return False
                
        except Exception as e:
            logger.error(f"Error en send_table_to_slack: {e}")
            return False
    
    def generate_and_send_table(self, 
                               channel: str,
                               analysis_results: Dict[str, Any],
                               search_results: Dict[str, Any],
                               image_urls: List[str],
                               store_name: str = "Tienda",
                               thread_ts: Optional[str] = None) -> Tuple[bool, str]:
        """
        Función completa: genera tabla PNG y la envía a Slack.
        
        Returns:
            Tupla (éxito, mensaje)
        """
        try:
            logger.info(f"=== INICIANDO GENERACIÓN DE TABLA ===")
            logger.info(f"Canal: {channel}")
            logger.info(f"Tienda: {store_name}")
            logger.info(f"URLs de imágenes: {len(image_urls)}")
            logger.info(f"Tipo de analysis_results: {type(analysis_results)}")
            logger.info(f"Primeros 200 chars de analysis_results: {str(analysis_results)[:200]}...")
            
            # Generar tabla PNG
            logger.info("Llamando a generate_table_response...")
            success, message, image_bytes = self.generate_table_response(
                analysis_results, search_results, image_urls, store_name
            )
            
            logger.info(f"Resultado de generate_table_response: success={success}, message={message}")
            logger.info(f"Tamaño de image_bytes: {len(image_bytes) if image_bytes else 0} bytes")
            
            if not success or not image_bytes:
                error_msg = f"Error generando tabla: {message}"
                logger.error(error_msg)
                return False, error_msg
            
            # Enviar a Slack
            filename = f"analisis_{store_name.lower().replace(' ', '_')}_{self._get_current_timestamp().replace(':', '-').replace(' ', '_')}.png"
            logger.info(f"Enviando archivo a Slack: {filename}")
            
            sent = self.send_table_to_slack(
                channel=channel,
                image_bytes=image_bytes,
                filename=filename,
                thread_ts=thread_ts,
                initial_comment=f"📊 **Análisis de productos - {store_name}**"
            )
            
            logger.info(f"Resultado de send_table_to_slack: {sent}")
            
            if sent:
                success_msg = f"Tabla enviada exitosamente como {filename}"
                logger.info(f"=== TABLA ENVIADA EXITOSAMENTE ===")
                return True, success_msg
            else:
                error_msg = "Error enviando tabla a Slack"
                logger.error(f"=== ERROR ENVIANDO TABLA ===")
                return False, error_msg
                
        except Exception as e:
            error_msg = f"Error en generate_and_send_table: {e}"
            logger.error(f"=== EXCEPCIÓN EN GENERATE_AND_SEND_TABLE ===")
            logger.error(error_msg)
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return False, error_msg

# Función de utilidad para uso directo
def send_analysis_as_table(slack_client, 
                          channel: str,
                          analysis_results: Any,
                          search_results: Dict[str, Any],
                          image_urls: List[str],
                          store_name: str = "Tienda",
                          thread_ts: Optional[str] = None) -> Tuple[bool, str]:
    """
    Función de utilidad para enviar análisis como tabla PNG.
    
    Returns:
        Tupla (éxito, mensaje)
    """
    generator = TableResponseGenerator(slack_client)
    return generator.generate_and_send_table(
        channel, analysis_results, search_results, 
        image_urls, store_name, thread_ts
    )