#!/usr/bin/env python3
"""
Script de prueba para verificar la funcionalidad de generación de tablas PNG
"""

import os
import sys
from datetime import datetime

# Agregar el directorio actual al path para importar los módulos
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from html_table_generator import HTMLTableGenerator
from html_to_image_converter import HTMLToImageConverter

def create_test_data():
    """Crear datos de prueba para la tabla"""
    
    # Datos de productos extraídos de la imagen
    extracted_products = [
        {
            'name': 'Coca Cola 2L',
            'price': 2.50,
            'location': 'Pasillo 3',
            'unit': 'botella'
        },
        {
            'name': 'Pan Integral',
            'price': 1.80,
            'location': 'Panadería',
            'unit': 'unidad'
        },
        {
            'name': 'Leche Entera 1L',
            'price': 1.20,
            'location': 'Lácteos',
            'unit': 'litro'
        }
    ]
    
    # Datos de búsqueda en BigQuery
    search_results = [
        {
            'product_name': 'Coca Cola 2L',
            'store_name': 'SuperMax',
            'price': 2.45,
            'location': 'Centro Comercial',
            'last_updated': '2024-01-15'
        },
        {
            'product_name': 'Pan Integral',
            'store_name': 'Panadería Central',
            'price': 1.75,
            'location': 'Calle Principal',
            'last_updated': '2024-01-14'
        },
        {
            'product_name': 'Leche Entera 1L',
            'store_name': 'Lácteos del Valle',
            'price': 1.15,
            'location': 'Zona Norte',
            'last_updated': '2024-01-16'
        }
    ]
    
    # Comparaciones de precios
    price_comparisons = [
        {
            'product': 'Coca Cola 2L',
            'image_price': 2.50,
            'db_price': 2.45,
            'difference': 0.05,
            'percentage': 2.04
        },
        {
            'product': 'Pan Integral',
            'image_price': 1.80,
            'db_price': 1.75,
            'difference': 0.05,
            'percentage': 2.86
        },
        {
            'product': 'Leche Entera 1L',
            'image_price': 1.20,
            'db_price': 1.15,
            'difference': 0.05,
            'percentage': 4.35
        }
    ]
    
    return {
        'extracted_products': extracted_products,
        'search_results': search_results,
        'price_comparisons': price_comparisons,
        'image_url': 'https://files.slack.com/files-pri/T123456/F123456/test_image.jpg',
        'analysis_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

def test_html_generation():
    """Probar la generación de HTML"""
    print("🧪 Probando generación de HTML...")
    
    generator = HTMLTableGenerator()
    test_data = create_test_data()
    
    try:
        html_content = generator.generate_analysis_table(
            products_data=test_data['extracted_products'],
            search_results={'results': test_data['search_results']},
            store_name="Tienda de Prueba",
            image_urls=[test_data['image_url']]
        )
        
        # Guardar HTML para inspección
        with open('test_table.html', 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print("✅ HTML generado exitosamente")
        print(f"📄 Archivo guardado como: test_table.html")
        print(f"📏 Tamaño del HTML: {len(html_content)} caracteres")
        
        return html_content
        
    except Exception as e:
        print(f"❌ Error generando HTML: {e}")
        return None

def test_png_conversion(html_content):
    """Probar la conversión HTML a PNG"""
    print("\n🧪 Probando conversión HTML a PNG...")
    
    converter = HTMLToImageConverter()
    
    try:
        success, message, png_bytes = converter.convert_html_to_png(html_content)
        
        if success and png_bytes:
            # Guardar PNG para inspección
            with open('test_table.png', 'wb') as f:
                f.write(png_bytes)
            
            print("✅ PNG generado exitosamente")
            print(f"🖼️ Archivo guardado como: test_table.png")
            print(f"📏 Tamaño del PNG: {len(png_bytes)} bytes")
            print(f"📝 Mensaje: {message}")
            
            return png_bytes
        else:
            print(f"❌ Error: {message}")
            return None
            
    except Exception as e:
        print(f"❌ Error convirtiendo a PNG: {e}")
        return None

def test_full_pipeline():
    """Probar todo el pipeline completo"""
    print("🚀 Iniciando prueba completa del pipeline...\n")
    
    # Paso 1: Generar HTML
    html_content = test_html_generation()
    if not html_content:
        print("❌ Fallo en la generación de HTML. Abortando prueba.")
        return False
    
    # Paso 2: Convertir a PNG
    png_bytes = test_png_conversion(html_content)
    if not png_bytes:
        print("❌ Fallo en la conversión a PNG. Abortando prueba.")
        return False
    
    print("\n🎉 ¡Prueba completa exitosa!")
    print("📋 Resumen:")
    print(f"   - HTML generado: ✅ ({len(html_content)} caracteres)")
    print(f"   - PNG convertido: ✅ ({len(png_bytes)} bytes)")
    print(f"   - Archivos creados: test_table.html, test_table.png")
    
    return True

if __name__ == "__main__":
    print("=" * 60)
    print("🧪 PRUEBA DE GENERACIÓN DE TABLAS PNG")
    print("=" * 60)
    
    success = test_full_pipeline()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ TODAS LAS PRUEBAS PASARON")
    else:
        print("❌ ALGUNAS PRUEBAS FALLARON")
    print("=" * 60)