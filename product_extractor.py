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
    Extrae productos y precios del texto de análisis para validación cruzada.
    Mejorado para extraer información más precisa del formato estructurado.
    """
    products = []
    
    try:
        # Buscar secciones de productos estructuradas
        product_sections = re.findall(
            r'PRODUCTO\s+\d+:(.*?)(?=PRODUCTO\s+\d+:|ETIQUETAS DE PRECIOS|RESUMEN:|$)', 
            analysis_text, 
            re.DOTALL | re.IGNORECASE
        )
        
        for i, section in enumerate(product_sections):
            product_info = {
                'id': f'product_{i+1}',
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
            
            # Extraer información estructurada
            lines = section.strip().split('\n')
            for line in lines:
                line = line.strip()
                
                # Extraer marca
                if line.startswith('- MARCA:'):
                    brand = re.sub(r'^- MARCA:\s*', '', line, flags=re.IGNORECASE).strip()
                    if brand and brand != '[Marca exacta como aparece]':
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
            
            # Solo agregar si tiene información útil (marca o precio mínimo)
            if product_info['brand'] or product_info['price']:
                products.append(product_info)
        
        # Si no encontramos productos estructurados, usar método de respaldo
        if not products:
            products = extract_products_fallback(analysis_text)
        
        products = _validate_and_normalize_products(products)
        print(f"✅ Extraídos {len(products)} productos del análisis estructurado")
        return products
        
    except Exception as e:
        print(f"❌ Error extrayendo productos: {e}")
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
        return products
        
    except Exception as e:
        print(f"❌ Error extrayendo productos del análisis: {e}")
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