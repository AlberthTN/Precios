#!/usr/bin/env python3
"""
Script para probar la corrección final del problema de campos faltantes.
Simula el flujo completo con datos estructurados.
"""

import asyncio
import json
from table_response_generator import TableResponseGenerator

async def test_final_fix():
    """Prueba la corrección final con datos estructurados completos."""
    
    print("🧪 PRUEBA FINAL: Verificando que todos los campos se muestren correctamente")
    print("=" * 70)
    
    # Simular analysis_result estructurado (como lo devuelve analyze_with_mistral_ocr)
    analysis_result = {
        "text": """🤖 ANÁLISIS CONSOLIDADO - SUCURSAL NETO #100

📦 PRODUCTOS DETECTADOS:

PRODUCTO 1:
- MARCA: Scotch-Brite
- PRECIO: $16.90
- CATEGORÍA: Limpieza
- UBICACIÓN: Estante superior

PRODUCTO 2:
- MARCA: Axion
- PRECIO: $45.00
- CATEGORÍA: Detergente
- UBICACIÓN: Estante medio

✅ Análisis completado exitosamente""",
        "search_results": {
            "success": True,
            "products_found": [
                {
                    "Nombre_Sku": "SCOTCH BRITE ESPONJA MULTIUSOS",
                    "Articulo_BAE": "12345",
                    "Precio_Neto": 14.50,
                    "FITIENDAID": 100,
                    "tabla_origen": "neto_tiendas",
                    "original_search": "Scotch-Brite",
                    "match_quality": "Excelente",
                    "similarity_score": 0.95
                },
                {
                    "Nombre_Sku": "AXION DETERGENTE LIQUIDO 1L",
                    "Articulo_BAE": "67890",
                    "Precio_Neto": 42.00,
                    "FITIENDAID": 100,
                    "tabla_origen": "neto_tiendas",
                    "original_search": "Axion",
                    "match_quality": "Excelente",
                    "similarity_score": 0.92
                }
            ],
            "search_stats": {
                "total_products_searched": 2,
                "products_found": 2,
                "total_queries_executed": 4
            }
        }
    }
    
    # Crear generador de tabla (mock del slack_client)
    class MockSlackClient:
        def files_upload(self, **kwargs):
            return {"ok": True, "file": {"id": "test_file_id"}}
    
    table_generator = TableResponseGenerator(MockSlackClient())
    
    # Preparar datos para la tabla
    table_data = table_generator._prepare_table_data(
        analysis_results=analysis_result,  # Pasar el resultado completo
        search_results=analysis_result["search_results"],
        image_urls=["https://example.com/test_image.jpg"],
        store_name="SUCURSAL NETO #100"
    )
    
    print("📊 DATOS PREPARADOS PARA LA TABLA:")
    print(f"   - Tienda: {table_data['store_name']}")
    print(f"   - Productos: {len(table_data['products'])}")
    print(f"   - Productos analizados: {table_data['summary']['total_products_analyzed']}")
    print(f"   - Productos encontrados en BD: {table_data['summary']['total_products_found_db']}")
    
    print("\n🔍 DETALLE DE PRODUCTOS:")
    for i, product in enumerate(table_data['products'], 1):
        print(f"\n   PRODUCTO {i}:")
        print(f"     - Nombre: {product['name']}")
        print(f"     - Precio Imagen: {product['price_text']}")
        print(f"     - Precio BD: {product['price_db']}")
        print(f"     - Diferencia: {product['price_difference']}")
        print(f"     - Estado: {product.get('status', 'N/A')}")
        print(f"     - Calidad Match: {product.get('match_quality', 'N/A')}")
    
    # Generar HTML usando el método correcto - pasar directamente los productos procesados
    from html_table_generator import HTMLTableGenerator
    html_generator = HTMLTableGenerator()
    
    print(f"🔍 PRODUCTOS PROCESADOS ({len(table_data['products'])}):")
    for i, product in enumerate(table_data['products']):
        print(f"   Producto {i+1}: {product}")
    
    html_content = html_generator.generate_analysis_table(
        table_data['products'],  # Usar los productos procesados directamente
        analysis_result["search_results"], 
        "SUCURSAL NETO #100"
    )
    
    # Guardar HTML
    output_file = "D:\\IA\\Agentes\\seguridad\\test_final_fix.html"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"\n✅ HTML generado exitosamente: {output_file}")
    
    # Verificar que el HTML contiene todos los campos
    required_fields = ["Precio Imagen", "Precio BD", "Diferencia", "Estado"]
    missing_fields = []
    
    for field in required_fields:
        if field not in html_content:
            missing_fields.append(field)
    
    if missing_fields:
        print(f"\n❌ CAMPOS FALTANTES EN HTML: {missing_fields}")
        return False
    else:
        print(f"\n✅ TODOS LOS CAMPOS REQUERIDOS ESTÁN PRESENTES EN EL HTML")
        
        # Verificar que hay datos en las filas
        if "$16.90" in html_content and "$14.50" in html_content and "$2.40" in html_content:
            print("✅ DATOS DE PRECIOS CORRECTAMENTE INCLUIDOS")
            return True
        else:
            print("❌ DATOS DE PRECIOS NO ENCONTRADOS EN HTML")
            return False

if __name__ == "__main__":
    success = asyncio.run(test_final_fix())
    if success:
        print("\n🎉 PRUEBA FINAL EXITOSA: Todos los campos se muestran correctamente")
    else:
        print("\n❌ PRUEBA FINAL FALLIDA: Hay problemas con los campos")