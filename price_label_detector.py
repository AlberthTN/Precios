"""
Detector especializado de etiquetas de precios para validación cruzada
Optimizado para tiendas mexicanas (NETO, Soriana, Walmart, etc.)
"""

import cv2
import numpy as np
import pytesseract
import re
from typing import List, Dict, Tuple, Optional
import base64
from io import BytesIO
from PIL import Image
import requests
import os
from urllib.parse import urlparse

class PriceLabelDetector:
    """
    Detector avanzado de etiquetas de precios en estantes de tiendas mexicanas.
    Utiliza técnicas de visión por computadora y OCR para identificar y extraer
    información de etiquetas de precios con validación cruzada.
    """
    
    def __init__(self):
        # Patrones de precios mexicanos
        self.price_patterns = [
            r'\$\s*(\d{1,4}(?:,\d{3})*(?:\.\d{2})?)',  # $123.45, $1,234.56
            r'(\d{1,4}(?:,\d{3})*(?:\.\d{2})?)\s*pesos?',  # 123.45 pesos
            r'MXN\s*(\d{1,4}(?:,\d{3})*(?:\.\d{2})?)',  # MXN 123.45
            r'(\d{1,4}(?:\.\d{2})?)\s*$',  # 123.45 al final
        ]
        
        # Palabras clave para identificar etiquetas de precios
        self.price_keywords = [
            'precio', 'price', 'costo', 'valor', 'pesos', 'mxn',
            'oferta', 'descuento', 'promocion', 'especial'
        ]
        
        # Configuración de OCR optimizada para español mexicano
        self.ocr_config = '--oem 3 --psm 6 -l spa'
        # Seguridad: credencial Slack y límite de tamaño de imagen
        self.slack_token = os.getenv("SLACK_BOT_TOKEN")
        self.max_image_bytes = int(os.getenv("MAX_IMAGE_BYTES", "10485760"))
        
    async def detect_price_labels(self, image_url: str) -> List[Dict]:
        """
        Detecta y extrae información de etiquetas de precios en la imagen.
        
        Args:
            image_url: URL de la imagen a analizar
            
        Returns:
            Lista de diccionarios con información de etiquetas detectadas
        """
        try:
            # Descargar y procesar imagen
            image = await self._download_image(image_url)
            if image is None:
                return []
            
            # Preprocesar imagen para mejor detección
            processed_image = self._preprocess_image(image)
            
            # Detectar regiones candidatas a etiquetas
            label_regions = self._detect_label_regions(processed_image)
            
            # Extraer texto de cada región
            detected_labels = []
            for i, region in enumerate(label_regions):
                label_info = await self._extract_label_info(region, i)
                if label_info:
                    detected_labels.append(label_info)
            
            # Validar y filtrar etiquetas
            validated_labels = self._validate_labels(detected_labels)
            
            print(f"✅ Detectadas {len(validated_labels)} etiquetas de precios válidas")
            return validated_labels
            
        except Exception as e:
            print(f"❌ Error detectando etiquetas de precios: {e}")
            return []
    
    def _is_allowed_slack_url(self, url: str) -> bool:
        try:
            p = urlparse(url)
            return p.scheme == "https" and (p.netloc == "files.slack.com" or p.netloc.endswith(".slack.com"))
        except Exception:
            return False

    async def _download_image(self, image_url: str) -> Optional[np.ndarray]:
        """Descarga imagen desde URL y la convierte a formato OpenCV con validaciones de seguridad."""
        try:
            if image_url.startswith('data:image'):
                # Imagen en base64
                header, data = image_url.split(',', 1)
                image_data = base64.b64decode(data)
                image = Image.open(BytesIO(image_data))
            else:
                # Validar dominio permitido (Slack) y descargar con token si disponible
                if not self._is_allowed_slack_url(image_url):
                    print("❌ URL de imagen no permitida")
                    return None
                headers = {"Authorization": f"Bearer {self.slack_token}"} if self.slack_token else {}
                r = requests.get(image_url, headers=headers, timeout=(5, 15), allow_redirects=False, stream=True)
                if r.status_code != 200:
                    print(f"❌ Descarga fallida: {r.status_code}")
                    return None
                cl = r.headers.get("Content-Length")
                if cl and int(cl) > self.max_image_bytes:
                    print(f"❌ Imagen demasiado grande: {cl} bytes")
                    return None
                buf = bytearray()
                for chunk in r.iter_content(8192):
                    buf.extend(chunk)
                    if len(buf) > self.max_image_bytes:
                        print("❌ Imagen sobrepasa límite de tamaño")
                        return None
                image = Image.open(BytesIO(bytes(buf)))
            
            # Convertir a formato OpenCV
            opencv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            return opencv_image
            
        except Exception as e:
            print(f"❌ Error descargando imagen: {e}")
            return None
    
    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """Preprocesa imagen para mejorar detección de etiquetas."""
        # Convertir a escala de grises
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Aplicar filtro bilateral para reducir ruido manteniendo bordes
        filtered = cv2.bilateralFilter(gray, 9, 75, 75)
        
        # Mejorar contraste usando CLAHE
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(filtered)
        
        return enhanced
    
    def _detect_label_regions(self, image: np.ndarray) -> List[np.ndarray]:
        """Detecta regiones candidatas a ser etiquetas de precios."""
        # Detectar bordes
        edges = cv2.Canny(image, 50, 150, apertureSize=3)
        
        # Encontrar contornos
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Filtrar contornos por tamaño y forma (típico de etiquetas)
        label_regions = []
        height, width = image.shape
        
        for contour in contours:
            # Calcular área y perímetro
            area = cv2.contourArea(contour)
            if area < 500 or area > width * height * 0.3:  # Filtrar por tamaño
                continue
            
            # Obtener rectángulo delimitador
            x, y, w, h = cv2.boundingRect(contour)
            
            # Filtrar por proporción (etiquetas suelen ser rectangulares)
            aspect_ratio = w / h
            if aspect_ratio < 0.5 or aspect_ratio > 8:
                continue
            
            # Extraer región de interés
            roi = image[y:y+h, x:x+w]
            label_regions.append({
                'image': roi,
                'bbox': (x, y, w, h),
                'area': area
            })
        
        # Ordenar por área (etiquetas más grandes primero)
        label_regions.sort(key=lambda x: x['area'], reverse=True)
        
        return label_regions[:20]  # Limitar a 20 regiones más prometedoras
    
    async def _extract_label_info(self, region: Dict, region_id: int) -> Optional[Dict]:
        """Extrae información de texto de una región de etiqueta."""
        try:
            roi_image = region['image']
            bbox = region['bbox']
            
            # Aplicar OCR
            text = pytesseract.image_to_string(roi_image, config=self.ocr_config)
            text_clean = text.strip().lower()
            
            if len(text_clean) < 3:  # Muy poco texto
                return None
            
            # Buscar precios en el texto
            prices = self._extract_prices(text)
            
            # Buscar palabras clave relacionadas con precios
            has_price_keywords = any(keyword in text_clean for keyword in self.price_keywords)
            
            if not prices and not has_price_keywords:
                return None
            
            return {
                'id': f"label_{region_id}",
                'text': text.strip(),
                'text_clean': text_clean,
                'prices': prices,
                'bbox': bbox,
                'area': region['area'],
                'has_price_keywords': has_price_keywords,
                'confidence': self._calculate_confidence(text, prices, has_price_keywords)
            }
            
        except Exception as e:
            print(f"❌ Error extrayendo texto de región {region_id}: {e}")
            return None
    
    def _extract_prices(self, text: str) -> List[float]:
        """Extrae precios del texto usando patrones regex."""
        prices = []
        
        for pattern in self.price_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    # Limpiar y convertir a float
                    price_str = match.replace(',', '').replace('$', '').strip()
                    price = float(price_str)
                    
                    # Validar rango de precios razonable (0.50 a 10,000 pesos)
                    if 0.5 <= price <= 10000:
                        prices.append(price)
                except ValueError:
                    continue
        
        return list(set(prices))  # Eliminar duplicados
    
    def _calculate_confidence(self, text: str, prices: List[float], has_keywords: bool) -> float:
        """Calcula nivel de confianza de que sea una etiqueta de precio válida."""
        confidence = 0.0
        
        # Puntuación base por tener precios
        if prices:
            confidence += 0.4
            # Bonus por múltiples precios (ofertas, comparaciones)
            if len(prices) > 1:
                confidence += 0.1
        
        # Puntuación por palabras clave
        if has_keywords:
            confidence += 0.3
        
        # Puntuación por longitud de texto (etiquetas suelen tener info específica)
        text_length = len(text.strip())
        if 10 <= text_length <= 100:
            confidence += 0.2
        elif text_length > 100:
            confidence += 0.1
        
        # Penalización por texto muy corto o muy largo
        if text_length < 5:
            confidence -= 0.2
        elif text_length > 200:
            confidence -= 0.1
        
        return min(confidence, 1.0)
    
    def _validate_labels(self, labels: List[Dict]) -> List[Dict]:
        """Valida y filtra etiquetas basándose en criterios de calidad."""
        validated = []
        
        for label in labels:
            # Filtrar por confianza mínima
            if label['confidence'] < 0.3:
                continue
            
            # Debe tener al menos precios o palabras clave relevantes
            if not label['prices'] and not label['has_price_keywords']:
                continue
            
            # Agregar información adicional
            label['price_count'] = len(label['prices'])
            label['main_price'] = label['prices'][0] if label['prices'] else None
            label['price_range'] = {
                'min': min(label['prices']) if label['prices'] else None,
                'max': max(label['prices']) if label['prices'] else None
            }
            
            validated.append(label)
        
        # Ordenar por confianza
        validated.sort(key=lambda x: x['confidence'], reverse=True)
        
        return validated

    async def cross_validate_with_products(self, labels: List[Dict], products: List[Dict]) -> Dict:
        """
        Realiza validación cruzada entre etiquetas detectadas y productos analizados.
        
        Args:
            labels: Lista de etiquetas de precios detectadas
            products: Lista de productos analizados por los modelos de visión
            
        Returns:
            Diccionario con resultados de validación cruzada
        """
        validation_results = {
            'total_labels': len(labels),
            'total_products': len(products),
            'matches': [],
            'discrepancies': [],
            'unmatched_labels': [],
            'unmatched_products': [],
            'confidence_score': 0.0
        }
        
        try:
            # Intentar emparejar etiquetas con productos
            for product in products:
                product_price = self._extract_product_price(product)
                if not product_price:
                    validation_results['unmatched_products'].append(product)
                    continue
                
                # Buscar etiqueta correspondiente
                best_match = None
                best_score = 0
                
                for label in labels:
                    if not label['prices']:
                        continue
                    
                    # Calcular similitud de precios
                    for label_price in label['prices']:
                        similarity = self._calculate_price_similarity(product_price, label_price)
                        if similarity > best_score:
                            best_score = similarity
                            best_match = label
                
                if best_match and best_score > 0.8:  # 80% de similitud mínima
                    validation_results['matches'].append({
                        'product': product,
                        'label': best_match,
                        'similarity_score': best_score,
                        'price_difference': abs(product_price - best_match['main_price'])
                    })
                elif best_match:
                    validation_results['discrepancies'].append({
                        'product': product,
                        'label': best_match,
                        'similarity_score': best_score,
                        'price_difference': abs(product_price - best_match['main_price'])
                    })
                else:
                    validation_results['unmatched_products'].append(product)
            
            # Identificar etiquetas sin productos correspondientes
            matched_label_ids = set()
            for match in validation_results['matches'] + validation_results['discrepancies']:
                matched_label_ids.add(match['label']['id'])
            
            validation_results['unmatched_labels'] = [
                label for label in labels 
                if label['id'] not in matched_label_ids
            ]
            
            # Calcular puntuación de confianza general
            total_items = len(products) + len(labels)
            if total_items > 0:
                successful_matches = len(validation_results['matches'])
                validation_results['confidence_score'] = successful_matches / total_items
            
            print(f"✅ Validación cruzada completada: {len(validation_results['matches'])} coincidencias, {len(validation_results['discrepancies'])} discrepancias")
            
        except Exception as e:
            print(f"❌ Error en validación cruzada: {e}")
        
        return validation_results
    
    def _extract_product_price(self, product: Dict) -> Optional[float]:
        """Extrae precio de un producto analizado."""
        # Buscar precio en diferentes campos posibles
        price_fields = ['price', 'precio', 'cost', 'costo', 'value', 'valor']
        
        for field in price_fields:
            if field in product and product[field]:
                try:
                    price_str = str(product[field]).replace('$', '').replace(',', '').strip()
                    return float(price_str)
                except (ValueError, TypeError):
                    continue
        
        return None
    
    def _calculate_price_similarity(self, price1: float, price2: float) -> float:
        """Calcula similitud entre dos precios (0-1)."""
        if price1 == 0 or price2 == 0:
            return 0.0
        
        difference = abs(price1 - price2)
        max_price = max(price1, price2)
        
        # Similitud basada en porcentaje de diferencia
        similarity = 1.0 - (difference / max_price)
        return max(0.0, similarity)