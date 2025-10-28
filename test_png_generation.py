#!/usr/bin/env python3
"""
Test script para verificar la generación de PNG de forma independiente
Este script prueba cada componente por separado para identificar el problema
"""

import os
import sys
import json
from datetime import datetime

# Agregar el directorio actual al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from html_table_generator import HTMLTableGenerator
from html_to_image_converter import HTMLToImageConverter
from table_response_generator import TableResponseGenerator

def test_html_generation():
    """Test 1: Verificar generación de HTML"""
    print("🔍 Test 1: Generación de HTML")
    
    # Datos de prueba simulando productos extraídos
    products_data = [
        {
            "name": "Coca Cola 600ml",
            "price": "$2.50",
            "presentation": "600ml",
            "category": "Bebidas"
        },
        {
            "name": "Pepsi 500ml", 
            "price": "$2.00",
            "presentation": "500ml",
            "category": "Bebidas"
        }
    ]
    
    search_results = {"products": []}  # Mock search results
    
    try:
        generator = HTMLTableGenerator()
        html_content = generator.generate_analysis_table(
            products_data=products_data,
            search_results=search_results,
            store_name="SUCURSAL NETO #100",
            image_urls=["https://example.com/test.jpg"]
        )
        
        # Guardar HTML para inspección
        with open("test_output.html", "w", encoding="utf-8") as f:
            f.write(html_content)
            
        print("✅ HTML generado correctamente")
        print(f"📄 Archivo guardado: test_output.html")
        print(f"📏 Tamaño del HTML: {len(html_content)} caracteres")
        return html_content
        
    except Exception as e:
        print(f"❌ Error en generación de HTML: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_png_conversion(html_content):
    """Test 2: Verificar conversión HTML a PNG"""
    print("\n🔍 Test 2: Conversión HTML a PNG")
    
    if not html_content:
        print("❌ No hay contenido HTML para convertir")
        return None
        
    try:
        converter = HTMLToImageConverter()
        success, message, png_data = converter.convert_html_to_png(html_content)
        
        if success and png_data:
            # Guardar PNG para inspección
            with open("test_output.png", "wb") as f:
                f.write(png_data)
                
            print("✅ PNG generado correctamente")
            print(f"📄 Archivo guardado: test_output.png")
            print(f"📏 Tamaño del PNG: {len(png_data)} bytes")
            print(f"📝 Mensaje: {message}")
            return png_data
        else:
            print(f"❌ No se pudo generar el PNG: {message}")
            return None
            
    except Exception as e:
        print(f"❌ Error en conversión a PNG: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_string_parsing():
    """Test 3: Verificar parsing de string consolidado"""
    print("\n🔍 Test 3: Parsing de análisis consolidado")
    
    # Simular el formato de análisis consolidado que genera GPT-4o
    consolidated_analysis = """
ANÁLISIS CONSOLIDADO DE PRECIOS - SUCURSAL NETO #100

PRODUCTOS DETECTADOS:

PRODUCTO 1:
MARCA: Coca Cola
NOMBRE: Coca Cola Original
PRECIO: $2.50
PRESENTACIÓN: 600ml
CATEGORÍA: Bebidas

PRODUCTO 2:
MARCA: Pepsi
NOMBRE: Pepsi Cola
PRECIO: $2.00
PRESENTACIÓN: 500ml
CATEGORÍA: Bebidas

RESUMEN:
Se detectaron 2 productos de bebidas con precios competitivos.
"""
    
    try:
        # Crear una instancia mock de Slack client
        class MockSlackClient:
            pass
            
        generator = TableResponseGenerator(MockSlackClient())
        products = generator._extract_products_from_analysis(consolidated_analysis)
        
        print(f"✅ Productos extraídos: {len(products)}")
        for i, product in enumerate(products, 1):
            print(f"   Producto {i}: {product}")
            
        return products
        
    except Exception as e:
        print(f"❌ Error en parsing: {e}")
        import traceback
        traceback.print_exc()
        return []

def test_complete_flow():
    """Test 4: Flujo completo de generación"""
    print("\n🔍 Test 4: Flujo completo")
    
    consolidated_analysis = """
ANÁLISIS CONSOLIDADO DE PRECIOS - SUCURSAL NETO #100

PRODUCTOS DETECTADOS:

PRODUCTO 1:
MARCA: Coca Cola
NOMBRE: Coca Cola Original
PRECIO: $2.50
PRESENTACIÓN: 600ml
CATEGORÍA: Bebidas

PRODUCTO 2:
MARCA: Pepsi
NOMBRE: Pepsi Cola
PRECIO: $2.00
PRESENTACIÓN: 500ml
CATEGORÍA: Bebidas
"""
    
    try:
        # Mock Slack client
        class MockSlackClient:
            def files_upload_v2(self, **kwargs):
                print(f"📤 Mock upload: {kwargs.get('filename', 'unknown')}")
                return {"ok": True, "file": {"id": "mock_file_id"}}
        
        generator = TableResponseGenerator(MockSlackClient())
        
        # Simular el flujo completo usando el método correcto
        success, message, image_bytes = generator.generate_table_response(
            analysis_results=consolidated_analysis,  # String analysis
            search_results={"products": []},  # Mock search results
            image_urls=["https://example.com/test.jpg"],
            store_name="SUCURSAL NETO #100"
        )
        
        print(f"✅ Flujo completo ejecutado")
        print(f"📊 Éxito: {success}")
        print(f"📝 Mensaje: {message}")
        print(f"🖼️ Imagen generada: {'Sí' if image_bytes else 'No'}")
        
        if image_bytes:
            with open("test_complete_output.png", "wb") as f:
                f.write(image_bytes)
            print(f"📄 PNG guardado: test_complete_output.png ({len(image_bytes)} bytes)")
        
        return success
        
    except Exception as e:
        print(f"❌ Error en flujo completo: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    """Ejecutar todos los tests"""
    print("🚀 INICIANDO TESTS DE DIAGNÓSTICO PNG")
    print("=" * 50)
    
    # Test 1: HTML
    html_content = test_html_generation()
    
    # Test 2: PNG
    png_data = test_png_conversion(html_content)
    
    # Test 3: Parsing
    products = test_string_parsing()
    
    # Test 4: Flujo completo
    complete_result = test_complete_flow()
    
    # Resumen
    print("\n" + "=" * 50)
    print("📋 RESUMEN DE TESTS:")
    print(f"   HTML Generation: {'✅' if html_content else '❌'}")
    print(f"   PNG Conversion: {'✅' if png_data else '❌'}")
    print(f"   String Parsing: {'✅' if products else '❌'}")
    print(f"   Complete Flow: {'✅' if complete_result else '❌'}")
    
    if png_data:
        print("\n🎉 ¡PNG generado exitosamente!")
        print("   Revisa los archivos test_output.html y test_output.png")
    else:
        print("\n⚠️  Problema identificado en la generación de PNG")
        print("   Revisar logs de error arriba")

if __name__ == "__main__":
    main()