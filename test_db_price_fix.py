#!/usr/bin/env python3
"""
Test para verificar que los precios de la base de datos se muestren correctamente
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from table_response_generator import TableResponseGenerator
from html_table_generator import HTMLTableGenerator

def test_db_price_mapping():
    """Probar que los precios de BD se mapeen correctamente"""
    
    print("🧪 PROBANDO MAPEO DE PRECIOS DE BASE DE DATOS")
    print("=" * 60)
    
    # Simular productos extraídos del análisis
    analysis_results = {
        'products': [
            {
                'name': 'Scotch-Brite',
                'price': 16.90,
                'price_text': '$16.90'
            },
            {
                'name': 'Axion',
                'price': 45.00,
                'price_text': '$45.00'
            }
        ]
    }
    
    # Simular resultados de búsqueda en BigQuery con estructura correcta
    search_results = {
        'products_found': [
            {
                'Nombre_Sku': 'SCOTCH BRITE FIBRA AMARILLA',
                'Precio_Neto': 14.50,  # Campo correcto de BigQuery
                'original_search': 'Scotch-Brite',
                'relevance_score': 85.0
            },
            {
                'Nombre_Sku': 'AXION DETERGENTE LIQUIDO 500ML',
                'Precio_Neto': 42.00,  # Campo correcto de BigQuery
                'original_search': 'Axion',
                'relevance_score': 90.0
            },
            {
                'Nombre_Sku': 'PRODUCTO SOLO EN BD',
                'Precio_Neto': 25.75,  # Producto que no está en análisis
                'original_search': 'Producto BD',
                'relevance_score': 70.0
            }
        ]
    }
    
    # URLs de imágenes simuladas
    image_urls = [
        'https://example.com/image1.jpg',
        'https://example.com/image2.jpg'
    ]
    
    # Crear instancia del generador de tabla
    table_gen = TableResponseGenerator(slack_client=None)
    
    # Generar datos combinados
    print("📊 Generando datos combinados...")
    combined_data = table_gen._combine_product_data(
        analysis_results['products'],
        search_results['products_found'],
        image_urls
    )
    
    print(f"✅ Productos combinados: {len(combined_data)}")
    
    # Verificar que los precios de BD se muestren correctamente
    db_prices_found = 0
    for product in combined_data:
        name = product.get('name', 'N/A')
        price_db = product.get('price_db', 'N/A')
        price_image = product.get('price_text', 'N/A')
        match_quality = product.get('match_quality', 'N/A')
        
        print(f"\n📦 {name}")
        print(f"   💰 Precio Imagen: {price_image}")
        print(f"   🏪 Precio BD: {price_db}")
        print(f"   🎯 Estado: {match_quality}")
        
        # Contar precios de BD válidos
        if price_db != 'No encontrado' and price_db != 'N/A' and '$' in str(price_db):
            db_prices_found += 1
    
    # Generar HTML para verificar
    print(f"\n🔍 Generando HTML de prueba...")
    html_gen = HTMLTableGenerator()
    html_content = html_gen.generate_analysis_table(
        combined_data,
        search_results,
        "SUCURSAL NETO #100",
        image_urls
    )
    
    # Guardar HTML para inspección
    with open('test_db_price_fix.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    # Verificar precios en HTML
    html_db_prices = 0
    for product in combined_data:
        price_db = product.get('price_db', '')
        if price_db != 'No encontrado' and '$' in str(price_db):
            if str(price_db) in html_content:
                html_db_prices += 1
    
    print(f"\n📈 RESULTADOS:")
    print(f"   • Productos procesados: {len(combined_data)}")
    print(f"   • Precios BD encontrados en datos: {db_prices_found}")
    print(f"   • Precios BD encontrados en HTML: {html_db_prices}")
    
    if db_prices_found > 0 and html_db_prices > 0:
        print(f"   🎉 ¡CORRECCIÓN EXITOSA! Los precios de BD aparecen correctamente")
        return True
    else:
        print(f"   ❌ Los precios de BD aún no aparecen correctamente")
        return False

if __name__ == "__main__":
    success = test_db_price_mapping()
    sys.exit(0 if success else 1)