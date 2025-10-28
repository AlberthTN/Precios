#!/usr/bin/env python3
"""
Script de prueba para verificar la corrección del mapeo de datos
entre table_response_generator y html_table_generator.
"""

import sys
import os
from html_table_generator import HTMLTableGenerator

def test_fixed_mapping():
    """Prueba la corrección del mapeo de datos."""
    
    print("🧪 PRUEBA DE CORRECCIÓN DE MAPEO DE DATOS")
    print("=" * 50)
    
    # Crear instancia del generador HTML
    html_generator = HTMLTableGenerator()
    
    # Datos simulados con la estructura correcta
    products_data = [
        {
            'name': 'LALA Crema',
            'price': 35.0,  # Valor numérico
            'price_text': '$35.00',  # Texto del precio
            'source': 'analysis'
        },
        {
            'name': 'LALA Leche Entera',
            'price': 72.0,  # Valor numérico
            'price_text': '$72.00',  # Texto del precio
            'source': 'analysis'
        },
        {
            'name': 'LALA Yogurt Natural',
            'price': 22.0,  # Valor numérico
            'price_text': '$22.00',  # Texto del precio
            'source': 'analysis'
        }
    ]
    
    # Datos simulados de búsqueda
    search_results = {
        'success': True,
        'products_found': [
            {'FCARTICULO': 'LALA Crema 450g', 'FNPRECIO': 33.50},
            {'FCARTICULO': 'LALA Leche Entera 1L', 'FNPRECIO': 70.00}
        ]
    }
    
    # URLs de imágenes simuladas
    image_urls = ['https://example.com/image1.jpg', 'https://example.com/image2.jpg', 'https://example.com/image3.jpg']
    
    try:
        # Generar HTML
        html_content = html_generator.generate_analysis_table(
            products_data=products_data,
            search_results=search_results,
            store_name='SUCURSAL NETO #100',
            image_urls=image_urls
        )
        
        print("✅ HTML generado exitosamente")
        print(f"📏 Longitud del HTML: {len(html_content)} caracteres")
        
        # Guardar HTML para inspección
        with open('test_fixed_mapping.html', 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print("💾 HTML guardado como: test_fixed_mapping.html")
        
        # Verificar que los precios aparecen en el HTML
        price_checks = ['$35.00', '$72.00', '$22.00']
        found_prices = []
        
        for price in price_checks:
            if price in html_content:
                found_prices.append(price)
                print(f"✅ Precio encontrado en HTML: {price}")
            else:
                print(f"❌ Precio NO encontrado en HTML: {price}")
        
        print(f"\n📊 Resumen:")
        print(f"   - Productos procesados: {len(products_data)}")
        print(f"   - Precios encontrados en HTML: {len(found_prices)}/{len(price_checks)}")
        
        if len(found_prices) == len(price_checks):
            print("🎉 ¡CORRECCIÓN EXITOSA! Todos los precios aparecen en el HTML")
            return True
        else:
            print("❌ La corrección no funcionó completamente")
            return False
            
    except Exception as e:
        print(f"❌ Error durante la prueba: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_fixed_mapping()
    sys.exit(0 if success else 1)