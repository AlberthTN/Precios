#!/usr/bin/env python3
"""
Script para probar la conexión a BigQuery y verificar credenciales.
"""
import os
import json
import sys
sys.path.append('.')

def check_credentials():
    """Verificar credenciales de BigQuery."""
    print('🔍 VERIFICANDO CREDENCIALES DE BIGQUERY')
    print('=' * 50)
    
    # Verificar variable de entorno JSON
    credentials_json = os.getenv('GOOGLE_APPLICATION_CREDENTIALS_JSON')
    if credentials_json:
        print('✅ Variable GOOGLE_APPLICATION_CREDENTIALS_JSON encontrada')
        try:
            credentials_info = json.loads(credentials_json)
            project_id = credentials_info.get('project_id', 'N/A')
            client_email = credentials_info.get('client_email', 'N/A')
            print(f'📋 Proyecto: {project_id}')
            print(f'📧 Email: {client_email}')
            return True
        except Exception as e:
            print(f'❌ Error parseando credenciales: {e}')
            return False
    else:
        print('❌ Variable GOOGLE_APPLICATION_CREDENTIALS_JSON no encontrada')
    
    # Verificar archivo de credenciales
    credentials_file = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    if credentials_file:
        print(f'✅ Archivo de credenciales: {credentials_file}')
        if os.path.exists(credentials_file):
            print('✅ Archivo existe')
            return True
        else:
            print('❌ Archivo no existe')
    else:
        print('❌ Variable GOOGLE_APPLICATION_CREDENTIALS no encontrada')
    
    return False

def test_bigquery_connection():
    """Probar conexión a BigQuery."""
    try:
        from bigquery_client import BigQueryClient
        
        print('\n🔗 PROBANDO CONEXIÓN A BIGQUERY')
        print('=' * 50)
        
        # Inicializar cliente
        bq_client = BigQueryClient()
        print('✅ Cliente BigQuery inicializado correctamente')
        
        # Probar consulta simple
        query = """
        SELECT COUNT(*) as total_productos
        FROM `neto-cloud.agente_rebeca.tiendas_articulos_precio`
        LIMIT 1
        """
        
        print('📊 Ejecutando consulta de prueba...')
        results = bq_client.execute_query(query)
        
        if results:
            total = results[0].get('total_productos', 0)
            print(f'✅ Consulta exitosa! Total de productos: {total}')
            return True
        else:
            print('❌ No se obtuvieron resultados')
            return False
            
    except Exception as e:
        print(f'❌ Error en conexión BigQuery: {e}')
        return False

def test_product_search():
    """Probar búsqueda de productos específicos."""
    try:
        from bigquery_client import BigQueryClient
        
        print('\n🔍 PROBANDO BÚSQUEDA DE PRODUCTOS')
        print('=' * 50)
        
        bq_client = BigQueryClient()
        
        # Buscar productos comunes
        query = """
        SELECT FCARTICULO, FNPRECIO, FITIENDAID
        FROM `neto-cloud.agente_rebeca.tiendas_articulos_precio`
        WHERE UPPER(FCARTICULO) LIKE '%TRAPO%' 
           OR UPPER(FCARTICULO) LIKE '%SCOTCH%'
           OR UPPER(FCARTICULO) LIKE '%PAPEL%'
        LIMIT 10
        """
        
        results = bq_client.execute_query(query)
        print(f'📦 Productos encontrados: {len(results)}')
        
        for i, product in enumerate(results):
            nombre = product.get('FCARTICULO', 'N/A')
            precio = product.get('FNPRECIO', 0)
            tienda = product.get('FITIENDAID', 'N/A')
            print(f'{i+1}. {nombre} - ${precio} - Tienda: {tienda}')
            
        return len(results) > 0
        
    except Exception as e:
        print(f'❌ Error en búsqueda: {e}')
        return False

if __name__ == "__main__":
    print('🚀 INICIANDO PRUEBAS DE BIGQUERY')
    print('=' * 60)
    
    # Verificar credenciales
    has_credentials = check_credentials()
    
    if has_credentials:
        # Probar conexión
        connection_ok = test_bigquery_connection()
        
        if connection_ok:
            # Probar búsqueda
            search_ok = test_product_search()
            
            if search_ok:
                print('\n✅ TODAS LAS PRUEBAS EXITOSAS')
            else:
                print('\n⚠️ CONEXIÓN OK PERO NO HAY PRODUCTOS')
        else:
            print('\n❌ FALLO EN CONEXIÓN')
    else:
        print('\n❌ NO HAY CREDENCIALES VÁLIDAS')