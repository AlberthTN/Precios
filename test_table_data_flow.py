#!/usr/bin/env python3
"""
Script de prueba para verificar el flujo de datos desde análisis hasta tabla
Simula datos reales para identificar dónde se pierden los productos
"""

import os
import sys
import json
from datetime import datetime

# Agregar el directorio actual al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from table_response_generator import TableResponseGenerator
from html_table_generator import HTMLTableGenerator

def create_mock_analysis_results():
    """Crear resultados de análisis simulados con marcas problemáticas"""
    return {
        "text": """
🤖 ANÁLISIS CONSOLIDADO - SUCURSAL NETO #100

📦 PRODUCTOS DETECTADOS:

PRODUCTO 1:
- MARCA: LALA
- PRECIO: $20.00
- CATEGORÍA: Leche

PRODUCTO 2:
- MARCA: LALA
- PRECIO: $35.00
- CATEGORÍA: Leche

PRODUCTO 3:
- MARCA: LALA
- PRECIO: $72.00
- CATEGORÍA: Leche

PRODUCTO 4:
- MARCA: Alpura
- PRECIO: $35.00
- CATEGORÍA: Leche

PRODUCTO 5:
- MARCA: Alpura
- PRECIO: $20.00
- CATEGORÍA: Crema

PRODUCTO 6:
- MARCA: Philadelphia
- PRECIO: $29.00
- CATEGORÍA: Queso
        """,
        "products": [
            {
                "name": "LALA",
                "price": 20.00,
                "price_text": "$20.00",
                "category": "Leche"
            },
            {
                "name": "LALA",
                "price": 35.00,
                "price_text": "$35.00",
                "category": "Leche"
            },
            {
                "name": "LALA",
                "price": 72.00,
                "price_text": "$72.00",
                "category": "Leche"
            },
            {
                "name": "Alpura",
                "price": 35.00,
                "price_text": "$35.00",
                "category": "Leche"
            },
            {
                "name": "Alpura",
                "price": 20.00,
                "price_text": "$20.00",
                "category": "Crema"
            },
            {
                "name": "Philadelphia",
                "price": 29.00,
                "price_text": "$29.00",
                "category": "Queso"
            }
                "price_text": "$14.50",
                "category": "Detergente"
            },
            {
                "name": "Cif",
                "price": 8.75,
                "price_text": "$8.75",
                "category": "Limpiador"
            }
        ]
    }

def create_mock_search_results():
    """Crear resultados de búsqueda simulados con productos encontrados usando estructura correcta de BigQuery"""
    return {
        "success": True,
        "message": "Productos encontrados exitosamente",
        "products_found": [
            {
                "Nombre_Sku": "LALA LECHE ENTERA 1L",
                "Precio_Neto": 19.50,
                "FITIENDAID": 100,
                "original_search": "LALA LECHE",
                "successful_strategy": "TIPO_Y_MARCA",
                "detected_price": 20.00,
                "relevance_score": 0.95
            },
            {
                "Nombre_Sku": "LALA LECHE DESLACTOSADA 1L", 
                "Precio_Neto": 34.90,
                "FITIENDAID": 100,
                "original_search": "LALA LECHE",
                "successful_strategy": "TIPO_Y_MARCA",
                "detected_price": 35.00,
                "relevance_score": 0.92
            },
            {
                "Nombre_Sku": "LALA LECHE LIGHT 1L",
                "Precio_Neto": 71.50,
                "FITIENDAID": 100,
                "original_search": "LALA LECHE",
                "successful_strategy": "TIPO_Y_MARCA", 
                "detected_price": 72.00,
                "relevance_score": 0.90
            },
            {
                "Nombre_Sku": "ALPURA LECHE ENTERA 1L",
                "Precio_Neto": 34.50,
                "FITIENDAID": 100,
                "original_search": "ALPURA LECHE",
                "successful_strategy": "TIPO_Y_MARCA",
                "detected_price": 35.00,
                "relevance_score": 0.88
            },
            {
                "Nombre_Sku": "ALPURA CREMA PARA BATIR 200ML",
                "Precio_Neto": 19.90,
                "FITIENDAID": 100,
                "original_search": "ALPURA CREMA",
                "successful_strategy": "TIPO_Y_MARCA",
                "detected_price": 20.00,
                "relevance_score": 0.85
            },
            {
                "Nombre_Sku": "PHILADELPHIA QUESO CREMA 150G",
                "Precio_Neto": 28.50,
                "FITIENDAID": 100,
                "original_search": "PHILADELPHIA QUESO",
                "successful_strategy": "TIPO_Y_MARCA",
                "detected_price": 29.00,
                "relevance_score": 0.93
            },
            {
                "Nombre_Sku": "MEDIA CREMA UHT LALA 480ML",
                "Precio_Neto": 30.0,
                "FITIENDAID": 100,
                "original_search": "Queso Crema",
                "successful_strategy": "TIPO_PRODUCTO",
                "detected_price": 29.0,
                "relevance_score": 0.75
            }
        ]
    }
            }
        ],
        "search_stats": {
            "total_products_searched": 6,
            "products_found": 6,
            "total_queries_executed": 6
        }
    }

def test_extract_products_from_analysis():
    """Probar extracción de productos del análisis"""
    print("\n🧪 PROBANDO EXTRACCIÓN DE PRODUCTOS DEL ANÁLISIS")
    print("=" * 60)
    
    generator = TableResponseGenerator(slack_client=None)
    analysis_results = create_mock_analysis_results()
    
    # Probar con texto
    print("📝 Probando extracción desde texto...")
    products_from_text = generator._extract_products_from_analysis(analysis_results["text"])
    print(f"   Productos extraídos del texto: {len(products_from_text)}")
    for i, product in enumerate(products_from_text, 1):
        print(f"   {i}. {product.get('name', 'Sin nombre')} - {product.get('price_text', 'Sin precio')} (valor: {product.get('price')})")
    
    # Probar con diccionario completo
    print("\n📊 Probando extracción desde diccionario...")
    products_from_dict = generator._extract_products_from_analysis(analysis_results)
    print(f"   Productos extraídos del diccionario: {len(products_from_dict)}")
    for i, product in enumerate(products_from_dict, 1):
        print(f"   {i}. {product.get('name', 'Sin nombre')} - {product.get('price_text', 'Sin precio')} (valor: {product.get('price')})")
    
    return products_from_dict

def test_extract_products_from_search():
    """Probar extracción de productos de la búsqueda"""
    print("\n🧪 PROBANDO EXTRACCIÓN DE PRODUCTOS DE BÚSQUEDA")
    print("=" * 60)
    
    generator = TableResponseGenerator(slack_client=None)
    search_results = create_mock_search_results()
    
    products_from_search = generator._extract_products_from_search(search_results)
    print(f"   Productos extraídos de búsqueda: {len(products_from_search)}")
    for i, product in enumerate(products_from_search, 1):
        print(f"   {i}. {product.get('name', 'Sin nombre')} - ${product.get('price_db', 'Sin precio')}")
    
    return products_from_search

def test_combine_product_data():
    """Probar combinación de datos de productos"""
    print("\n🧪 PROBANDO COMBINACIÓN DE DATOS DE PRODUCTOS")
    print("=" * 60)
    
    generator = TableResponseGenerator(slack_client=None)
    
    # Obtener productos de análisis y búsqueda
    analysis_products = test_extract_products_from_analysis()
    search_products = test_extract_products_from_search()
    
    image_urls = ["https://example.com/image1.jpg", "https://example.com/image2.jpg", "https://example.com/image3.jpg"]
    
    print(f"\n🔗 Combinando {len(analysis_products)} productos del análisis con {len(search_products)} de búsqueda...")
    
    combined_products = generator._combine_product_data(analysis_products, search_products, image_urls)
    
    print(f"   Productos combinados: {len(combined_products)}")
    print("\n📋 DATOS COMBINADOS DETALLADOS:")
    for i, product in enumerate(combined_products, 1):
        print(f"   Producto {i}:")
        print(f"      • Nombre: {product.get('name', 'N/A')}")
        print(f"      • Precio Imagen: {product.get('price_text', 'N/A')} (valor: {product.get('price')})")
        print(f"      • Precio BD: {product.get('price_db', 'N/A')}")
        print(f"      • Diferencia: {product.get('price_difference', 'N/A')}")
        print(f"      • Calidad Match: {product.get('match_quality', 'N/A')}")
        print(f"      • URL Imagen: {product.get('image_url', 'N/A')}")
        print()
    
    return combined_products

def test_prepare_table_data():
    """Probar preparación completa de datos para tabla"""
    print("\n🧪 PROBANDO PREPARACIÓN COMPLETA DE DATOS PARA TABLA")
    print("=" * 60)
    
    generator = TableResponseGenerator(slack_client=None)
    
    analysis_results = create_mock_analysis_results()
    search_results = create_mock_search_results()
    image_urls = ["https://example.com/image1.jpg", "https://example.com/image2.jpg", "https://example.com/image3.jpg"]
    store_name = "SUCURSAL NETO #100"
    
    table_data = generator._prepare_table_data(analysis_results, search_results, image_urls, store_name)
    
    print(f"   Tienda: {table_data.get('store_name')}")
    print(f"   Productos en tabla: {len(table_data.get('products', []))}")
    print(f"   Resumen: {table_data.get('summary', {})}")
    
    print("\n📊 PRODUCTOS FINALES PARA TABLA:")
    for i, product in enumerate(table_data.get('products', []), 1):
        print(f"   Producto {i}:")
        print(f"      • Nombre: {product.get('name', 'N/A')}")
        print(f"      • Precio Imagen: {product.get('price_text', 'N/A')}")
        print(f"      • Precio BD: {product.get('price_db', 'N/A')}")
        print(f"      • Diferencia: {product.get('price_difference', 'N/A')}")
        print()
    
    return table_data

def test_html_generation():
    """Probar generación de HTML con los datos preparados"""
    print("\n🧪 PROBANDO GENERACIÓN DE HTML")
    print("=" * 60)
    
    # Obtener datos preparados
    table_data = test_prepare_table_data()
    search_results = create_mock_search_results()
    image_urls = ["https://example.com/image1.jpg", "https://example.com/image2.jpg", "https://example.com/image3.jpg"]
    store_name = "SUCURSAL NETO #100"
    
    # Generar HTML
    html_generator = HTMLTableGenerator()
    html_content = html_generator.generate_analysis_table(
        products_data=table_data['products'],
        search_results=search_results,
        store_name=store_name,
        image_urls=image_urls
    )
    
    # Guardar HTML para inspección
    output_file = "D:\\IA\\Agentes\\seguridad\\test_table_data_flow.html"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"   ✅ HTML generado y guardado en: {output_file}")
    
    # Verificar que el HTML contiene los datos esperados
    required_data = ["Scotch-Brite", "Axion", "Cif", "$16.90", "$14.50", "$8.75", "$15.50", "$13.90", "$9.25"]
    missing_data = []
    
    for data in required_data:
        if data not in html_content:
            missing_data.append(data)
    
    if missing_data:
        print(f"   ❌ DATOS FALTANTES EN HTML: {missing_data}")
        return False
    else:
        print(f"   ✅ TODOS LOS DATOS ESPERADOS ESTÁN PRESENTES EN EL HTML")
        return True

def create_test_scenario_without_analysis():
    """Crear un escenario de prueba específico para el caso sin análisis de imagen"""
    print("\n🧪 PROBANDO ESCENARIO SIN ANÁLISIS DE IMAGEN")
    print("=" * 60)
    
    # Simular búsqueda de "Queso Crema" que encuentra "MEDIA CREMA UHT LALA 480ML"
    search_results = {
        "success": True,
        "message": "Productos encontrados exitosamente",
        "products_found": [
            {
                "Nombre_Sku": "MEDIA CREMA UHT LALA 480ML",
                "Precio_Neto": 30.0,
                "FITIENDAID": 100,
                "original_search": "Queso Crema",
                "successful_strategy": "TIPO_PRODUCTO",
                "detected_price": 29.0,
                "relevance_score": 0.75
            }
        ]
    }
    
    # Sin análisis de imagen (lista vacía)
    analysis_results = {"products": []}
    
    # Generar tabla
    generator = TableResponseGenerator(slack_client=None)
    image_urls = ["https://example.com/queso_crema.jpg"]
    
    success, message, image_bytes = generator.generate_table_response(
        analysis_results=analysis_results,
        search_results=search_results,
        image_urls=image_urls,
        store_name="SUCURSAL NETO #100"
    )
    
    print(f"   ✅ Resultado: {success}")
    print(f"   📝 Mensaje: {message}")
    
    return success

def main():
    """Función principal de prueba"""
    print("=" * 80)
    print("🧪 PRUEBA COMPLETA DEL FLUJO DE DATOS: ANÁLISIS → TABLA")
    print("=" * 80)
    
    try:
        # Ejecutar todas las pruebas
        test_extract_products_from_analysis()
        test_extract_products_from_search()
        test_combine_product_data()
        test_prepare_table_data()
        html_success = test_html_generation()
        
        # NUEVA PRUEBA: Escenario sin análisis de imagen
        print("\n" + "="*60)
        print("🎯 PRUEBA ESPECÍFICA: CASO SIN ANÁLISIS DE IMAGEN")
        print("="*60)
        scenario_success = create_test_scenario_without_analysis()
        
        print("\n" + "=" * 80)
        if html_success and scenario_success:
            print("✅ TODAS LAS PRUEBAS PASARON - EL FLUJO DE DATOS FUNCIONA CORRECTAMENTE")
            print("📄 Revisa el archivo test_table_data_flow.html para ver la tabla generada")
        else:
            print("❌ ALGUNAS PRUEBAS FALLARON - HAY PROBLEMAS EN EL FLUJO DE DATOS")
            if not scenario_success:
                print("   ❌ Específicamente: El escenario sin análisis de imagen falló")
        print("=" * 80)
        
        return html_success and scenario_success
        
    except Exception as e:
        print(f"\n❌ ERROR DURANTE LAS PRUEBAS: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)