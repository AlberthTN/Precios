#!/usr/bin/env python3
"""
Test que simula exactamente el escenario real de producción
para identificar por qué los precios de BD no aparecen.
"""

import json
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from table_response_generator import TableResponseGenerator
from html_table_generator import HTMLTableGenerator

def test_real_production_scenario():
    """Simula el escenario real de producción paso a paso."""
    
    print("🔍 SIMULANDO ESCENARIO REAL DE PRODUCCIÓN")
    print("=" * 60)
    
    # 1. Simular datos de análisis de imagen (como los que vienen de Mistral/GPT)
    analysis_results = """
    Análisis de productos detectados:
    
    1. Scotch-Brite - Precio: $16.90
    2. Axion - Precio: $45.00
    """
    
    # 2. Simular search_results como los que vienen de BigQuery
    search_results = {
        'products_found': [
            {
                'Nombre_Sku': 'Scotch-Brite Esponja Multiuso',
                'Precio_Neto': 15.50,
                'FCARTICULO': 'SCOTCH001',
                'original_search': 'scotch-brite',
                'successful_strategy': 'exact_match'
            },
            {
                'Nombre_Sku': 'Axion Detergente Líquido',
                'Precio_Neto': 42.00,
                'FCARTICULO': 'AXION001', 
                'original_search': 'axion',
                'successful_strategy': 'exact_match'
            }
        ],
        'total_found': 2,
        'search_strategies_used': ['exact_match']
    }
    
    # 3. URLs de imágenes simuladas
    image_urls = ['http://example.com/image1.jpg']
    store_name = "SUCURSAL NETO #100"
    
    print("📊 DATOS DE ENTRADA:")
    print(f"   • Analysis results: {len(analysis_results)} caracteres")
    print(f"   • Search results: {len(search_results['products_found'])} productos")
    print(f"   • Image URLs: {len(image_urls)}")
    print(f"   • Store: {store_name}")
    print()
    
    # 4. Crear generador y procesar datos
    print("🔄 PROCESANDO DATOS...")
    generator = TableResponseGenerator(slack_client=None)  # Sin cliente para test
    
    # 5. Extraer productos del análisis
    print("📝 Extrayendo productos del análisis...")
    analysis_products = generator._extract_products_from_analysis(analysis_results)
    print(f"   ✅ Productos extraídos: {len(analysis_products)}")
    for i, product in enumerate(analysis_products, 1):
        print(f"      {i}. {product.get('name', 'N/A')} - ${product.get('price', 'N/A')}")
    print()
    
    # 6. Combinar datos
    print("🔗 Combinando datos de análisis y búsqueda...")
    combined_data = generator._combine_product_data(
        analysis_products, 
        search_results.get('products_found', []), 
        image_urls
    )
    print(f"   ✅ Productos combinados: {len(combined_data)}")
    print()
    
    # 7. Mostrar datos combinados detalladamente
    print("📋 DATOS COMBINADOS DETALLADOS:")
    for i, product in enumerate(combined_data, 1):
        print(f"   Producto {i}:")
        print(f"      • Nombre: {product.get('name', 'N/A')}")
        print(f"      • Precio Imagen: {product.get('price_text', 'N/A')}")
        print(f"      • Precio BD: {product.get('price_db', 'N/A')}")
        print(f"      • Diferencia: {product.get('price_difference', 'N/A')}")
        print(f"      • Estado: {product.get('match_quality', 'N/A')}")
        print()
    
    # 8. Transformar datos para el HTML generator
    print("🔄 TRANSFORMANDO DATOS PARA HTML...")
    html_data = []
    for product in combined_data:
        # Extraer valor numérico de la diferencia si existe
        difference_value = None
        difference_text = product.get('price_difference', 'N/A')
        
        if difference_text and difference_text != 'N/A':
            try:
                # Extraer número de strings como "$1.40 (Más caro)"
                import re
                match = re.search(r'\$?([-+]?\d+\.?\d*)', difference_text)
                if match:
                    difference_value = float(match.group(1))
            except:
                difference_value = None
        
        html_data.append({
            'product_name': product['name'],
            'image_price': product.get('price_text', 'No detectado'),
            'image_price_text': product.get('price_text', 'No detectado'),
            'db_price': product.get('price_db', 'No encontrado'),
            'db_price_text': product.get('price_db', 'No encontrado'),
            'difference': difference_value,  # Valor numérico para comparación
            'difference_text': difference_text,  # Texto formateado para mostrar
            'status': 'COMPLETO' if product.get('price_db', 'No encontrado') != 'No encontrado' else 'PARCIAL',
            'image_url': product.get('image_url')
        })
    
    # 9. Generar HTML usando el método correcto
    print("🌐 GENERANDO HTML...")
    html_generator = HTMLTableGenerator()
    html_content = html_generator._generate_table(html_data)  # Usar datos transformados
    
    # 9. Guardar HTML para inspección
    html_file = "test_real_scenario.html"
    with open(html_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"   ✅ HTML guardado en: {html_file}")
    
    # 10. Verificar precios en HTML
    print("🔍 VERIFICANDO PRECIOS EN HTML...")
    price_checks = [
        ("$15.50", "Precio BD Scotch-Brite"),
        ("$42.00", "Precio BD Axion"),
        ("$16.90", "Precio Imagen Scotch-Brite"),
        ("$45.00", "Precio Imagen Axion")
    ]
    
    found_prices = 0
    for price, description in price_checks:
        if price in html_content:
            print(f"   ✅ {description}: {price} - ENCONTRADO")
            found_prices += 1
        else:
            print(f"   ❌ {description}: {price} - NO ENCONTRADO")
    
    print()
    print("📈 RESULTADOS FINALES:")
    print(f"   • Productos procesados: {len(combined_data)}")
    print(f"   • Precios encontrados en HTML: {found_prices}/{len(price_checks)}")
    
    if found_prices == len(price_checks):
        print("   🎉 ¡ÉXITO! Todos los precios aparecen correctamente")
        return True
    else:
        print("   ❌ PROBLEMA: Algunos precios no aparecen en el HTML")
        
        # Análisis adicional
        print("\n🔍 ANÁLISIS ADICIONAL:")
        print("   Buscando 'No encontrado' en HTML...")
        no_encontrado_count = html_content.count("No encontrado")
        print(f"   • Ocurrencias de 'No encontrado': {no_encontrado_count}")
        
        print("   Buscando precios específicos...")
        for price, desc in price_checks:
            count = html_content.count(price)
            print(f"   • '{price}' aparece {count} veces en HTML")
        
        return False

if __name__ == "__main__":
    success = test_real_production_scenario()
    sys.exit(0 if success else 1)