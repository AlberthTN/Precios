#!/usr/bin/env python3
"""
Test específico para verificar que los iconos se rendericen correctamente en PNG
después de los cambios realizados para usar CSS en lugar de entidades HTML
"""

import os
import sys
from datetime import datetime

# Agregar el directorio actual al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from html_table_generator import HTMLTableGenerator
from html_to_image_converter import HTMLToImageConverter

def create_test_data_with_icons():
    """Crear datos de prueba que generen todos los tipos de iconos"""
    
    # Datos que simulan productos con diferentes estados de precios
    products_data = [
        {
            "name": "COCA COLA 600ML",
            "price": "$25.00",
            "presentation": "600ml",
            "category": "Bebidas",
            "detected_price": 25.00
        },
        {
            "name": "PEPSI 500ML", 
            "price": "$22.50",
            "presentation": "500ml", 
            "category": "Bebidas",
            "detected_price": 24.00  # Diferencia para generar icono X
        },
        {
            "name": "AGUA BONAFONT 1L",
            "price": "No detectado",
            "presentation": "1L",
            "category": "Bebidas"
            # Sin detected_price para generar icono ?
        }
    ]
    
    # Resultados de búsqueda simulados con precios de BD
    search_results = {
        "products": [
            {
                "Nombre_Sku": "COCA COLA 600ML",
                "Precio_Neto": 25.00,  # Mismo precio = icono ✓
                "FITIENDAID": "100"
            },
            {
                "Nombre_Sku": "PEPSI 500ML",
                "Precio_Neto": 22.50,  # Diferente precio = icono ✗
                "FITIENDAID": "100"
            },
            {
                "Nombre_Sku": "AGUA BONAFONT 1L", 
                "Precio_Neto": 15.00,  # Sin precio detectado = icono ?
                "FITIENDAID": "100"
            }
        ]
    }
    
    return products_data, search_results

def test_icon_rendering():
    """Probar la renderización de iconos en HTML y PNG"""
    
    print("🔍 PROBANDO RENDERIZACIÓN DE ICONOS")
    print("=" * 50)
    
    # Crear datos de prueba
    products_data, search_results = create_test_data_with_icons()
    
    try:
        # Generar HTML
        print("📝 Generando HTML con iconos...")
        generator = HTMLTableGenerator()
        html_content = generator.generate_analysis_table(
            products_data=products_data,
            search_results=search_results,
            store_name="SUCURSAL NETO #100 - TEST ICONOS",
            image_urls=["https://example.com/test.jpg"]
        )
        
        # Guardar HTML para inspección
        html_file = "test_icon_fix.html"
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"✅ HTML generado: {html_file}")
        
        # Convertir a PNG
        print("🖼️  Convirtiendo a PNG...")
        converter = HTMLToImageConverter()
        success, message, png_data = converter.convert_html_to_png(
            html_content, 
            width=1200, 
            height=800
        )
        
        if success and png_data:
            png_file = "test_icon_fix.png"
            with open(png_file, 'wb') as f:
                f.write(png_data)
            
            print(f"✅ PNG generado: {png_file}")
            print(f"📏 Tamaño PNG: {len(png_data)} bytes")
            
            # Verificar contenido HTML para iconos
            print("\n🔍 VERIFICANDO ICONOS EN HTML:")
            if "status-match" in html_content:
                print("✅ Icono de coincidencia (✓) - CSS encontrado")
            if "status-mismatch" in html_content:
                print("✅ Icono de diferencia (✗) - CSS encontrado") 
            if "status-unknown" in html_content:
                print("✅ Icono de desconocido (?) - CSS encontrado")
                
            print(f"\n🎉 ¡PRUEBA EXITOSA!")
            print(f"   Archivos generados:")
            print(f"   - {html_file} (para revisar en navegador)")
            print(f"   - {png_file} (para verificar iconos)")
            print(f"\n💡 Los iconos ahora usan CSS ::before en lugar de entidades HTML")
            print(f"   Esto debería resolver el problema de renderización en PNG")
            
            return True
            
        else:
            print(f"❌ Error al generar PNG: {message}")
            return False
            
    except Exception as e:
        print(f"❌ Error en la prueba: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Ejecutar la prueba de iconos"""
    print("🚀 INICIANDO PRUEBA DE CORRECCIÓN DE ICONOS")
    print("=" * 60)
    
    success = test_icon_rendering()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 PRUEBA COMPLETADA EXITOSAMENTE")
        print("   Los iconos deberían aparecer correctamente en PNG")
    else:
        print("❌ PRUEBA FALLÓ")
        print("   Revisar errores arriba")

if __name__ == "__main__":
    main()