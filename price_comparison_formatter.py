"""
Formateador de comparación de precios entre imagen y base de datos.
Genera el formato específico con emojis para mostrar comparaciones de precios.
"""
import re
from typing import List, Dict, Optional, Tuple

class PriceComparisonFormatter:
    """
    Formatea comparaciones de precios entre imagen y base de datos
    con el formato específico de emojis y estructura requerida.
    """
    
    def __init__(self):
        self.price_patterns = [
            r'\$\s*(\d+(?:\.\d{1,2})?)',
            r'(\d+(?:\.\d{1,2})?)\s*pesos',
            r'precio[:\s]*\$?\s*(\d+(?:\.\d{1,2})?)',
        ]
    
    def extract_prices_from_analysis(self, analysis_text: str) -> List[Dict]:
        """
        Extrae precios detectados del análisis de imagen.
        
        Args:
            analysis_text: Texto del análisis de la imagen
            
        Returns:
            Lista de productos con precios detectados
        """
        detected_products = []
        
        try:
            # Buscar productos con precios en el análisis
            lines = analysis_text.split('\n')
            current_product = {}
            
            for line in lines:
                line = line.strip()
                
                # Detectar nombres de productos (líneas que contienen marcas conocidas)
                if any(marca in line.upper() for marca in ['LALA', 'ALPURA', 'BIMBO', 'GAMESA', 'COCA', 'PEPSI', 'SABRITAS']):
                    if current_product and current_product.get('name'):
                        detected_products.append(current_product)
                    current_product = {'name': line, 'price': None}
                
                # Buscar precios en la línea
                for pattern in self.price_patterns:
                    match = re.search(pattern, line, re.IGNORECASE)
                    if match and current_product:
                        try:
                            price = float(match.group(1))
                            current_product['price'] = price
                            break
                        except:
                            continue
            
            # Agregar el último producto si existe
            if current_product and current_product.get('name'):
                detected_products.append(current_product)
                
        except Exception as e:
            print(f"Error extrayendo precios del análisis: {e}")
        
        return detected_products
    
    def calculate_price_difference(self, image_price: Optional[float], db_price: Optional[float]) -> Dict:
        """
        Calcula la diferencia entre precios de imagen y base de datos.
        
        Args:
            image_price: Precio detectado en la imagen
            db_price: Precio de la base de datos
            
        Returns:
            Dict con información de la comparación
        """
        if image_price is None or db_price is None:
            return {
                'status': 'no_comparison',
                'message': ':question: Comparación no disponible',
                'difference': None,
                'percentage': None,
                'emoji': ':question:'
            }
        
        try:
            difference = image_price - db_price
            percentage = (difference / db_price) * 100 if db_price > 0 else 0
            
            if abs(difference) < 0.01:  # Precios iguales (tolerancia de 1 centavo)
                return {
                    'status': 'equal',
                    'message': ':white_check_mark: Precios coinciden',
                    'difference': 0,
                    'percentage': 0,
                    'emoji': ':white_check_mark:'
                }
            elif difference > 0:  # Imagen más cara
                return {
                    'status': 'image_higher',
                    'message': f':warning: **DIFERENCIA: ${abs(difference):.2f}**\n    :chart_with_upwards_trend: La imagen muestra precio MAYOR (+${abs(difference):.2f})',
                    'difference': difference,
                    'percentage': percentage,
                    'emoji': ':chart_with_upwards_trend:'
                }
            else:  # Imagen más barata
                return {
                    'status': 'image_lower',
                    'message': f':warning: **DIFERENCIA: ${abs(difference):.2f}**\n    :chart_with_downwards_trend: La imagen muestra precio MENOR (-${abs(difference):.2f})',
                    'difference': difference,
                    'percentage': percentage,
                    'emoji': ':chart_with_downwards_trend:'
                }
                
        except Exception as e:
            return {
                'status': 'error',
                'message': ':x: Error calculando diferencia',
                'difference': None,
                'percentage': None,
                'emoji': ':x:'
            }
    
    def format_price_comparison(self, search_results: List[Dict], analysis_text: str) -> str:
        """
        Genera el formato de comparación de precios completo.
        
        Args:
            search_results: Resultados de búsqueda en BigQuery
            analysis_text: Análisis de la imagen
            
        Returns:
            Texto formateado con comparación de precios
        """
        try:
            # Extraer precios detectados en la imagen
            detected_prices = self.extract_prices_from_analysis(analysis_text)
            
            # Crear diccionario de precios por producto (simplificado por nombre)
            image_prices = {}
            for product in detected_prices:
                if product.get('name') and product.get('price'):
                    # Simplificar nombre para matching
                    simple_name = self._simplify_product_name(product['name'])
                    image_prices[simple_name] = product['price']
            
            # Generar comparación
            comparison_lines = []
            comparison_lines.append(":moneybag: **COMPARACIÓN DE PRECIOS - IMAGEN vs BASE DE DATOS:**")
            
            total_products = len(search_results)
            prices_detected = len([p for p in detected_prices if p.get('price')])
            prices_available = len([r for r in search_results if r.get('Precio_Neto')])
            
            for i, result in enumerate(search_results, 1):
                product_name = result.get('Descripcion', result.get('Nombre_Sku', 'Producto desconocido'))
                db_price = result.get('Precio_Neto')
                relevance = result.get('relevance_score', 0.0)
                
                # Buscar precio en imagen para este producto
                simple_name = self._simplify_product_name(product_name)
                image_price = self._find_matching_image_price(simple_name, image_prices)
                
                # Formatear precios
                image_price_str = f"${image_price}" if image_price else "$No detectado"
                db_price_str = f"${db_price}" if db_price else "$No disponible"
                
                # Calcular diferencia
                comparison = self.calculate_price_difference(image_price, db_price)
                
                # Formatear línea del producto
                comparison_lines.append(f" {i}. **{product_name.upper()}**")
                comparison_lines.append(f"    :camera_with_flash: Precio en imagen: {image_price_str}")
                comparison_lines.append(f"    :file_cabinet: Precio en base de datos: {db_price_str}")
                comparison_lines.append(f"    {comparison['message']}")
                comparison_lines.append(f"    • :star: Relevancia: {relevance:.1f}/100")
                
                if i < total_products:  # No agregar línea extra después del último
                    comparison_lines.append("")
            
            # Agregar resumen
            comparison_lines.append(" :bar_chart: **RESUMEN DE COMPARACIÓN:**")
            comparison_lines.append(f" • Total productos encontrados: {total_products}")
            comparison_lines.append(f" • Precios detectados en imagen: {prices_detected}")
            comparison_lines.append(f" • Precios disponibles en BD: {prices_available}")
            comparison_lines.append(" :sparkles: Sistema de búsqueda inteligente y comparación de precios activado")
            
            return "\n".join(comparison_lines)
            
        except Exception as e:
            return f":x: Error generando comparación de precios: {str(e)}"
    
    def _simplify_product_name(self, name: str) -> str:
        """Simplifica el nombre del producto para matching."""
        if not name:
            return ""
        
        # Convertir a mayúsculas y limpiar
        simplified = name.upper()
        
        # Remover caracteres especiales y espacios extra
        simplified = re.sub(r'[^\w\s]', ' ', simplified)
        simplified = re.sub(r'\s+', ' ', simplified).strip()
        
        return simplified
    
    def format_price_comparison_enhanced(self, search_results: List[Dict], analysis_text: str, image_prices: Dict[str, float]) -> str:
        """
        Versión mejorada de format_price_comparison que usa datos de productos extraídos,
        ajustada al formato de salida esperado por el usuario.
        """
        try:
            if not search_results:
                return ":moneybag: **COMPARACIÓN DE PRECIOS - IMAGEN vs BASE DE DATOS:**\n\n❌ No se encontraron productos en la base de datos para comparar."
            
            comparison_lines = []
            comparison_lines.append(":moneybag: **COMPARACIÓN DE PRECIOS - IMAGEN vs BASE DE DATOS:**")
            
            total_products = len(search_results)
            prices_detected = 0
            prices_available = 0
            
            for i, product in enumerate(search_results, 1):
                product_name = product.get('Descripcion', product.get('Nombre_Sku', 'Producto desconocido'))
                db_price = product.get('Precio_Neto', product.get('precio'))
                relevance = float(product.get('relevance_score', 0.0))
                
                # Normalizar nombre y buscar precio de imagen
                simplified_name = self._simplify_product_name(product_name)
                image_price = None
                for key, price in image_prices.items():
                    if simplified_name in key or key in simplified_name:
                        image_price = price
                        break
                if image_price is None:
                    image_price = self._find_matching_image_price(simplified_name, image_prices)
                
                # Contadores de resumen
                if image_price is not None:
                    prices_detected += 1
                if db_price is not None:
                    prices_available += 1
                
                # Líneas por producto
                comparison_lines.append(f" {i}. **{product_name.upper()}**")
                image_price_str = f"${image_price}" if image_price is not None else "$No detectado"
                db_price_str = f"${db_price}" if db_price is not None else "$No disponible"
                comparison_lines.append(f"    :camera_with_flash: Precio en imagen: {image_price_str}")
                comparison_lines.append(f"    :file_cabinet: Precio en base de datos: {db_price_str}")
                
                # Mensaje de comparación
                difference_info = self.calculate_price_difference(image_price, db_price)
                comparison_lines.append(f"    {difference_info['message']}")
                comparison_lines.append(f"    • :star: Relevancia: {relevance:.1f}/100")
                
                if i < total_products:
                    comparison_lines.append("")
            
            # Resumen final
            comparison_lines.append(" :bar_chart: **RESUMEN DE COMPARACIÓN:**")
            comparison_lines.append(f" • Total productos encontrados: {total_products}")
            comparison_lines.append(f" • Precios detectados en imagen: {prices_detected}")
            comparison_lines.append(f" • Precios disponibles en BD: {prices_available}")
            comparison_lines.append(" :sparkles: Sistema de búsqueda inteligente y comparación de precios activado")
            
            return "\n".join(comparison_lines)
        except Exception as e:
            return f":x: Error generando comparación de precios: {str(e)}"
    
    def _find_matching_image_price(self, product_name: str, image_prices: Dict) -> Optional[float]:
        """
        Encuentra el precio de imagen que mejor coincida con el producto.
        """
        if not product_name or not image_prices:
            return None
        
        # Buscar coincidencia exacta
        if product_name in image_prices:
            return image_prices[product_name]
        
        # Buscar coincidencia parcial
        for img_name, price in image_prices.items():
            # Verificar si hay palabras clave en común
            product_words = set(product_name.split())
            img_words = set(img_name.split())
            
            # Si hay al menos 2 palabras en común (excluyendo palabras muy comunes)
            common_words = product_words.intersection(img_words)
            common_words = {w for w in common_words if len(w) > 2 and w not in ['CON', 'SIN', 'DEL', 'LOS', 'LAS']}
            
            if len(common_words) >= 2:
                return price
        
        return None

def create_price_comparison(search_results: List[Dict], analysis_text: str, products_data: Optional[List[Dict]] = None) -> str:
    """
    Función de conveniencia para crear comparación de precios.
    
    Args:
        search_results: Resultados de búsqueda en BigQuery
        analysis_text: Análisis de la imagen
        products_data: Datos de productos extraídos con precios (opcional)
        
    Returns:
        Texto formateado con comparación de precios
    """
    formatter = PriceComparisonFormatter()
    
    # Si tenemos datos de productos extraídos, usarlos para mejorar la comparación
    if products_data:
        # Crear un diccionario de precios de imagen más preciso
        image_prices = {}
        for product in products_data:
            if product.get('price') and product.get('text'):
                # Usar el texto del producto como clave
                key = formatter._simplify_product_name(product['text'][:100])
                image_prices[key] = product['price']
        
        # Mejorar la función de comparación con estos datos
        return formatter.format_price_comparison_enhanced(search_results, analysis_text, image_prices)
    
    return formatter.format_price_comparison(search_results, analysis_text)

if __name__ == "__main__":
    # Ejemplo de uso
    sample_results = [
        {
            'Descripcion': 'PANELA LALA 200 GR',
            'Precio_Neto': 40.0,
            'relevance_score': 90.0
        },
        {
            'Descripcion': 'PANELA FUD 200 GR',
            'Precio_Neto': 39.5,
            'relevance_score': 89.6
        }
    ]
    
    sample_analysis = """
    Productos detectados:
    PANELA LALA 200 GR - Precio: $40.0
    PANELA FUD 200 GR - Precio visible en etiqueta
    """
    
    formatter = PriceComparisonFormatter()
    result = formatter.format_price_comparison(sample_results, sample_analysis)
    print(result)