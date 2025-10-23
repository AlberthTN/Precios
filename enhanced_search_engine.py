"""
Motor de búsqueda mejorado para productos con normalización, fuzzy matching y sinónimos.
Diseñado específicamente para resolver problemas de coincidencias en bases de datos de productos.
"""

import re
import unicodedata
from typing import List, Dict, Any, Tuple, Optional
from difflib import SequenceMatcher
import logging

logger = logging.getLogger(__name__)

class EnhancedSearchEngine:
    """Motor de búsqueda inteligente con normalización y fuzzy matching."""
    
    def __init__(self):
        """Inicializar el motor de búsqueda con diccionarios de sinónimos."""
        
        # Diccionario de sinónimos y variaciones comunes
        self.synonyms = {
            # Productos de limpieza
            "TRAPO": ["PAÑO", "TOALLA", "FRANELA", "BAYETA", "MICROFIBRA"],
            "DETERGENTE": ["JABON", "LIMPIADOR", "DESENGRASANTE", "LAVAVAJILLAS"],
            "ESPONJA": ["FIBRA", "ESTROPAJO", "SCRUB"],
            "BOLSA": ["BOLSAS", "SACO", "SACOS"],
            "BASURA": ["RESIDUOS", "DESPERDICIOS", "DESECHOS"],
            
            # Marcas comunes y variaciones
            "SCOTCH-BRITE": ["SCOTCHBRITE", "SCOTCH BRITE", "3M"],
            "LALA": ["LA LA"],
            "JUMBO": ["JUMBO"],
            
            # Categorías
            "LIMPIEZA": ["ASEO", "HIGIENE", "CLEANING"],
            "COCINA": ["KITCHEN", "HOGAR"],
            
            # Presentaciones
            "PEQUEÑA": ["CHICA", "SMALL", "PEQ"],
            "GRANDE": ["BIG", "LARGE", "GDE"],
            "LITRO": ["LT", "L", "LITER"],
            "PIEZAS": ["PZS", "PCS", "UNIDADES", "UDS"],
            
            # Palabras comunes
            "LIQUIDO": ["LIQ", "LIQUID"],
            "AROMA": ["FRAGANCIA", "OLOR", "SCENT"],
            "LIMON": ["LEMON", "CITRICO"],
        }
        
        # Palabras que se pueden omitir en la búsqueda
        self.stop_words = {
            "DE", "DEL", "LA", "EL", "LOS", "LAS", "CON", "SIN", "PARA", "POR",
            "EN", "UN", "UNA", "UNOS", "UNAS", "Y", "O", "PERO", "COMO",
            "EXTRA", "SUPER", "MEGA", "ULTRA", "PREMIUM", "ESPECIAL"
        }
        
        # Patrones de limpieza
        self.cleaning_patterns = [
            r'\b\d+\s*(ML|L|LT|LITROS?|MILILITROS?)\b',  # Volúmenes
            r'\b\d+\s*(G|GR|GRAMOS?|KG|KILOS?)\b',       # Pesos
            r'\b\d+\s*(PZS?|PIEZAS?|UDS?|UNIDADES?)\b',  # Cantidades
            r'\$\d+\.?\d*',                               # Precios
            r'\b\d+\s*X\s*\d+\b',                        # Dimensiones
        ]
    
    def normalize_text(self, text: str) -> str:
        """
        Normalizar texto eliminando acentos, caracteres especiales y estandarizando formato.
        
        Args:
            text: Texto a normalizar
            
        Returns:
            str: Texto normalizado
        """
        if not text:
            return ""
        
        # Convertir a mayúsculas
        text = text.upper().strip()
        
        # Eliminar acentos y caracteres especiales
        text = unicodedata.normalize('NFD', text)
        text = ''.join(char for char in text if unicodedata.category(char) != 'Mn')
        
        # Limpiar caracteres especiales pero mantener espacios y guiones
        text = re.sub(r'[^\w\s\-]', ' ', text)
        
        # Normalizar espacios múltiples
        text = re.sub(r'\s+', ' ', text)
        
        # Eliminar patrones de medidas y precios que pueden causar ruido
        for pattern in self.cleaning_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        return text.strip()
    
    def extract_key_terms(self, text: str) -> List[str]:
        """
        Extraer términos clave del texto eliminando stop words y palabras irrelevantes.
        
        Args:
            text: Texto normalizado
            
        Returns:
            List[str]: Lista de términos clave
        """
        words = text.split()
        
        # Filtrar stop words y palabras muy cortas
        key_terms = []
        for word in words:
            if len(word) >= 2 and word not in self.stop_words:
                key_terms.append(word)
        
        return key_terms
    
    def expand_with_synonyms(self, terms: List[str]) -> List[str]:
        """
        Expandir lista de términos con sinónimos y variaciones.
        
        Args:
            terms: Lista de términos originales
            
        Returns:
            List[str]: Lista expandida con sinónimos
        """
        expanded_terms = set(terms)  # Usar set para evitar duplicados
        
        for term in terms:
            if term in self.synonyms:
                expanded_terms.update(self.synonyms[term])
        
        return list(expanded_terms)
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calcular similitud entre dos textos usando SequenceMatcher.
        
        Args:
            text1: Primer texto
            text2: Segundo texto
            
        Returns:
            float: Puntuación de similitud (0.0 a 1.0)
        """
        return SequenceMatcher(None, text1, text2).ratio()
    
    def generate_search_queries(self, product_name: str, store_id: Optional[int] = None, 
                              price: Optional[float] = None) -> List[Dict[str, Any]]:
        """
        Generar múltiples consultas de búsqueda con diferentes estrategias.
        
        Args:
            product_name: Nombre del producto detectado
            store_id: ID de la tienda (opcional)
            price: Precio detectado (opcional)
            
        Returns:
            List[Dict]: Lista de consultas con metadatos
        """
        queries = []
        
        # Normalizar el nombre del producto
        normalized_name = self.normalize_text(product_name)
        key_terms = self.extract_key_terms(normalized_name)
        expanded_terms = self.expand_with_synonyms(key_terms)
        
        logger.info(f"🔍 Producto: '{product_name}'")
        logger.info(f"   Normalizado: '{normalized_name}'")
        logger.info(f"   Términos clave: {key_terms}")
        logger.info(f"   Términos expandidos: {expanded_terms}")
        
        # Base de la consulta
        base_select = """
            SELECT FCARTICULO as Nombre_Sku, FCTIENDA as Articulo_BAE, 
                   FNPRECIO as Precio_Neto, FITIENDAID, FNPRECIO, 
                   'neto_tiendas' as tabla_origen
            FROM `neto-cloud.agente_rebeca.tiendas_articulos_precio`
        """
        
        # Condición de tienda si está disponible
        store_condition = f"FITIENDAID = {store_id}" if store_id else "1=1"
        
        # Condición de precio si está disponible (±40% tolerancia)
        price_condition = "1=1"
        if price:
            min_price = price * 0.6
            max_price = price * 1.4
            price_condition = f"FNPRECIO BETWEEN {min_price} AND {max_price}"
        
        # ESTRATEGIA 1: Búsqueda exacta con nombre completo normalizado
        if len(key_terms) >= 2:
            exact_term = " ".join(key_terms[:3])  # Usar máximo 3 términos
            queries.append({
                "strategy": "EXACTA_NORMALIZADA",
                "priority": 1,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND UPPER(REPLACE(REPLACE(FCARTICULO, 'Á', 'A'), 'É', 'E')) LIKE '%{exact_term}%'
                    AND {price_condition}
                    ORDER BY FNPRECIO ASC
                    LIMIT 10
                """,
                "expected_results": 5,
                "terms_used": [exact_term]
            })
        
        # ESTRATEGIA 2: Búsqueda por términos individuales (AND)
        if len(key_terms) >= 2:
            and_conditions = []
            for term in key_terms[:3]:  # Máximo 3 términos para evitar consultas muy restrictivas
                and_conditions.append(f"UPPER(FCARTICULO) LIKE '%{term}%'")
            
            and_condition = " AND ".join(and_conditions)
            queries.append({
                "strategy": "TERMINOS_AND",
                "priority": 2,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND ({and_condition})
                    AND {price_condition}
                    ORDER BY FNPRECIO ASC
                    LIMIT 15
                """,
                "expected_results": 3,
                "terms_used": key_terms[:3]
            })
        
        # ESTRATEGIA 3: Búsqueda por términos individuales (OR)
        if key_terms:
            or_conditions = []
            for term in key_terms:
                or_conditions.append(f"UPPER(FCARTICULO) LIKE '%{term}%'")
            
            or_condition = " OR ".join(or_conditions)
            queries.append({
                "strategy": "TERMINOS_OR",
                "priority": 3,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND ({or_condition})
                    AND {price_condition}
                    ORDER BY FNPRECIO ASC
                    LIMIT 20
                """,
                "expected_results": 1,
                "terms_used": key_terms
            })
        
        # ESTRATEGIA 4: Búsqueda con sinónimos
        if expanded_terms:
            synonym_conditions = []
            for term in expanded_terms[:8]:  # Limitar para evitar consultas muy largas
                synonym_conditions.append(f"UPPER(FCARTICULO) LIKE '%{term}%'")
            
            synonym_condition = " OR ".join(synonym_conditions)
            queries.append({
                "strategy": "SINONIMOS",
                "priority": 4,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND ({synonym_condition})
                    ORDER BY FNPRECIO ASC
                    LIMIT 25
                """,
                "expected_results": 1,
                "terms_used": expanded_terms[:8]
            })
        
        # ESTRATEGIA 5: Búsqueda solo por precio (si está disponible)
        if price:
            queries.append({
                "strategy": "SOLO_PRECIO",
                "priority": 5,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND {price_condition}
                    ORDER BY ABS(FNPRECIO - {price}) ASC
                    LIMIT 30
                """,
                "expected_results": 1,
                "terms_used": [f"precio_{price}"]
            })
        
        # ESTRATEGIA 6: Búsqueda muy amplia (solo tienda)
        if store_id:
            queries.append({
                "strategy": "AMPLIA_TIENDA",
                "priority": 6,
                "query": f"""
                    {base_select}
                    WHERE FITIENDAID = {store_id}
                    ORDER BY FNPRECIO ASC
                    LIMIT 50
                """,
                "expected_results": 1,
                "terms_used": ["tienda_completa"]
            })
        
        logger.info(f"✅ Generadas {len(queries)} estrategias de búsqueda")
        return queries
    
    def rank_results(self, results: List[Dict], original_product: str, 
                    detected_price: Optional[float] = None) -> List[Tuple[Dict, float]]:
        """
        Clasificar resultados por relevancia usando múltiples criterios.
        
        Args:
            results: Lista de resultados de BigQuery
            original_product: Nombre original del producto
            detected_price: Precio detectado (opcional)
            
        Returns:
            List[Tuple]: Lista de (resultado, puntuación) ordenada por relevancia
        """
        if not results:
            return []
        
        normalized_original = self.normalize_text(original_product)
        original_terms = set(self.extract_key_terms(normalized_original))
        
        scored_results = []
        
        for result in results:
            product_name = result.get('Nombre_Sku', '')
            product_price = result.get('Precio_Neto', 0)
            
            # Normalizar nombre del producto en BD
            normalized_product = self.normalize_text(product_name)
            product_terms = set(self.extract_key_terms(normalized_product))
            
            # Calcular puntuaciones
            scores = {
                'text_similarity': self.calculate_similarity(normalized_original, normalized_product),
                'term_overlap': len(original_terms.intersection(product_terms)) / max(len(original_terms), 1),
                'price_similarity': 0.0,
                'length_penalty': 1.0 - abs(len(normalized_original) - len(normalized_product)) / max(len(normalized_original), len(normalized_product), 1)
            }
            
            # Puntuación por precio si está disponible
            if detected_price and product_price:
                try:
                    price_diff = abs(float(product_price) - detected_price) / detected_price
                    scores['price_similarity'] = max(0, 1.0 - price_diff)
                except (ValueError, ZeroDivisionError):
                    scores['price_similarity'] = 0.0
            
            # Calcular puntuación final ponderada
            final_score = (
                scores['text_similarity'] * 0.4 +
                scores['term_overlap'] * 0.3 +
                scores['price_similarity'] * 0.2 +
                scores['length_penalty'] * 0.1
            )
            
            scored_results.append((result, final_score, scores))
        
        # Ordenar por puntuación descendente
        scored_results.sort(key=lambda x: x[1], reverse=True)
        
        return [(result, score) for result, score, _ in scored_results]

def test_enhanced_search():
    """Función de prueba para el motor de búsqueda mejorado."""
    engine = EnhancedSearchEngine()
    
    # Productos de prueba del ejemplo del usuario
    test_products = [
        "TRAPO DE COCINA",
        "SCOTCH-BRITE",
        "JUMBO ESPONJAS DE METAL",
        "DETERGENTE LIQUIDO LAVATRASTES",
        "DETERGENTE LIQUIDO LAVATRASTES AROMA LIMON",
        "AXION",
        "BOLSAS BASURA"
    ]
    
    print("🧪 PROBANDO MOTOR DE BÚSQUEDA MEJORADO")
    print("=" * 60)
    
    for product in test_products:
        print(f"\n🔍 Producto: {product}")
        queries = engine.generate_search_queries(product, store_id=100, price=25.0)
        
        print(f"   Estrategias generadas: {len(queries)}")
        for i, query_info in enumerate(queries[:3], 1):  # Mostrar solo las primeras 3
            print(f"   {i}. {query_info['strategy']}: {len(query_info['terms_used'])} términos")

if __name__ == "__main__":
    test_enhanced_search()