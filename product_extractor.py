"""
Extractor de productos desde análisis de texto para validación cruzada
"""

import re
import json
from typing import List, Dict, Optional

# Helpers de normalización de precios y ubicación
def _normalize_price_value(price_input) -> Optional[float]:
    if price_input is None:
        return None
    try:
        if isinstance(price_input, (int, float)):
            val = float(price_input)
            return round(val, 2)
    except Exception:
        pass
    s = str(price_input).strip()
    # Manejar formato con coma decimal y puntos de miles (ej: $1.299,00)
    if re.match(r'^\$?\s*\d{1,3}(?:\.\d{3})+,\d{2}$', s):
        s = s.replace('.', '').replace(',', '.')
    # Manejar formato con coma decimal simple (ej: $12,90)
    elif re.match(r'^\$?\s*\d+,\d{2}$', s):
        s = s.replace(',', '.')
    # Remover símbolo $, separadores de miles y espacios
    s = s.replace('$', '')
    s = s.replace(',', '')
    s = s.strip()
    try:
        val = float(s)
    except ValueError:
        m = re.search(r'\d+(?:\.\d{2})?', s)
        val = float(m.group(0)) if m else None
    if val is None:
        return None
    if val <= 0 or val > 100000:
        return None
    return round(val, 2)

def _format_price_text(price_value: Optional[float]) -> Optional[str]:
    if price_value is None:
        return None
    return f"${price_value:.2f}"

def _normalize_location(loc: Optional[str]) -> Optional[str]:
    if not loc:
        return None
    s = str(loc).strip()
    s = s.replace('-', '–')
    s = re.sub(r'\s*–\s*', ' – ', s)
    parts = re.split(r'\s*–\s*|\s*-\s*', s)
    def _map(term: str) -> str:
        t = term.strip().lower()
        mapping = {
            'superior':'superior', 'arriba':'superior', 'alto':'superior',
            'medio':'medio', 'centro':'centro',
            'inferior':'inferior', 'abajo':'inferior', 'bajo':'inferior',
            'izquierda':'izquierda', 'izq':'izquierda',
            'derecha':'derecha'
        }
        return mapping.get(t, t).capitalize()
    if len(parts) == 2:
        return f"{_map(parts[0])} – {_map(parts[1])}"
    return s

def _validate_and_normalize_product(product: Dict) -> Dict:
    if 'price' in product and product['price'] is not None:
        product['price'] = _normalize_price_value(product['price'])
    elif 'text' in product and product.get('text'):
        m = re.search(r'\$\s*(\d{1,4}(?:,\d{3})*(?:\.\d{2})?)', product['text'])
        if m:
            product['price'] = _normalize_price_value(m.group(0))
    product['price_text'] = _format_price_text(product.get('price'))
    # Normalizar ubicación en campo 'location'
    if 'location' in product and product['location']:
        product['location'] = _normalize_location(product['location'])
    elif 'ubicación' in product and product.get('ubicación'):
        product['location'] = _normalize_location(product['ubicación'])
        product.pop('ubicación', None)
    # Normalizar unidad de medida si existe
    if 'unit' in product and product['unit']:
        u = str(product['unit']).strip().lower()
        u = u.replace(' ', '')
        mapping = {
            'ml': 'ml', 'mililitro': 'ml', 'mililitros': 'ml',
            'l': 'l', 'lt': 'l', 'litro': 'l', 'litros': 'l',
            'g': 'g', 'gramo': 'g', 'gramos': 'g',
            'kg': 'kg', 'kilo': 'kg', 'kilos': 'kg',
            'pz': 'pzas', 'pza': 'pzas', 'pzas': 'pzas', 'pieza': 'pzas', 'piezas': 'pzas',
            'rollo': 'rollos', 'rollos': 'rollos',
            'm': 'm', 'metro': 'm', 'metros': 'm',
            'cm': 'cm', 'centimetro': 'cm', 'centimetros': 'cm', 'centímetro': 'cm', 'centímetros': 'cm',
            'hoja': 'hojas', 'hojas': 'hojas'
        }
        product['unit'] = mapping.get(u, u)
    return product

def _validate_and_normalize_products(products: List[Dict]) -> List[Dict]:
    return [_validate_and_normalize_product(p) for p in products]

def extract_products_from_analysis(analysis_text: str) -> List[Dict]:
    """
    Función principal mejorada que utiliza múltiples estrategias de extracción.
    Primero intenta extracción estructurada, luego marcas populares, y finalmente método de respaldo.
    """
    try:
        print("🔄 Iniciando extracción mejorada de productos...")
        
        # Paso 1: Intentar extracción estructurada
        products = extract_structured_products(analysis_text)
        if products:
            print(f"✅ Extraídos {len(products)} productos estructurados")
            return _validate_and_normalize_products(products)
        
        # Paso 2: Buscar marcas populares
        products = extract_popular_brands_from_text(analysis_text)
        if products:
            print(f"✅ Extraídas {len(products)} marcas populares")
            return _validate_and_normalize_products(products)
        
        # Paso 3: Método de respaldo general
        products = extract_products_fallback(analysis_text)
        if products:
            print(f"✅ Extraídos {len(products)} productos con método de respaldo")
            return _validate_and_normalize_products(products)
        
        print("⚠️ No se pudieron extraer productos con ningún método")
        return []
        
    except Exception as e:
        print(f"❌ Error en extracción de productos: {e}")
        return []


def extract_popular_brands_from_text(analysis_text: str) -> List[Dict]:
    """
    Extrae marcas populares y productos comunes del texto de análisis.
    """
    products = []
    
    # Diccionario de marcas populares con sus categorías
    popular_brands = {
        # Lácteos y quesos
        'philadelphia': {'category': 'Lácteos', 'type': 'Queso crema'},
        'lala': {'category': 'Lácteos', 'type': 'Leche'},
        'alpura': {'category': 'Lácteos', 'type': 'Leche'},
        'santa clara': {'category': 'Lácteos', 'type': 'Leche'},
        'oaxaca': {'category': 'Lácteos', 'type': 'Queso'},
        'panela': {'category': 'Lácteos', 'type': 'Queso'},
        'manchego': {'category': 'Lácteos', 'type': 'Queso'},
        
        # Bebidas
        'coca cola': {'category': 'Bebidas', 'type': 'Refresco'},
        'coca-cola': {'category': 'Bebidas', 'type': 'Refresco'},
        'pepsi': {'category': 'Bebidas', 'type': 'Refresco'},
        'sprite': {'category': 'Bebidas', 'type': 'Refresco'},
        'fanta': {'category': 'Bebidas', 'type': 'Refresco'},
        
        # Panadería
        'bimbo': {'category': 'Panadería', 'type': 'Pan'},
        'wonder': {'category': 'Panadería', 'type': 'Pan'},
        'marinela': {'category': 'Panadería', 'type': 'Pastelito'},
        
        # Botanas
        'sabritas': {'category': 'Botanas', 'type': 'Papas'},
        'doritos': {'category': 'Botanas', 'type': 'Tortillas'},
        'cheetos': {'category': 'Botanas', 'type': 'Botana'},
        
        # Cereales
        'kelloggs': {'category': 'Cereales', 'type': 'Cereal'},
        'nestle': {'category': 'Cereales', 'type': 'Cereal'},
        
        # Limpieza
        'ariel': {'category': 'Limpieza', 'type': 'Detergente'},
        'ace': {'category': 'Limpieza', 'type': 'Blanqueador'},
        'fabuloso': {'category': 'Limpieza', 'type': 'Limpiador'},
    }
    
    text_lower = analysis_text.lower()
    
    # Buscar cada marca en el texto
    for brand, info in popular_brands.items():
        if brand in text_lower:
            # Buscar contexto alrededor de la marca
            brand_pattern = re.compile(rf'([^\n]*{re.escape(brand)}[^\n]*)', re.IGNORECASE)
            matches = brand_pattern.findall(analysis_text)
            
            for match in matches:
                # Buscar precio en la misma línea o líneas cercanas
                price = None
                price_match = re.search(r'\$\s*(\d+(?:\.\d{2})?)', match)
                if price_match:
                    try:
                        price = float(price_match.group(1))
                    except ValueError:
                        pass
                
                product = {
                    'id': f'brand_{brand.replace(" ", "_")}',
                    'name': brand.title(),
                    'brand': brand.title(),
                    'category': info['category'],
                    'type': info['type'],
                    'price': price,
                    'text': match.strip(),
                    'confidence': 'Media'
                }
                
                products.append(product)
                print(f"🏷️ Marca popular detectada: {brand.title()} - ${price if price else 'N/A'}")
    
    return products


def extract_products_from_analysis_enhanced(analysis_text: str) -> List[Dict]:
    """
    Versión mejorada que primero intenta extraer productos estructurados,
    luego busca marcas populares, y finalmente usa el método de respaldo.
    """
    try:
        print("🔄 Iniciando extracción mejorada de productos...")
        
        # Paso 1: Intentar extracción estructurada
        products = extract_structured_products(analysis_text)
        if products:
            print(f"✅ Extraídos {len(products)} productos estructurados")
            return products
        
        # Paso 2: Buscar marcas populares
        products = extract_popular_brands_from_text(analysis_text)
        if products:
            print(f"✅ Extraídas {len(products)} marcas populares")
            return products
        
        # Paso 3: Método de respaldo general
        products = extract_products_fallback(analysis_text)
        if products:
            print(f"✅ Extraídos {len(products)} productos con método de respaldo")
            return products
        
        print("⚠️ No se pudieron extraer productos con ningún método")
        return []
        
    except Exception as e:
        print(f"❌ Error en extracción mejorada: {e}")
        return []


def extract_products_from_analysis_original(analysis_text: str) -> List[Dict]:
    """
    Función original de extracción de productos (mantenida como respaldo)
    """
    try:
        print("🔄 Extrayendo productos del análisis...")
        
        products = []
    
        # Buscar secciones de productos con formato estructurado
        product_sections = re.findall(
            r'(?:PRODUCTO|ITEM)\s*\d*:?\s*(.*?)(?=(?:PRODUCTO|ITEM)\s*\d*:|$)', 
            analysis_text, 
            re.DOTALL | re.IGNORECASE
        )
        
        for i, section in enumerate(product_sections):
            product_info = {
                'id': f'product_{i}',
                'text': section.strip(),
                'brand': None,
                'name': None,
                'price': None,
                'price_text': None,
                'category': None,
                'presentation': None,
                'unit': None,
                'confidence': None,
                'location': None
            }
            
            # Procesar líneas de la sección
            lines = section.strip().split('\n')
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Extraer marca
                if line.startswith('- MARCA:'):
                    brand = re.sub(r'^- MARCA:\s*', '', line, flags=re.IGNORECASE).strip()
                    if brand and brand != '[Marca del producto]':
                        product_info['brand'] = brand
                
                # Extraer nombre
                elif line.startswith('- NOMBRE:'):
                    name = re.sub(r'^- NOMBRE:\s*', '', line, flags=re.IGNORECASE).strip()
                    if name and name != '[Nombre completo del producto]':
                        product_info['name'] = name
                
                # Extraer precio
                elif line.startswith('- PRECIO:'):
                    price_text = re.sub(r'^- PRECIO:\s*', '', line, flags=re.IGNORECASE).strip()
                    value = _normalize_price_value(price_text)
                    if value is not None:
                        product_info['price'] = value
                        product_info['price_text'] = _format_price_text(value)
                
                # Extraer categoría
                elif line.startswith('- CATEGORÍA:'):
                    category = re.sub(r'^- CATEGORÍA:\s*', '', line, flags=re.IGNORECASE).strip()
                    if category and category != '[categoría específica]':
                        product_info['category'] = category
                
                # Extraer presentación
                elif line.startswith('- PRESENTACIÓN:'):
                    presentation = re.sub(r'^- PRESENTACIÓN:\s*', '', line, flags=re.IGNORECASE).strip()
                    if presentation and presentation != '[Ej: 500ml, 1kg, 12 piezas, etc.]':
                        product_info['presentation'] = presentation
                
                # Extraer unidad de medida
                elif line.startswith('- UNIDAD DE MEDIDA:') or line.startswith('- UNIDAD:'):
                    unit = re.sub(r'^- UNIDAD(?: DE MEDIDA)?:\s*', '', line, flags=re.IGNORECASE).strip()
                    if unit:
                        product_info['unit'] = unit
                
                # Extraer confianza
                elif line.startswith('- CONFIANZA:'):
                    confidence = re.sub(r'^- CONFIANZA:\s*', '', line, flags=re.IGNORECASE).strip()
                    if confidence and confidence != '[Alta/Media/Baja]':
                        product_info['confidence'] = confidence
                
            # Solo agregar productos que tengan al menos marca o precio
            if product_info['brand'] or product_info['price']:
                products.append(product_info)
        
        # Si no se encontraron productos estructurados, usar método de respaldo
        if not products:
            print("ℹ️ No se encontraron productos estructurados, usando método de respaldo...")
            products = extract_products_fallback(analysis_text)
        
        # Validar y normalizar productos
        products = _validate_and_normalize_products(products)
        
        print(f"✅ Extraídos {len(products)} productos del análisis estructurado")
        return products
        
    except Exception as e:
        print(f"❌ Error en extracción original: {e}")
        return []


def extract_products_fallback(analysis_text: str) -> List[Dict]:
    """
    Método de respaldo para extraer productos cuando no hay formato estructurado.
    """
    products = []
    
    try:
        # Patrones para extraer información de productos
        price_patterns = [
            r'\$\s*(\d{1,4}(?:,\d{3})*(?:\.\d{2})?)',  # $123.45
            r'(\d{1,4}(?:\.\d{2})?)\s*pesos?',  # 123.45 pesos
            r'precio:\s*\$?(\d{1,4}(?:\.\d{2})?)',  # precio: $123.45
        ]
        
        # Dividir texto en secciones por productos
        sections = re.split(r'\n\s*[-•*]\s*|\n\s*\d+\.\s*|\n\s*PRODUCTO\s*\d*:', analysis_text, flags=re.IGNORECASE)
        
        for i, section in enumerate(sections):
            if len(section.strip()) < 10:  # Sección muy corta
                continue
                
            product_info = {
                'id': f'product_{i}',
                'text': section.strip(),
                'brand': None,
                'name': None,
                'price': None,
                'category': None,
                'presentation': None
            }
            
            # Extraer precio
            for pattern in price_patterns:
                matches = re.findall(pattern, section, re.IGNORECASE)
                if matches:
                    try:
                        price_str = matches[0].replace(',', '')
                        product_info['price'] = float(price_str)
                        break
                    except ValueError:
                        continue
            
            # Extraer marca (palabras en mayúsculas o marcas conocidas)
            brand_patterns = [
                r'\b(BIMBO|COCA-COLA|SABRITAS|LALA|ALPURA|GAMESA|MARINELA|NESTLÉ|PEPSI|BARCEL)\b',
                r'MARCA:\s*([A-Z][A-Za-z\s]+)',
                r'([A-Z]{2,})\s+[A-Za-z]+'
            ]
            
            for pattern in brand_patterns:
                match = re.search(pattern, section, re.IGNORECASE)
                if match:
                    product_info['brand'] = match.group(1).strip()
                    break
            
            # Extraer categoría
            category_patterns = [
                r'CATEGORÍA:\s*([A-Za-z\s]+)',
                r'(LÁCTEOS|BEBIDAS|SNACKS|LIMPIEZA|PANADERÍA|EMBUTIDOS|ABARROTES)',
                r'categoría:\s*([a-z\s]+)'
            ]
            
            for pattern in category_patterns:
                match = re.search(pattern, section, re.IGNORECASE)
                if match:
                    product_info['category'] = match.group(1).strip().upper()
                    break
            
            # Extraer presentación
            presentation_patterns = [
                r'(\d+(?:\.\d+)?\s*(?:ml|l|g|kg|pz|piezas?))',
                r'PRESENTACIÓN:\s*([0-9A-Za-z\s]+)',
                r'(\d+\s*x\s*\d+(?:\s*ml|g)?)'
            ]
            
            for pattern in presentation_patterns:
                match = re.search(pattern, section, re.IGNORECASE)
                if match:
                    product_info['presentation'] = match.group(1).strip()
                    break
            
            # Solo agregar si tiene información útil
            if product_info['price'] or product_info['brand'] or product_info['category']:
                products.append(product_info)
        
        print(f"✅ Extraídos {len(products)} productos del análisis (método de respaldo)")
        return _validate_and_normalize_products(products)
        
    except Exception as e:
        print(f"❌ Error en extracción de respaldo: {e}")
        return []


def extract_structured_products(analysis_text: str) -> List[Dict]:
    """
    Extrae productos de análisis estructurado (formato específico de los prompts).
    """
    products = []
    
    try:
        # Buscar secciones de productos estructurados
        product_sections = re.findall(
            r'CATEGORÍA:\s*([^\n]+)\s*\n.*?PRODUCTO.*?:\s*([^\n]+).*?PRECIO.*?:\s*([^\n]+)',
            analysis_text,
            re.DOTALL | re.IGNORECASE
        )
        
        for i, (category, product, price) in enumerate(product_sections):
            # Limpiar y extraer precio
            price_match = re.search(r'\$?(\d+(?:\.\d{2})?)', price)
            price_value = float(price_match.group(1)) if price_match else None
            
            products.append({
                'id': f'structured_product_{i}',
                'category': category.strip(),
                'name': product.strip(),
                'price': price_value,
                'text': f"{category} - {product} - {price}"
            })
        
        return products
        
    except Exception as e:
        print(f"❌ Error extrayendo productos estructurados: {e}")
        return []