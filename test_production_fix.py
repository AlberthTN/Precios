#!/usr/bin/env python3
"""
Test final para verificar que la corrección funciona en el flujo de producción real.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from table_response_generator import TableResponseGenerator
from html_table_generator import HTMLTableGenerator
import asyncio

def test_production_flow():
    """Test que simula el flujo completo de producción."""
    print("🚀 PROBANDO FLUJO DE PRODUCCIÓN COMPLETO")
    print("=" * 60)
    
    # 1. Simular datos reales como los que llegan de Slack
    analysis_results = """
    Análisis de productos detectados:
    
    1. Scotch-Brite - Precio: $16.90
    2. Axion - Precio: $45.00
    """
    
    search_results = [
        {
            'name': 'Scotch-Brite Esponja',
            'Nombre_Sku': 'Scotch-Brite',
            'Precio_Neto': 15.50,
            'original_search': 'scotch brite'
        },
        {
            'name': 'Axion Detergente',
            'Nombre_Sku': 'Axion',
            'Precio_Neto': 42.00,
            'original_search': 'axion'
        }
    ]
    
    image_urls = ["https://example.com/image1.jpg"]
    store_name = "SUCURSAL NETO #100"
    
    print(f"📊 DATOS DE ENTRADA:")
    print(f"   • Analysis results: {len(analysis_results)} caracteres")
    print(f"   • Search results: {len(search_results)} productos")
    print(f"   • Image URLs: {len(image_urls)}")
    print(f"   • Store: {store_name}")
    print()
    
    # 2. Usar TableResponseGenerator como en producción (con mock client)
    print("🔄 PROCESANDO CON TABLE RESPONSE GENERATOR...")
    
    # Mock del slack client
    class MockSlackClient:
        pass
    
    table_generator = TableResponseGenerator(MockSlackClient())
    
    try:
        # Simular el método generate_and_send_table
        combined_data = table_generator._combine_product_data(
            table_generator._extract_products_from_analysis(analysis_results),
            search_results,
            image_urls  # Agregar el parámetro faltante
        )
        
        print(f"   ✅ Productos combinados: {len(combined_data)}")
        
        # 3. Mostrar resultados detallados
        print("\n📋 RESULTADOS DETALLADOS:")
        db_prices_found = 0
        for i, product in enumerate(combined_data, 1):
            print(f"   Producto {i}:")
            print(f"      • Nombre: {product['name']}")
            print(f"      • Precio Imagen: {product.get('price_text', 'No detectado')}")
            print(f"      • Precio BD: {product.get('price_db', 'No encontrado')}")
            if product.get('price_db', 'No encontrado') != 'No encontrado':
                db_prices_found += 1
            print(f"      • Diferencia: {product.get('price_difference', 'N/A')}")
            print()
        
        # 4. Verificar que se encontraron precios de BD
        print(f"📈 RESUMEN:")
        print(f"   • Total productos: {len(combined_data)}")
        print(f"   • Precios BD encontrados: {db_prices_found}/{len(combined_data)}")
        
        if db_prices_found > 0:
            print("   🎉 ¡ÉXITO! Se encontraron precios de base de datos")
            return True
        else:
            print("   ❌ ERROR: No se encontraron precios de base de datos")
            return False
            
    except Exception as e:
        print(f"   ❌ ERROR en el procesamiento: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_production_flow()
    if success:
        print("\n✅ PRUEBA DE PRODUCCIÓN EXITOSA")
        sys.exit(0)
    else:
        print("\n❌ PRUEBA DE PRODUCCIÓN FALLIDA")
        sys.exit(1)