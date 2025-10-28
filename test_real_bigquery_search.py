#!/usr/bin/env python3
"""
Script para probar búsquedas reales en BigQuery una vez configuradas las credenciales.
"""

import os
import asyncio
from enhanced_product_search import enhanced_product_search
from bigquery_client import BigQueryClient

def test_credentials():
    """Verificar si las credenciales están configuradas."""
    print("🔐 VERIFICANDO CREDENCIALES DE BIGQUERY")
    print("=" * 50)
    
    creds_json = os.getenv('GOOGLE_APPLICATION_CREDENTIALS_JSON')
    creds_file = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    
    if creds_json:
        print("✅ GOOGLE_APPLICATION_CREDENTIALS_JSON encontrada")
        return True
    elif creds_file:
        print(f"✅ GOOGLE_APPLICATION_CREDENTIALS encontrada: {creds_file}")
        return True
    else:
        print("❌ No se encontraron credenciales de BigQuery")
        print("\n💡 Para configurar las credenciales:")
        print("   1. Opción 1: Establecer variable GOOGLE_APPLICATION_CREDENTIALS_JSON con el JSON completo")
        print("   2. Opción 2: Establecer variable GOOGLE_APPLICATION_CREDENTIALS con la ruta al archivo JSON")
        return False

async def test_real_search():
    """Probar búsquedas reales de productos comunes."""
    
    if not test_credentials():
        return
    
    print("\n🔍 PROBANDO BÚSQUEDAS REALES EN BIGQUERY")
    print("=" * 50)
    
    try:
        # Inicializar cliente BigQuery
        bq_client = BigQueryClient()
        print("✅ Cliente BigQuery inicializado")
        
        # Productos a buscar (los mismos del test)
        productos_test = ["Scotch-Brite", "Axion"]
        store_name = "SUCURSAL NETO #100"
        
        for i, producto in enumerate(productos_test, 1):
            print(f"\n📦 [{i}/{len(productos_test)}] Buscando: '{producto}'")
            print("-" * 40)
            
            # Realizar búsqueda mejorada
            search_results = await enhanced_product_search(
                products_detected=[producto],
                store_name=store_name,
                bq_client=bq_client
            )
            
            # Mostrar resultados
            if search_results.get('success'):
                productos_encontrados = search_results.get('products_found', [])
                print(f"✅ Encontrados: {len(productos_encontrados)} productos")
                
                for j, prod in enumerate(productos_encontrados[:3], 1):  # Mostrar solo los primeros 3
                    nombre = prod.get('Nombre_Sku', 'N/A')
                    precio = prod.get('Precio_Neto', 0)
                    tienda = prod.get('FITIENDAID', 'N/A')
                    score = prod.get('relevance_score', 0)
                    
                    print(f"   {j}. {nombre}")
                    print(f"      💰 Precio: ${precio}")
                    print(f"      🏪 Tienda: {tienda}")
                    print(f"      📊 Relevancia: {score:.1f}%")
            else:
                print(f"❌ No se encontraron productos para '{producto}'")
                mensaje = search_results.get('message', 'Sin mensaje')
                print(f"   Mensaje: {mensaje}")
        
        # Estadísticas generales
        print(f"\n📊 ESTADÍSTICAS DE BÚSQUEDA")
        print("=" * 30)
        stats = search_results.get('search_stats', {})
        print(f"Total productos buscados: {stats.get('total_products_searched', 0)}")
        print(f"Productos encontrados: {stats.get('products_found', 0)}")
        print(f"Consultas ejecutadas: {stats.get('total_queries_executed', 0)}")
        print(f"Tasa de éxito: {search_results.get('success_rate', 0):.1f}%")
        
    except Exception as e:
        print(f"❌ Error durante la búsqueda: {e}")
        import traceback
        traceback.print_exc()

def test_direct_queries():
    """Probar consultas SQL directas para productos comunes."""
    
    if not test_credentials():
        return
    
    print("\n🎯 PROBANDO CONSULTAS SQL DIRECTAS")
    print("=" * 40)
    
    try:
        bq_client = BigQueryClient()
        
        # Consultas directas para productos comunes
        queries = [
            {
                'name': 'Productos con "SCOTCH"',
                'query': """
                SELECT FCARTICULO, FNPRECIO, FITIENDAID
                FROM `neto-cloud.agente_rebeca.tiendas_articulos_precio`
                WHERE UPPER(FCARTICULO) LIKE '%SCOTCH%'
                LIMIT 5
                """
            },
            {
                'name': 'Productos con "AXION"',
                'query': """
                SELECT FCARTICULO, FNPRECIO, FITIENDAID
                FROM `neto-cloud.agente_rebeca.tiendas_articulos_precio`
                WHERE UPPER(FCARTICULO) LIKE '%AXION%'
                LIMIT 5
                """
            },
            {
                'name': 'Productos de limpieza',
                'query': """
                SELECT FCARTICULO, FNPRECIO, FITIENDAID
                FROM `neto-cloud.agente_rebeca.tiendas_articulos_precio`
                WHERE UPPER(FCARTICULO) LIKE '%FIBRA%' 
                   OR UPPER(FCARTICULO) LIKE '%ESPONJA%'
                   OR UPPER(FCARTICULO) LIKE '%DETERGENTE%'
                LIMIT 10
                """
            }
        ]
        
        for query_info in queries:
            print(f"\n🔍 {query_info['name']}:")
            print("-" * 30)
            
            results = bq_client.execute_query(query_info['query'])
            
            if results:
                print(f"✅ Encontrados: {len(results)} productos")
                for i, prod in enumerate(results, 1):
                    nombre = prod.get('FCARTICULO', 'N/A')
                    precio = prod.get('FNPRECIO', 0)
                    tienda = prod.get('FITIENDAID', 'N/A')
                    print(f"   {i}. {nombre} - ${precio} (Tienda: {tienda})")
            else:
                print("❌ No se encontraron productos")
    
    except Exception as e:
        print(f"❌ Error en consultas directas: {e}")

if __name__ == "__main__":
    print("🧪 PRUEBA DE BÚSQUEDA REAL EN BIGQUERY")
    print("=" * 60)
    
    # Ejecutar pruebas
    asyncio.run(test_real_search())
    test_direct_queries()
    
    print("\n✅ Pruebas completadas")