"""
BigQuery client for storing product analysis results.
"""
import os
import uuid
import json
import tempfile
from datetime import datetime
from typing import Dict, Any, Optional
from google.cloud import bigquery
from google.oauth2 import service_account
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BigQueryClient:
    """Client for interacting with BigQuery to store product analysis results."""
    
    def __init__(self):
        """Initialize BigQuery client with credentials from environment."""
        self.project_id = "neto-cloud"
        self.dataset_id = "agente_precios"
        self.table_id = "productos_precios"
        self.table_ref = f"{self.project_id}.{self.dataset_id}.{self.table_id}"
        
        try:
            # Check if we have credentials JSON in environment variable (from Portainer)
            credentials_json = os.getenv('GOOGLE_APPLICATION_CREDENTIALS_JSON')
            
            if credentials_json:
                # Parse JSON credentials from environment variable
                logger.info("Using credentials from GOOGLE_APPLICATION_CREDENTIALS_JSON environment variable")
                credentials_info = json.loads(credentials_json)
                credentials = service_account.Credentials.from_service_account_info(credentials_info)
                self.client = bigquery.Client(project=self.project_id, credentials=credentials)
            else:
                # Fallback to default credentials (for local development)
                logger.info("Using default credentials (local development)")
                self.client = bigquery.Client(project=self.project_id)
                
            logger.info(f"BigQuery client initialized for project: {self.project_id}")
        except Exception as e:
            logger.error(f"Error initializing BigQuery client: {e}")
            raise
    
    def insert_product_analysis(self, 
                              nombre: str,
                              precio_observado: str,
                              url_foto: str,
                              categoria: Optional[str] = None,
                              presentacion: Optional[str] = None,
                              observaciones: Optional[str] = None,
                              competencia: Optional[str] = None,
                              usuario: Optional[str] = None) -> bool:
        """
        Insert product analysis results into BigQuery table.
        
        Args:
            nombre: Product name
            precio_observado: Observed price
            url_foto: URL of the analyzed image
            categoria: Product category (optional)
            presentacion: Product presentation (optional)
            observaciones: Additional observations (optional)
            competencia: Competition info (optional)
            usuario: User who performed the analysis (optional)
            
        Returns:
            bool: True if insertion was successful, False otherwise
        """
        try:
            # Generate unique ID
            id_producto = str(uuid.uuid4())
            
            # Get current timestamp
            fecha_reporte = datetime.utcnow().isoformat()
            
            # Prepare row data - usando solo los campos que existen en la tabla
            row_data = {
                "id_producto": id_producto,
                "nombre": nombre,
                "precio_observado": precio_observado,
                "fecha_reporte": fecha_reporte,
                "url_foto": url_foto,  # Cambiado de urlfoto a url_foto
                "categoria": categoria or "GENERAL",
                "presentacion": presentacion or "N/A",
                "observaciones": observaciones or f"Análisis automático",
                "competencia": competencia or "NETO",
                "estatus": "pendiente",
                "usuario": usuario or "sistema"
            }
            
            # Insert row into BigQuery
            table = self.client.get_table(self.table_ref)
            errors = self.client.insert_rows_json(table, [row_data])
            
            if errors:
                logger.error(f"Error inserting data into BigQuery: {errors}")
                return False
            else:
                logger.info(f"Successfully inserted product analysis: {id_producto}")
                logger.info(f"Product: {nombre}, Price: {precio_observado}")
                return True
                
        except Exception as e:
            logger.error(f"Exception occurred while inserting data: {e}")
            return False
    
    def execute_query(self, query: str) -> list:
        """
        Execute a BigQuery SQL query and return results.
        
        Args:
            query: SQL query string to execute
            
        Returns:
            list: Query results as list of dictionaries
        """
        try:
            logger.info(f"Executing BigQuery query: {query[:200]}...")
            
            # 🖨️ IMPRIMIR QUERY COMPLETA
            print(f"\n🔍 EJECUTANDO QUERY BIGQUERY:")
            print("-" * 50)
            print(query)
            print("-" * 50)
            
            # Execute the query
            query_job = self.client.query(query)
            results = query_job.result()
            
            # Convert results to list of dictionaries
            rows = []
            for row in results:
                row_dict = {}
                for key, value in row.items():
                    row_dict[key] = value
                rows.append(row_dict)
            
            # 🖨️ IMPRIMIR RESULTADOS CRUDOS
            print(f"\n📊 RESULTADOS CRUDOS DE BIGQUERY:")
            print(f"📦 Total filas: {len(rows)}")
            if rows:
                print(f"🏷️ Campos disponibles: {list(rows[0].keys())}")
                print(f"📋 Primer resultado:")
                for key, value in rows[0].items():
                    print(f"   {key}: {value}")
            print("-" * 50 + "\n")
            
            logger.info(f"Query executed successfully. Returned {len(rows)} rows")
            return rows
            
        except Exception as e:
            logger.error(f"Error executing BigQuery query: {e}")
            print(f"❌ ERROR EN BIGQUERY: {e}")
            return []

    def test_connection(self) -> bool:
        """
        Test BigQuery connection and table access.
        
        Returns:
            bool: True if connection is successful, False otherwise
        """
        try:
            # Try to get table info
            table = self.client.get_table(self.table_ref)
            logger.info(f"Successfully connected to table: {self.table_ref}")
            logger.info(f"Table schema: {[field.name for field in table.schema]}")
            return True
        except Exception as e:
            logger.error(f"Error testing BigQuery connection: {e}")
            return False

# Example usage and testing
if __name__ == "__main__":
    # Test the BigQuery client
    bq_client = BigQueryClient()
    
    # Test connection
    if bq_client.test_connection():
        print("BigQuery connection test successful!")
        
        # Test data insertion
        success = bq_client.insert_product_analysis(
            nombre="Test Product",
            precio_observado="$25.00",
            url_foto="https://example.com/test.jpg",
            categoria="Test Category",
            observaciones="Test observation"
        )
        
        if success:
            print("Test data insertion successful!")
        else:
            print("Test data insertion failed!")
    else:
        print("BigQuery connection test failed!")