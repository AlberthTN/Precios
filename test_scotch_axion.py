#!/usr/bin/env python3
"""
Test script to search for Scotch-Brite and Axion products in BigQuery
"""
from bigquery_client import BigQueryClient
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_scotch_brite_search():
    """Test search for Scotch-Brite products"""
    print('🔍 PROBANDO BÚSQUEDA DE SCOTCH-BRITE')
    print('=' * 50)
    
    bq = BigQueryClient()
    query = """
    SELECT FCARTICULO, FNPRECIO, FITIENDAID
    FROM `neto-cloud.agente_rebeca.tiendas_articulos_precio`
    WHERE UPPER(FCARTICULO) LIKE '%SCOTCH%'
       OR UPPER(FCARTICULO) LIKE '%BRITE%'
    LIMIT 10
    """
    
    results = bq.execute_query(query)
    print(f'📦 Productos Scotch-Brite encontrados: {len(results)}')
    
    for i, row in enumerate(results, 1):
        print(f'{i}. {row["FCARTICULO"]} - ${row["FNPRECIO"]} - Tienda: {row["FITIENDAID"]}')
    
    return results

def test_axion_search():
    """Test search for Axion products"""
    print('\n🔍 PROBANDO BÚSQUEDA DE AXION')
    print('=' * 50)
    
    bq = BigQueryClient()
    query = """
    SELECT FCARTICULO, FNPRECIO, FITIENDAID
    FROM `neto-cloud.agente_rebeca.tiendas_articulos_precio`
    WHERE UPPER(FCARTICULO) LIKE '%AXION%'
    LIMIT 10
    """
    
    results = bq.execute_query(query)
    print(f'📦 Productos Axion encontrados: {len(results)}')
    
    for i, row in enumerate(results, 1):
        print(f'{i}. {row["FCARTICULO"]} - ${row["FNPRECIO"]} - Tienda: {row["FITIENDAID"]}')
    
    return results

def test_general_cleaning_products():
    """Test search for general cleaning products"""
    print('\n🔍 PROBANDO BÚSQUEDA DE PRODUCTOS DE LIMPIEZA')
    print('=' * 50)
    
    bq = BigQueryClient()
    query = """
    SELECT FCARTICULO, FNPRECIO, FITIENDAID
    FROM `neto-cloud.agente_rebeca.tiendas_articulos_precio`
    WHERE UPPER(FCARTICULO) LIKE '%ESPONJA%'
       OR UPPER(FCARTICULO) LIKE '%DETERGENTE%'
       OR UPPER(FCARTICULO) LIKE '%LIMPIADOR%'
    LIMIT 15
    """
    
    results = bq.execute_query(query)
    print(f'📦 Productos de limpieza encontrados: {len(results)}')
    
    for i, row in enumerate(results, 1):
        print(f'{i}. {row["FCARTICULO"]} - ${row["FNPRECIO"]} - Tienda: {row["FITIENDAID"]}')
    
    return results

if __name__ == "__main__":
    try:
        # Test Scotch-Brite search
        scotch_results = test_scotch_brite_search()
        
        # Test Axion search
        axion_results = test_axion_search()
        
        # Test general cleaning products
        cleaning_results = test_general_cleaning_products()
        
        print('\n📊 RESUMEN DE RESULTADOS')
        print('=' * 50)
        print(f'Productos Scotch-Brite encontrados: {len(scotch_results)}')
        print(f'Productos Axion encontrados: {len(axion_results)}')
        print(f'Productos de limpieza encontrados: {len(cleaning_results)}')
        
        if len(scotch_results) == 0 and len(axion_results) == 0:
            print('\n⚠️  PROBLEMA IDENTIFICADO:')
            print('No se encontraron productos Scotch-Brite ni Axion en la base de datos.')
            print('Esto podría indicar:')
            print('1. Los productos no están en la base de datos')
            print('2. Los nombres de productos están escritos de manera diferente')
            print('3. Hay un problema con la consulta SQL')
        else:
            print('\n✅ BÚSQUEDA EXITOSA: Se encontraron productos en la base de datos')
            
    except Exception as e:
        logger.error(f"Error durante las pruebas: {e}")
        print(f'❌ Error durante las pruebas: {e}')