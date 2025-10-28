"""
Generador de tablas HTML para resultados de análisis de productos.
Convierte los datos estructurados en tablas HTML atractivas con CSS moderno.
"""

import json
import re
from typing import List, Dict, Any, Optional
from datetime import datetime

class HTMLTableGenerator:
    """Generador de tablas HTML para análisis de productos."""
    
    def __init__(self):
        """Inicializar el generador con estilos CSS."""
        self.css_styles = """
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            
            body {
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                padding: 20px;
                min-height: 100vh;
            }
            
            .container {
                background: white;
                border-radius: 15px;
                box-shadow: 0 20px 40px rgba(0,0,0,0.1);
                overflow: hidden;
                max-width: 1400px;
                margin: 0 auto;
            }
            
            .header {
                background: linear-gradient(135deg, #2c3e50 0%, #3498db 100%);
                color: white;
                padding: 25px;
                text-align: center;
            }
            
            .header h1 {
                font-size: 28px;
                margin-bottom: 10px;
                font-weight: 600;
            }
            
            .header .subtitle {
                font-size: 16px;
                opacity: 0.9;
                margin-bottom: 5px;
            }
            
            .header .timestamp {
                font-size: 14px;
                opacity: 0.7;
            }
            
            .header-icon {
                font-family: 'Noto Color Emoji', 'Apple Color Emoji', 'Segoe UI Emoji', Arial, sans-serif;
                font-size: 1.2em;
                margin-right: 8px;
                display: inline-block;
                font-weight: bold;
            }
            
            .summary-cards {
                display: flex;
                padding: 20px;
                gap: 15px;
                background: #f8f9fa;
                border-bottom: 1px solid #e9ecef;
            }
            
            .summary-card {
                flex: 1;
                background: white;
                padding: 20px;
                border-radius: 10px;
                text-align: center;
                box-shadow: 0 2px 10px rgba(0,0,0,0.05);
            }
            
            .summary-card .number {
                font-size: 32px;
                font-weight: bold;
                color: #2c3e50;
                margin-bottom: 5px;
            }
            
            .summary-card .label {
                font-size: 14px;
                color: #7f8c8d;
                text-transform: uppercase;
                letter-spacing: 1px;
            }
            
            .summary-card.success .number { color: #27ae60; }
            .summary-card.warning .number { color: #f39c12; }
            .summary-card.error .number { color: #e74c3c; }
            
            .table-container {
                padding: 0;
                overflow-x: auto;
            }
            
            table {
                width: 100%;
                border-collapse: collapse;
                font-size: 14px;
            }
            
            th {
                background: linear-gradient(135deg, #34495e 0%, #2c3e50 100%);
                color: white;
                padding: 15px 12px;
                text-align: left;
                font-weight: 600;
                font-size: 13px;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }
            
            td {
                padding: 15px 12px;
                border-bottom: 1px solid #e9ecef;
                vertical-align: top;
            }
            
            tr:nth-child(even) {
                background-color: #f8f9fa;
            }
            
            tr:hover {
                background-color: #e3f2fd;
                transition: background-color 0.3s ease;
            }
            
            .product-name {
                font-weight: 600;
                color: #2c3e50;
                font-size: 15px;
            }
            
            .price {
                font-weight: bold;
                font-size: 16px;
            }
            
            .price.found { color: #27ae60; }
            .price.not-found { color: #95a5a6; }
            .price.difference-positive { color: #e74c3c; }
            .price.difference-negative { color: #27ae60; }
            
            .status-icon {
                font-size: 14px;
                font-weight: bold;
                padding: 6px;
                border-radius: 50%;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                text-align: center;
                min-width: 28px;
                min-height: 28px;
                width: 28px;
                height: 28px;
                line-height: 1;
                vertical-align: middle;
            }
            
            .status-match {
                color: #27ae60;
                background-color: rgba(39, 174, 96, 0.15);
                border: 2px solid #27ae60;
            }
            
            .status-match::before {
                content: "✓";
                font-size: 18px;
                font-weight: bold;
            }
            
            .status-mismatch {
                color: #e74c3c;
                background-color: rgba(231, 76, 60, 0.15);
                border: 2px solid #e74c3c;
            }
            
            .status-mismatch::before {
                content: "X";
                font-size: 18px;
                font-weight: bold;
            }
            
            .status-unknown {
                color: #f39c12;
                background-color: rgba(243, 156, 18, 0.15);
                border: 2px solid #f39c12;
            }
            
            .status-unknown::before {
                content: "?";
                font-size: 18px;
                font-weight: bold;
            }
            
            .image-link {
                color: #3498db;
                text-decoration: none;
                font-weight: 500;
                padding: 5px 10px;
                border: 1px solid #3498db;
                border-radius: 5px;
                font-size: 12px;
                transition: all 0.3s ease;
            }
            
            .image-link:hover {
                background: #3498db;
                color: white;
            }
            
            .no-data {
                text-align: center;
                padding: 40px;
                color: #7f8c8d;
                font-style: italic;
            }
            
            .footer {
                background: #f8f9fa;
                padding: 15px 25px;
                text-align: center;
                color: #7f8c8d;
                font-size: 12px;
                border-top: 1px solid #e9ecef;
            }
            
            @media (max-width: 768px) {
                .summary-cards {
                    flex-direction: column;
                }
                
                table {
                    font-size: 12px;
                }
                
                th, td {
                    padding: 10px 8px;
                }
            }
        </style>
        """
    
    def generate_analysis_table(self, 
                              products_data: List[Dict],
                              search_results: Dict,
                              store_name: str,
                              image_urls: List[str] = None) -> str:
        """
        Genera una tabla HTML completa con los resultados del análisis.
        
        Args:
            products_data: Lista de productos extraídos del análisis
            search_results: Resultados de búsqueda en BigQuery
            store_name: Nombre de la tienda
            image_urls: URLs de las imágenes analizadas
        
        Returns:
            HTML completo con la tabla de resultados
        """
        
        # Preparar datos para la tabla
        table_data = self._prepare_table_data(products_data, search_results, image_urls)
        
        # Calcular estadísticas
        stats = self._calculate_statistics(table_data)
        
        # Generar HTML
        html = f"""
        <!DOCTYPE html>
        <html lang="es">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Análisis de Productos - {store_name}</title>
            {self.css_styles}
        </head>
        <body>
            <div class="container">
                {self._generate_header(store_name)}
                {self._generate_summary_cards(stats)}
                {self._generate_table(table_data)}
                {self._generate_footer()}
            </div>
        </body>
        </html>
        """
        
        return html
    
    def _prepare_table_data(self, products_data: List[Dict], 
                           search_results: Dict, 
                           image_urls: List[str] = None) -> List[Dict]:
        """Prepara los datos para la tabla combinando análisis y búsqueda."""
        
        table_rows = []
        db_products = search_results.get('products_found', []) if search_results else []
        
        for i, product in enumerate(products_data):
            
            # Determinar si tiene precio en imagen
            has_image_price = product.get('price') is not None
            
            # Determinar si se encontró en BD
            has_db_price = product.get('price_db') and product.get('price_db') != 'No encontrado'
            
            # Preparar fila de datos usando los datos ya procesados
            row = {
                'product_name': product.get('name', 'Producto no identificado'),
                'image_price': product.get('price'),
                'image_price_text': product.get('price_text', 'No detectado'),
                'db_price': None,
                'db_price_text': product.get('price_db', 'No encontrado'),  # Usar precio ya procesado
                'difference': None,
                'difference_text': product.get('price_difference', 'N/A'),  # Usar diferencia ya calculada
                'difference_percentage': None,
                'status': 'not-found',
                'image_url': image_urls[i] if image_urls and i < len(image_urls) else None,
                'db_product_name': None
            }
            
            # Determinar estado según la nueva lógica:
            if has_image_price and has_db_price:
                # Ambos precios disponibles - ENCONTRADOS EN BD
                row['status'] = 'found'
            elif has_image_price and not has_db_price:
                # Solo precio de imagen, no en BD - SOLO EN IMAGEN
                row['status'] = 'image_only'
                # Para productos "SOLO EN IMAGEN", usar el nombre original de la imagen
                # que está en product.get('name') - este es el nombre detectado en la imagen
                row['product_name'] = product.get('name', 'Producto no identificado')
            elif not has_image_price and has_db_price:
                # Solo precio de BD, no en imagen - caso raro, tratar como encontrado
                row['status'] = 'found'
            else:
                # Sin precios - NO DETECTADOS
                row['status'] = 'not_detected'
            
            # Extraer precio numérico de BD si está disponible
            if has_db_price:
                try:
                    # Extraer número del formato "$XX.XX"
                    import re
                    price_match = re.search(r'\$?(\d+\.?\d*)', str(product.get('price_db')))
                    if price_match:
                        row['db_price'] = float(price_match.group(1))
                except (ValueError, AttributeError):
                    pass
            
            # Calcular diferencia si tenemos ambos precios
            if row['image_price'] is not None and row['db_price'] is not None:
                row['difference'] = row['image_price'] - row['db_price']
            else:
                row['difference'] = None
            
            table_rows.append(row)
        
        return table_rows
    
    def _find_db_match(self, product: Dict, db_products: List[Dict]) -> Optional[Dict]:
        """Encuentra la mejor coincidencia en la base de datos."""
        if not db_products:
            return None
        
        product_name = product.get('name', '').lower()
        best_match = None
        best_score = 0
        
        for db_product in db_products:
            db_name = db_product.get('FCARTICULO', '').lower()
            
            # Calcular similitud simple
            common_words = set(product_name.split()) & set(db_name.split())
            score = len(common_words) / max(len(product_name.split()), len(db_name.split()), 1)
            
            if score > best_score and score > 0.3:  # Umbral mínimo de similitud
                best_score = score
                best_match = db_product
        
        return best_match
    
    def _calculate_statistics(self, table_data: List[Dict]) -> Dict:
        """Calcula estadísticas para las tarjetas de resumen."""
        total = len(table_data)
        found = sum(1 for row in table_data if row['status'] == 'found')
        image_only = sum(1 for row in table_data if row['status'] == 'image_only')
        not_detected = sum(1 for row in table_data if row['status'] == 'not_detected')
        
        return {
            'total': total,
            'found': found,
            'image_only': image_only,
            'not_detected': not_detected
        }
    
    def _generate_header(self, store_name: str) -> str:
        """Genera el encabezado de la tabla."""
        timestamp = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        
        return f"""
        <div class="header">
            <h1><span class="header-icon">📋</span> Análisis de Productos</h1>
            <div class="subtitle"><span class="header-icon">🏪</span> {store_name}</div>
            <div class="timestamp"><span class="header-icon">📅</span> {timestamp}</div>
        </div>
        """
    
    def _generate_summary_cards(self, stats: Dict) -> str:
        """Genera las tarjetas de resumen."""
        return f"""
        <div class="summary-cards">
            <div class="summary-card">
                <div class="number">{stats['total']}</div>
                <div class="label">TOTAL PRODUCTOS</div>
            </div>
            <div class="summary-card success">
                <div class="number">{stats['found']}</div>
                <div class="label">ENCONTRADOS EN BD</div>
            </div>
            <div class="summary-card warning">
                <div class="number">{stats['image_only']}</div>
                <div class="label">SOLO EN IMAGEN</div>
            </div>
            <div class="summary-card error">
                <div class="number">{stats['not_detected']}</div>
                <div class="label">NO DETECTADOS</div>
            </div>
        </div>
        """
    
    def _generate_table(self, table_data: List[Dict]) -> str:
        """Genera la tabla principal con los datos."""
        if not table_data:
            return '<div class="no-data">No se encontraron productos para mostrar</div>'
        
        rows_html = ""
        for row in table_data:
            # Formatear precio de imagen
            image_price_class = "price found" if row['image_price'] else "price not-found"
            
            # Formatear precio de BD
            db_price_class = "price found" if row['db_price'] else "price not-found"
            
            # Formatear diferencia
            diff_class = ""
            if row['difference'] is not None:
                diff_class = "price difference-positive" if row['difference'] > 0 else "price difference-negative"
            else:
                diff_class = "price not-found"
            
            # Determinar el estado basado en la diferencia de precios
            status_icon = ""
            status_class = ""
            
            # Verificar si tenemos ambos precios para comparar
            has_image_price = row['image_price'] is not None and row['image_price'] != 0
            has_db_price = row['db_price'] is not None and row['db_price'] != 0
            
            if has_image_price and has_db_price and row['difference'] is not None:
                # Ambos precios disponibles - comparar
                if abs(row['difference']) < 0.01:  # Prácticamente iguales (diferencia menor a 1 centavo)
                    status_icon = ""  # Vacío porque usamos CSS ::before
                    status_class = "status-match"
                else:
                    # Hay diferencia de precios (positiva o negativa) - X roja mejorada
                    status_icon = ""  # Vacío porque usamos CSS ::before
                    status_class = "status-mismatch"
            else:
                # No hay datos suficientes para comparar - ? amarilla
                status_icon = ""  # Vacío porque usamos CSS ::before
                status_class = "status-unknown"

            rows_html += f"""
            <tr>
                <td><div class="product-name">{row['product_name']}</div></td>
                <td><span class="{image_price_class}">{row['image_price_text']}</span></td>
                <td><span class="{db_price_class}">{row['db_price_text']}</span></td>
                <td><span class="{diff_class}">{row['difference_text']}</span></td>
                <td><span class="status-icon {status_class}">{status_icon}</span></td>
            </tr>
            """
        
        return f"""
        <div class="table-container">
            <table>
                <thead>
                    <tr>
                        <th>Producto</th>
                        <th>Precio</th>
                        <th>Precio BD</th>
                        <th>Diferencia</th>
                        <th>Estado</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
        </div>
        """
    
    def _get_status_text(self, status: str) -> str:
        """Convierte el estado a texto legible."""
        status_map = {
            'found': 'Encontrado',
            'partial': 'Parcial',
            'not-found': 'No encontrado'
        }
        return status_map.get(status, status)
    
    def _generate_footer(self) -> str:
        """Genera el pie de página."""
        return """
        <div class="footer">
            🤖 Generado automáticamente por el Agente Analizador de Precios Neto
        </div>
        """