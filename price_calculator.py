"""
Calculadora de precios por unidad de medida para productos.
Implementa la lógica humana de cálculo de precios por gramo, litro, kilo, etc.
"""
import re
import json
from typing import Dict, List, Optional, Tuple

class PriceCalculator:
    """
    Calculadora inteligente de precios por unidad de medida.
    """
    
    def __init__(self):
        # Patrones para extraer peso/volumen
        self.weight_patterns = [
            r'(\d+(?:\.\d+)?)\s*(?:kg|kilo|kilos|kilogramo|kilogramos)',
            r'(\d+(?:\.\d+)?)\s*(?:g|gr|gram|gramo|gramos)',
            r'(\d+(?:\.\d+)?)\s*(?:mg|miligramo|miligramos)',
        ]
        
        self.volume_patterns = [
            r'(\d+(?:\.\d+)?)\s*(?:l|lt|ltr|litro|litros)',
            r'(\d+(?:\.\d+)?)\s*(?:ml|mililitro|mililitros)',
            r'(\d+(?:\.\d+)?)\s*(?:cl|centilitro|centilitros)',
        ]
        
        self.unit_patterns = [
            r'(\d+(?:\.\d+)?)\s*(?:pz|pza|pieza|piezas|unidad|unidades)',
            r'(\d+(?:\.\d+)?)\s*(?:pack|paquete|paquetes)',
        ]
        
        # Conversiones a unidades base
        self.weight_conversions = {
            'kg': 1000,  # a gramos
            'kilo': 1000,
            'kilos': 1000,
            'kilogramo': 1000,
            'kilogramos': 1000,
            'g': 1,
            'gr': 1,
            'gram': 1,
            'gramo': 1,
            'gramos': 1,
            'mg': 0.001,
            'miligramo': 0.001,
            'miligramos': 0.001,
        }
        
        self.volume_conversions = {
            'l': 1000,  # a mililitros
            'lt': 1000,
            'ltr': 1000,
            'litro': 1000,
            'litros': 1000,
            'ml': 1,
            'mililitro': 1,
            'mililitros': 1,
            'cl': 10,
            'centilitro': 10,
            'centilitros': 10,
        }

    def extract_price(self, text: str) -> Optional[float]:
        """
        Extrae el precio de un texto.
        """
        try:
            # Patrones para precios
            price_patterns = [
                r'\$\s*(\d+(?:\.\d{2})?)',  # $25.50
                r'(\d+(?:\.\d{2})?)\s*pesos',  # 25.50 pesos
                r'(\d+(?:\.\d{2})?)\s*\$',  # 25.50$
                r'precio[:\s]*\$?\s*(\d+(?:\.\d{2})?)',  # precio: $25.50
            ]
            
            text_lower = text.lower()
            for pattern in price_patterns:
                match = re.search(pattern, text_lower)
                if match:
                    return float(match.group(1))
            
            return None
        except:
            return None

    def extract_weight_volume(self, text: str) -> Tuple[Optional[float], Optional[str]]:
        """
        Extrae peso o volumen del texto del producto.
        Retorna (cantidad, unidad_base)
        """
        try:
            text_lower = text.lower()
            
            # Buscar peso
            for pattern in self.weight_patterns:
                match = re.search(pattern, text_lower)
                if match:
                    amount = float(match.group(1))
                    # Extraer unidad del patrón
                    unit_match = re.search(r'(?:kg|kilo|kilos|kilogramo|kilogramos|g|gr|gram|gramo|gramos|mg|miligramo|miligramos)', match.group(0))
                    if unit_match:
                        unit = unit_match.group(0)
                        # Convertir a gramos
                        conversion_factor = self.weight_conversions.get(unit, 1)
                        total_grams = amount * conversion_factor
                        return total_grams, 'gramos'
            
            # Buscar volumen
            for pattern in self.volume_patterns:
                match = re.search(pattern, text_lower)
                if match:
                    amount = float(match.group(1))
                    # Extraer unidad del patrón
                    unit_match = re.search(r'(?:l|lt|ltr|litro|litros|ml|mililitro|mililitros|cl|centilitro|centilitros)', match.group(0))
                    if unit_match:
                        unit = unit_match.group(0)
                        # Convertir a mililitros
                        conversion_factor = self.volume_conversions.get(unit, 1)
                        total_ml = amount * conversion_factor
                        return total_ml, 'mililitros'
            
            # Buscar unidades/piezas
            for pattern in self.unit_patterns:
                match = re.search(pattern, text_lower)
                if match:
                    amount = float(match.group(1))
                    return amount, 'unidades'
            
            return None, None
        except:
            return None, None

    def calculate_unit_price(self, product_name: str, price: float, weight_volume: float = None, unit_type: str = None) -> Dict:
        """
        Calcula el precio por unidad de medida de un producto.
        
        Args:
            product_name: Nombre del producto
            price: Precio del producto
            weight_volume: Peso/volumen extraído (opcional)
            unit_type: Tipo de unidad (gramos, mililitros, unidades)
        
        Returns:
            Dict con información de precios calculados
        """
        try:
            result = {
                "producto": product_name,
                "precio_producto": price,
                "peso_volumen_detectado": None,
                "unidad_medida": None,
                "precio_por_unidad": None,
                "precio_por_gramo": None,
                "precio_por_litro": None,
                "precio_por_kilo": None,
                "precio_real_calculado": price,  # Por defecto es el precio del producto
                "observaciones": []
            }
            
            # Si no se proporcionó peso/volumen, intentar extraerlo del nombre
            if weight_volume is None or unit_type is None:
                extracted_weight, extracted_unit = self.extract_weight_volume(product_name)
                if extracted_weight and extracted_unit:
                    weight_volume = extracted_weight
                    unit_type = extracted_unit
            
            if weight_volume and unit_type:
                result["peso_volumen_detectado"] = f"{weight_volume} {unit_type}"
                result["unidad_medida"] = unit_type
                
                # Calcular precio por unidad base
                unit_price = price / weight_volume
                result["precio_por_unidad"] = round(unit_price, 4)
                
                # Calcular precios por unidades estándar
                if unit_type == 'gramos':
                    result["precio_por_gramo"] = round(unit_price, 4)
                    result["precio_por_kilo"] = round(unit_price * 1000, 2)
                    result["observaciones"].append(f"Precio por gramo: ${result['precio_por_gramo']}")
                    result["observaciones"].append(f"Precio por kilo: ${result['precio_por_kilo']}")
                
                elif unit_type == 'mililitros':
                    result["precio_por_unidad"] = round(unit_price, 4)  # por ml
                    result["precio_por_litro"] = round(unit_price * 1000, 2)
                    result["observaciones"].append(f"Precio por ml: ${result['precio_por_unidad']}")
                    result["observaciones"].append(f"Precio por litro: ${result['precio_por_litro']}")
                
                elif unit_type == 'unidades':
                    result["precio_por_unidad"] = round(unit_price, 2)
                    result["observaciones"].append(f"Precio por unidad: ${result['precio_por_unidad']}")
                
                # El precio real es el mismo que el precio del producto para un solo artículo
                result["precio_real_calculado"] = price
                result["observaciones"].append(f"Precio real del artículo: ${price}")
                
            else:
                result["observaciones"].append("No se pudo detectar peso/volumen en el nombre del producto")
                result["observaciones"].append("Se requiere información adicional para calcular precio por unidad")
            
            return result
            
        except Exception as e:
            return {
                "producto": product_name,
                "precio_producto": price,
                "error": f"Error calculando precios: {str(e)}",
                "observaciones": ["Error en el cálculo de precios por unidad"]
            }

    def compare_products_by_unit_price(self, products: List[Dict]) -> List[Dict]:
        """
        Compara productos por precio por unidad y los ordena del más barato al más caro.
        """
        try:
            # Filtrar productos que tienen precio por unidad calculado
            comparable_products = [p for p in products if p.get("precio_por_unidad") is not None]
            
            if not comparable_products:
                return products
            
            # Ordenar por precio por unidad (más barato primero)
            comparable_products.sort(key=lambda x: x["precio_por_unidad"])
            
            # Agregar ranking
            for i, product in enumerate(comparable_products, 1):
                product["ranking_precio"] = i
                if i == 1:
                    product["observaciones"].append("🏆 MEJOR PRECIO POR UNIDAD")
                elif i == len(comparable_products):
                    product["observaciones"].append("💰 PRECIO MÁS ALTO POR UNIDAD")
            
            return comparable_products
            
        except Exception as e:
            print(f"Error comparando productos: {e}")
            return products

    def find_products_in_price_range(self, target_price: float, products: List[Dict], tolerance: float = 0.4) -> List[Dict]:
        """
        Encuentra productos dentro del rango de precio (±40% por defecto).
        """
        try:
            min_price = target_price * (1 - tolerance)
            max_price = target_price * (1 + tolerance)
            
            matching_products = []
            for product in products:
                product_price = product.get("precio_producto", 0)
                if min_price <= product_price <= max_price:
                    product["precio_coincidencia"] = True
                    product["diferencia_precio"] = abs(product_price - target_price)
                    product["porcentaje_diferencia"] = round((abs(product_price - target_price) / target_price) * 100, 1)
                    matching_products.append(product)
            
            # Ordenar por menor diferencia de precio
            matching_products.sort(key=lambda x: x["diferencia_precio"])
            
            return matching_products
            
        except Exception as e:
            print(f"Error buscando productos por rango de precio: {e}")
            return []

# Función de utilidad para usar en el sistema principal
def calculate_product_prices(products_data: List[Dict]) -> List[Dict]:
    """
    Función principal para calcular precios de una lista de productos.
    
    Args:
        products_data: Lista de diccionarios con información de productos
                      Cada dict debe tener: nombre, precio, y opcionalmente peso/volumen
    
    Returns:
        Lista de productos con precios calculados
    """
    calculator = PriceCalculator()
    enriched_products = []
    
    for product in products_data:
        try:
            name = product.get("nombre", product.get("Nombre_Sku", ""))
            price_text = product.get("precio", product.get("precio_observado", ""))
            
            # Extraer precio numérico
            if isinstance(price_text, str):
                price = calculator.extract_price(price_text)
            else:
                price = float(price_text) if price_text else None
            
            if price and name:
                # Calcular precios por unidad
                price_info = calculator.calculate_unit_price(name, price)
                
                # Combinar información original con cálculos
                enriched_product = {**product, **price_info}
                enriched_products.append(enriched_product)
            else:
                # Agregar producto sin cálculos si falta información
                product["observaciones"] = ["Información insuficiente para calcular precios por unidad"]
                enriched_products.append(product)
                
        except Exception as e:
            product["error_calculo"] = f"Error procesando producto: {str(e)}"
            enriched_products.append(product)
    
    return enriched_products

if __name__ == "__main__":
    # Ejemplo de uso
    calculator = PriceCalculator()
    
    # Ejemplo con LALA CREMA PEQUEÑA 1
    example_products = [
        {"nombre": "LALA CREMA PEQUEÑA 200ML", "precio": 25.50},
        {"nombre": "LALA CREMA GRANDE 500ML", "precio": 45.00},
        {"nombre": "ALPURA CREMA 200ML", "precio": 28.00},
    ]
    
    print("🧮 CALCULADORA DE PRECIOS POR UNIDAD")
    print("=" * 50)
    
    for product in example_products:
        result = calculator.calculate_unit_price(product["nombre"], product["precio"])
        print(f"\n📦 {result['producto']}")
        print(f"💰 Precio: ${result['precio_producto']}")
        if result.get("precio_por_litro"):
            print(f"📊 Precio por litro: ${result['precio_por_litro']}")
        for obs in result.get("observaciones", []):
            print(f"   • {obs}")