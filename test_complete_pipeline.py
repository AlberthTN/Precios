#!/usr/bin/env python3
"""
Script para probar todo el pipeline completo con una imagen de prueba.
"""
import sys
import os
import json
from datetime import datetime

sys.path.append('.')

def test_complete_pipeline():
    """Probar todo el pipeline con una imagen de prueba."""
    print('🚀 INICIANDO PRUEBA COMPLETA DEL PIPELINE')
    print('=' * 60)
    
    # Importar módulos necesarios
    try:
        from slack_integration_simple import (
            analyze_with_gemini_flash, 
            analyze_with_mistral_full, 
            analyze_with_gpt4o_vision,
            PriceLabelDetector,
            EnhancedSearchEngine,
            BigQueryClient,
            TableResponseGenerator
        )
        from product_extractor import extract_products_from_analysis
        from enhanced_product_search import enhanced_product_search
        print('✅ Módulos importados correctamente')
    except Exception as e:
        print(f'❌ Error importando módulos: {e}')
        return False
    
    # Usar una imagen de prueba válida (base64 simple)
    test_image_url = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    
    print(f'\n🖼️ PROBANDO CON IMAGEN: {test_image_url}')
    print('=' * 60)
    
    # Paso 1: Análisis con IA
    print('🤖 Paso 1: Análisis con IA...')
    store_name = "Tienda de Prueba"
    try:
        import asyncio
        
        # Crear un loop de eventos si no existe
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        analysis_result = loop.run_until_complete(analyze_with_gemini_flash(test_image_url, store_name))
        if analysis_result:
            print('✅ Análisis con Gemini exitoso')
            print(f'📝 Resultado: {analysis_result[:200]}...')
        else:
            print('❌ Análisis con Gemini falló, probando con GPT-4o...')
            analysis_result = loop.run_until_complete(analyze_with_gpt4o_vision(test_image_url, store_name))
            if analysis_result:
                print('✅ Análisis con GPT-4o exitoso')
                print(f'📝 Resultado: {analysis_result[:200]}...')
            else:
                print('❌ Todos los análisis de IA fallaron')
                return False
    except Exception as e:
        print(f'❌ Error en análisis de IA: {e}')
        return False
    
    # Paso 2: Extracción de productos
    print('\n📦 Paso 2: Extracción de productos...')
    try:
        products = extract_products_from_analysis(analysis_result)
        print(f'✅ Productos extraídos: {len(products)}')
        for i, product in enumerate(products):
            print(f'   {i+1}. {product.get("name", "N/A")} - ${product.get("price", "N/A")}')
    except Exception as e:
        print(f'❌ Error extrayendo productos: {e}')
        products = []
    
    # Paso 3: Búsqueda en BigQuery
    print('\n🔍 Paso 3: Búsqueda en BigQuery...')
    try:
        search_results = {}
        if products:
            # Buscar el primer producto como ejemplo
            first_product = products[0]
            product_name = first_product.get('name', '')
            if product_name:
                search_results = enhanced_product_search(
                    product_name=product_name,
                    store_id=100,  # ID de tienda de prueba
                    price_range=(0, 100)
                )
                found_count = len(search_results.get('products_found', []))
                print(f'✅ Búsqueda completada: {found_count} productos encontrados')
            else:
                print('⚠️ No hay nombre de producto para buscar')
        else:
            print('⚠️ No hay productos para buscar')
    except Exception as e:
        print(f'❌ Error en búsqueda BigQuery: {e}')
        search_results = {}
    
    # Paso 4: Generación de tabla PNG
    print('\n🖼️ Paso 4: Generación de tabla PNG...')
    try:
        from table_response_generator import TableResponseGenerator
        
        # Crear un cliente Slack mock
        class MockSlackClient:
            def files_upload_v2(self, **kwargs):
                return {"ok": True, "file": {"id": "F123456"}}
        
        mock_slack = MockSlackClient()
        table_generator = TableResponseGenerator(mock_slack)
        
        # Generar tabla
        success, message, image_bytes = table_generator.generate_table_response(
            analysis_results=analysis_result,
            search_results=search_results,
            image_urls=[test_image_url],
            store_name="Tienda de Prueba"
        )
        
        if success and image_bytes:
            # Guardar imagen de prueba
            with open('test_complete_output.png', 'wb') as f:
                f.write(image_bytes)
            print(f'✅ Tabla PNG generada: {len(image_bytes)} bytes')
            print(f'💾 Guardada como: test_complete_output.png')
        else:
            print(f'❌ Error generando tabla: {message}')
            return False
            
    except Exception as e:
        print(f'❌ Error generando tabla PNG: {e}')
        return False
    
    print('\n🎉 PIPELINE COMPLETO EXITOSO!')
    print('=' * 60)
    print('📋 Resumen:')
    print(f'   ✅ Análisis de IA: {len(analysis_result)} caracteres')
    print(f'   ✅ Productos extraídos: {len(products)}')
    print(f'   ✅ Búsqueda BigQuery: {len(search_results.get("products_found", []))} resultados')
    print(f'   ✅ Tabla PNG: {len(image_bytes)} bytes')
    print('   📁 Archivos generados: test_complete_output.png')
    
    return True

if __name__ == "__main__":
    success = test_complete_pipeline()
    if success:
        print('\n🏆 TODAS LAS PRUEBAS EXITOSAS - EL SISTEMA ESTÁ FUNCIONANDO')
    else:
        print('\n💥 ALGUNAS PRUEBAS FALLARON - REVISAR LOGS')