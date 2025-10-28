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
        
        # Diccionario de sinónimos y variaciones comunes (EXPANDIDO)
        self.synonyms = {
            # Productos de limpieza
            "TRAPO": ["PAÑO", "TOALLA", "FRANELA", "BAYETA", "MICROFIBRA", "TELA", "CLOTH"],
            "DETERGENTE": ["JABON", "LIMPIADOR", "DESENGRASANTE", "LAVAVAJILLAS", "SOAP", "CLEANER"],
            "ESPONJA": ["FIBRA", "ESTROPAJO", "SCRUB", "SPONGE", "ABRASIVO"],
            "BOLSA": ["BOLSAS", "SACO", "SACOS", "BAG", "BAGS"],
            "BASURA": ["RESIDUOS", "DESPERDICIOS", "DESECHOS", "TRASH", "GARBAGE"],
            
            # Marcas comunes y variaciones
            "SCOTCH-BRITE": ["SCOTCHBRITE", "SCOTCH BRITE", "3M", "SCOTCH"],
            "LALA": ["LA LA", "GRUPO LALA"],
            "JUMBO": ["JUMBO", "GRANDE", "BIG"],
            "AXION": ["AXION", "AXE"],
            "ARIEL": ["ARIEL", "TIDE"],
            "COCA": ["COCA COLA", "COKE", "COCACOLA"],
            "PEPSI": ["PEPSI COLA", "PEPSI"],
            
            # Categorías expandidas
            "LIMPIEZA": ["ASEO", "HIGIENE", "CLEANING", "CLEAN", "LIMPIAR"],
            "COCINA": ["KITCHEN", "HOGAR", "HOME", "CASA"],
            "LECHE": ["MILK", "LACTEO", "DAIRY"],
            "AGUA": ["WATER", "H2O", "LIQUIDO"],
            "PAN": ["BREAD", "BIMBO", "PANADERIA"],
            "QUESO": ["CHEESE", "PHILADELPHIA", "LACTEO"],
            
            # Presentaciones expandidas
            "PEQUEÑA": ["CHICA", "SMALL", "PEQ", "MINI", "CHICO"],
            "GRANDE": ["BIG", "LARGE", "GDE", "JUMBO", "MAXI"],
            "LITRO": ["LT", "L", "LITER", "LITROS"],
            "PIEZAS": ["PZS", "PCS", "UNIDADES", "UDS", "PIECES"],
            "GRAMOS": ["GR", "G", "GRAMS"],
            "KILOS": ["KG", "KILOGRAMOS", "KILO"],
            
            # Palabras comunes expandidas
            "LIQUIDO": ["LIQ", "LIQUID", "FLUIDO"],
            "AROMA": ["FRAGANCIA", "OLOR", "SCENT", "PERFUME"],
            "LIMON": ["LEMON", "CITRICO", "CITRUS", "LIMA"],
            "NATURAL": ["NAT", "ORGANICO", "ORGANIC"],
            "EXTRA": ["SUPER", "MEGA", "ULTRA", "PREMIUM"],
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
        Generar múltiples consultas de búsqueda optimizadas con estrategias inteligentes.
        Sistema mejorado para máxima cobertura y confiabilidad.
        
        Args:
            product_name: Nombre del producto detectado
            store_id: ID de la tienda (opcional)
            price: Precio detectado (opcional)
            
        Returns:
            List[Dict]: Lista de consultas con metadatos ordenadas por eficiencia
        """
        queries = []
        
        # Normalizar el nombre del producto
        normalized_name = self.normalize_text(product_name)
        key_terms = self.extract_key_terms(normalized_name)
        expanded_terms = self.expand_with_synonyms(key_terms)
        
        # Identificar tipo de producto y marca
        product_type = self._identify_product_type(product_name)
        brand = self._identify_brand(product_name)
        
        # Extraer números y medidas
        numbers = re.findall(r'\d+', product_name)
        measures = re.findall(r'\d+\s*(ML|L|LT|G|GR|KG|PZS?|PIEZAS?)', product_name.upper())
        
        logger.info(f"🔍 Producto: '{product_name}'")
        logger.info(f"   Normalizado: '{normalized_name}'")
        logger.info(f"   Tipo identificado: '{product_type}'")
        logger.info(f"   Marca identificada: '{brand}'")
        logger.info(f"   Términos clave: {key_terms}")
        logger.info(f"   Números encontrados: {numbers}")
        logger.info(f"   Medidas encontradas: {measures}")
        
        # Base de la consulta optimizada con más campos
        base_select = """
            SELECT FCARTICULO as Nombre_Sku, FCTIENDA as Articulo_BAE, 
                   FNPRECIO as Precio_Neto, FITIENDAID, FNPRECIO, 
                   'neto_tiendas' as tabla_origen,
                   LENGTH(FCARTICULO) as nombre_length
            FROM `neto-cloud.agente_rebeca.tiendas_articulos_precio`
        """
        
        # Condición de tienda si está disponible
        store_condition = f"FITIENDAID = {store_id}" if store_id else "1=1"
        
        # Condición de precio más flexible (±50% tolerancia)
        price_condition = "1=1"
        if price:
            min_price = price * 0.5
            max_price = price * 1.5
            price_condition = f"FNPRECIO BETWEEN {min_price} AND {max_price}"
        
        # ESTRATEGIA 1: Búsqueda EXACTA por nombre completo (máxima prioridad)
        if len(normalized_name) > 3:
            queries.append({
                "strategy": "EXACTA_COMPLETA",
                "priority": 1,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND UPPER(REPLACE(REPLACE(REPLACE(FCARTICULO, 'Á', 'A'), 'É', 'E'), 'Ó', 'O')) = '{normalized_name}'
                    ORDER BY FNPRECIO ASC
                    LIMIT 100
                """,
                "expected_results": 50,
                "terms_used": [normalized_name]
            })
        
        # ESTRATEGIA 2: Búsqueda por TIPO + MARCA + NÚMEROS (muy específica)
        if product_type and brand and numbers:
            number_conditions = []
            for num in numbers[:2]:  # Máximo 2 números
                number_conditions.append(f"FCARTICULO LIKE '%{num}%'")
            number_condition = " AND ".join(number_conditions)
            
            queries.append({
                "strategy": "TIPO_MARCA_NUMEROS",
                "priority": 2,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND UPPER(FCARTICULO) LIKE '%{product_type.upper()}%'
                    AND UPPER(FCARTICULO) LIKE '%{brand.upper()}%'
                    AND ({number_condition})
                    ORDER BY FNPRECIO ASC
                    LIMIT 100
                """,
                "expected_results": 30,
                "terms_used": [product_type, brand] + numbers[:2]
            })
        
        # ESTRATEGIA 3: Búsqueda por TIPO DE PRODUCTO (amplia pero relevante)
        if product_type:
            queries.append({
                "strategy": "TIPO_PRODUCTO_AMPLIO",
                "priority": 3,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND UPPER(FCARTICULO) LIKE '%{product_type.upper()}%'
                    ORDER BY FNPRECIO ASC
                    LIMIT 200
                """,
                "expected_results": 100,
                "terms_used": [product_type]
            })
        
        # ESTRATEGIA 4: Búsqueda por MARCA (todas las variantes de la marca)
        if brand:
            queries.append({
                "strategy": "MARCA_COMPLETA",
                "priority": 4,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND UPPER(FCARTICULO) LIKE '%{brand.upper()}%'
                    ORDER BY FNPRECIO ASC
                    LIMIT 150
                """,
                "expected_results": 75,
                "terms_used": [brand]
            })
        
        # ESTRATEGIA 5: Búsqueda por TIPO + MARCA (combinación poderosa)
        if product_type and brand:
            queries.append({
                "strategy": "TIPO_Y_MARCA_OPTIMIZADA",
                "priority": 5,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND (UPPER(FCARTICULO) LIKE '%{product_type.upper()}%' 
                         OR UPPER(FCARTICULO) LIKE '%{brand.upper()}%')
                    AND (UPPER(FCARTICULO) LIKE '%{brand.upper()}%' 
                         OR UPPER(FCARTICULO) LIKE '%{product_type.upper()}%')
                    ORDER BY FNPRECIO ASC
                    LIMIT 100
                """,
                "expected_results": 50,
                "terms_used": [product_type, brand]
            })
        
        # ESTRATEGIA 6: Búsqueda por TÉRMINOS CLAVE (todos los términos importantes)
        if len(key_terms) >= 2:
            and_conditions = []
            for term in key_terms[:4]:  # Máximo 4 términos para mantener eficiencia
                and_conditions.append(f"UPPER(FCARTICULO) LIKE '%{term}%'")
            
            and_condition = " AND ".join(and_conditions)
            queries.append({
                "strategy": "TERMINOS_CLAVE_AND",
                "priority": 6,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND ({and_condition})
                    ORDER BY FNPRECIO ASC
                    LIMIT 100
                """,
                "expected_results": 25,
                "terms_used": key_terms[:4]
            })
        
        # ESTRATEGIA 7: Búsqueda FLEXIBLE por términos (OR)
        if key_terms:
            or_conditions = []
            for term in key_terms:
                or_conditions.append(f"UPPER(FCARTICULO) LIKE '%{term}%'")
            
            or_condition = " OR ".join(or_conditions)
            queries.append({
                "strategy": "TERMINOS_FLEXIBLES_OR",
                "priority": 7,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND ({or_condition})
                    ORDER BY FNPRECIO ASC
                    LIMIT 200
                """,
                "expected_results": 50,
                "terms_used": key_terms
            })
        
        # ESTRATEGIA 8: Búsqueda con SINÓNIMOS EXPANDIDOS
        if expanded_terms and len(expanded_terms) > len(key_terms):
            synonym_conditions = []
            for term in expanded_terms[:10]:  # Máximo 10 sinónimos
                synonym_conditions.append(f"UPPER(FCARTICULO) LIKE '%{term}%'")
            
            synonym_condition = " OR ".join(synonym_conditions)
            queries.append({
                "strategy": "SINONIMOS_EXPANDIDOS",
                "priority": 8,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND ({synonym_condition})
                    ORDER BY FNPRECIO ASC
                    LIMIT 150
                """,
                "expected_results": 30,
                "terms_used": expanded_terms[:10]
            })
        
        # ESTRATEGIA 9: Búsqueda por NÚMEROS y MEDIDAS
        if numbers or measures:
            number_conditions = []
            for num in numbers[:3]:
                number_conditions.append(f"FCARTICULO LIKE '%{num}%'")
            for measure in measures[:2]:
                number_conditions.append(f"UPPER(FCARTICULO) LIKE '%{measure}%'")
            
            if number_conditions:
                number_condition = " OR ".join(number_conditions)
                queries.append({
                    "strategy": "NUMEROS_Y_MEDIDAS",
                    "priority": 9,
                    "query": f"""
                        {base_select}
                        WHERE {store_condition}
                        AND ({number_condition})
                        ORDER BY FNPRECIO ASC
                        LIMIT 100
                    """,
                    "expected_results": 20,
                    "terms_used": numbers[:3] + [m for m in measures[:2]]
                })
        
        # ESTRATEGIA 10: Búsqueda por PRECIO (si está disponible)
        if price:
            queries.append({
                "strategy": "RANGO_PRECIO_AMPLIO",
                "priority": 10,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND {price_condition}
                    ORDER BY ABS(FNPRECIO - {price}) ASC
                    LIMIT 100
                """,
                "expected_results": 30,
                "terms_used": [f"precio_{price}"]
            })
        
        # ESTRATEGIA 11: Búsqueda PARCIAL por fragmentos de palabras
        if len(key_terms) >= 1:
            partial_conditions = []
            for term in key_terms[:3]:
                if len(term) >= 4:  # Solo términos de 4+ caracteres
                    # Buscar por fragmentos del término
                    partial_conditions.append(f"UPPER(FCARTICULO) LIKE '%{term[:4]}%'")
                    if len(term) > 6:
                        partial_conditions.append(f"UPPER(FCARTICULO) LIKE '%{term[-4:]}%'")
            
            if partial_conditions:
                partial_condition = " OR ".join(partial_conditions)
                queries.append({
                    "strategy": "FRAGMENTOS_PARCIALES",
                    "priority": 11,
                    "query": f"""
                        {base_select}
                        WHERE {store_condition}
                        AND ({partial_condition})
                        ORDER BY nombre_length ASC, FNPRECIO ASC
                        LIMIT 150
                    """,
                    "expected_results": 25,
                    "terms_used": [f"fragmento_{term[:4]}" for term in key_terms[:3] if len(term) >= 4]
                })
        
        # ESTRATEGIA 12: Búsqueda por CATEGORÍA AMPLIA (si no hay tipo específico)
        if not product_type and key_terms:
            category_keywords = ['LIMPIEZA', 'COCINA', 'HOGAR', 'ASEO', 'COMIDA', 'BEBIDA', 'LACTEO']
            category_conditions = []
            for keyword in category_keywords:
                for term in key_terms[:2]:
                    if term in keyword or keyword in term:
                        category_conditions.append(f"UPPER(FCARTICULO) LIKE '%{keyword}%'")
            
            if category_conditions:
                category_condition = " OR ".join(set(category_conditions))  # Eliminar duplicados
                queries.append({
                    "strategy": "CATEGORIA_AMPLIA",
                    "priority": 12,
                    "query": f"""
                        {base_select}
                        WHERE {store_condition}
                        AND ({category_condition})
                        ORDER BY FNPRECIO ASC
                        LIMIT 200
                    """,
                    "expected_results": 40,
                    "terms_used": list(set([kw for kw in category_keywords if any(term in kw or kw in term for term in key_terms[:2])]))
                })
        
        # ESTRATEGIA 13: Búsqueda FONÉTICA (palabras que suenan similar)
        if key_terms:
            phonetic_conditions = []
            for term in key_terms[:2]:
                if len(term) >= 4:
                    # Variaciones fonéticas comunes
                    phonetic_variations = [
                        term.replace('C', 'K').replace('K', 'C'),
                        term.replace('S', 'Z').replace('Z', 'S'),
                        term.replace('B', 'V').replace('V', 'B'),
                        term.replace('LL', 'Y').replace('Y', 'LL'),
                    ]
                    for variation in phonetic_variations:
                        if variation != term:
                            phonetic_conditions.append(f"UPPER(FCARTICULO) LIKE '%{variation}%'")
            
            if phonetic_conditions:
                phonetic_condition = " OR ".join(phonetic_conditions[:8])  # Limitar a 8 variaciones
                queries.append({
                    "strategy": "VARIACIONES_FONETICAS",
                    "priority": 13,
                    "query": f"""
                        {base_select}
                        WHERE {store_condition}
                        AND ({phonetic_condition})
                        ORDER BY FNPRECIO ASC
                        LIMIT 100
                    """,
                    "expected_results": 15,
                    "terms_used": [f"fonetica_{term}" for term in key_terms[:2]]
                })
        
        # ESTRATEGIA 14: Búsqueda por LONGITUD SIMILAR (productos con nombres de longitud parecida)
        name_length = len(normalized_name)
        if name_length > 5:
            queries.append({
                "strategy": "LONGITUD_SIMILAR",
                "priority": 14,
                "query": f"""
                    {base_select}
                    WHERE {store_condition}
                    AND LENGTH(FCARTICULO) BETWEEN {name_length - 10} AND {name_length + 10}
                    AND UPPER(FCARTICULO) LIKE '%{key_terms[0] if key_terms else normalized_name[:5]}%'
                    ORDER BY ABS(LENGTH(FCARTICULO) - {name_length}) ASC, FNPRECIO ASC
                    LIMIT 100
                """,
                "expected_results": 20,
                "terms_used": [f"longitud_{name_length}"]
            })
        
        # ESTRATEGIA 15: Búsqueda ULTRA AMPLIA por tienda (último recurso)
        if store_id:
            queries.append({
                "strategy": "TIENDA_COMPLETA_FINAL",
                "priority": 15,
                "query": f"""
                    {base_select}
                    WHERE FITIENDAID = {store_id}
                    ORDER BY FNPRECIO ASC
                    LIMIT 300
                """,
                "expected_results": 100,
                "terms_used": ["tienda_completa"]
            })
        
        logger.info(f"✅ Generadas {len(queries)} estrategias de búsqueda optimizadas")
        logger.info(f"📊 Resultados esperados totales: {sum(q.get('expected_results', 0) for q in queries)}")
        
        # Ordenar por prioridad para ejecutar las más eficientes primero
        queries.sort(key=lambda x: x.get('priority', 999))
        
        return queries
    
    def _identify_product_type(self, product_name: str) -> Optional[str]:
        """
        Identifica el tipo de producto basado en el nombre.
        
        Args:
            product_name: Nombre del producto
            
        Returns:
            str: Tipo de producto identificado o None
        """
        product_name_upper = product_name.upper()
        
        # Diccionario de tipos de productos comunes (EXPANDIDO)
        product_types = {
            # Lácteos
            'LECHE': ['LECHE', 'MILK', 'LACTEO', 'DAIRY'],
            'CREMA': ['CREMA', 'CREAM', 'NATA'],
            'QUESO': ['QUESO', 'CHEESE', 'PHILADELPHIA', 'OAXACA', 'MANCHEGO'],
            'YOGURT': ['YOGURT', 'YOGHURT', 'YOGUR'],
            'MANTEQUILLA': ['MANTEQUILLA', 'BUTTER', 'MARGARINA'],
            
            # Bebidas
            'AGUA': ['AGUA', 'WATER', 'H2O'],
            'REFRESCO': ['REFRESCO', 'COCA', 'PEPSI', 'SPRITE', 'FANTA', 'SODA'],
            'JUGO': ['JUGO', 'JUICE', 'NECTAR', 'ZUMO'],
            'CERVEZA': ['CERVEZA', 'BEER', 'CORONA', 'TECATE'],
            
            # Alimentos básicos
            'CEREAL': ['CEREAL', 'AVENA', 'GRANOLA', 'CORN FLAKES'],
            'PAN': ['PAN', 'BREAD', 'BIMBO', 'BOLILLO', 'TORTILLA'],
            'GALLETAS': ['GALLETAS', 'COOKIES', 'CRACKERS'],
            'DULCES': ['DULCES', 'CHOCOLATE', 'CANDY', 'CARAMELOS'],
            'ARROZ': ['ARROZ', 'RICE'],
            'FRIJOL': ['FRIJOL', 'BEANS', 'FRIJOLES'],
            'ACEITE': ['ACEITE', 'OIL', 'COOKING OIL'],
            
            # Productos de limpieza
            'DETERGENTE': ['DETERGENTE', 'JABON', 'SOAP', 'ARIEL', 'TIDE'],
            'SHAMPOO': ['SHAMPOO', 'CHAMPU', 'PANTENE', 'HEAD'],
            'PASTA': ['PASTA', 'DIENTES', 'DENTAL', 'COLGATE'],
            'PAPEL': ['PAPEL', 'TISSUE', 'SERVILLETAS', 'KLEENEX', 'SCOTT'],
            'TRAPO': ['TRAPO', 'PAÑO', 'TOALLA', 'MICROFIBRA'],
            'ESPONJA': ['ESPONJA', 'FIBRA', 'SCOTCH', 'ESTROPAJO'],
            
            # Cuidado personal
            'DESODORANTE': ['DESODORANTE', 'DEODORANT', 'ANTITRANSPIRANTE'],
            'JABON': ['JABON', 'SOAP', 'DOVE', 'PALMOLIVE'],
            'CREMA': ['CREMA', 'LOTION', 'MOISTURIZER'],
            
            # Productos para bebés
            'PAÑAL': ['PAÑAL', 'DIAPER', 'HUGGIES', 'PAMPERS'],
            'FORMULA': ['FORMULA', 'LECHE BEBE', 'BABY MILK'],
            
            # Snacks
            'PAPAS': ['PAPAS', 'CHIPS', 'SABRITAS', 'DORITOS'],
            'REFRESCO': ['REFRESCO', 'SODA', 'COCA', 'PEPSI']
        }
        
        for product_type, keywords in product_types.items():
            for keyword in keywords:
                if keyword in product_name_upper:
                    return product_type
        
        return None
    
    def _identify_brand(self, product_name: str) -> Optional[str]:
        """
        Identifica la marca del producto basado en el nombre.
        
        Args:
            product_name: Nombre del producto
            
        Returns:
            str: Marca identificada o None
        """
        product_name_upper = product_name.upper()
        
        # Lista de marcas comunes (EXPANDIDA)
        brands = [
            # Lácteos
            'LALA', 'ALPURA', 'PHILADELPHIA', 'DANONE', 'NESTLE', 'YOPLAIT',
            
            # Bebidas
            'COCA COLA', 'PEPSI', 'SPRITE', 'FANTA', 'DEL VALLE', 'JUMEX',
            'CORONA', 'TECATE', 'MODELO', 'HEINEKEN',
            
            # Panadería
            'BIMBO', 'MARINELA', 'GAMESA', 'WONDER', 'TIA ROSA',
            
            # Snacks
            'SABRITAS', 'BARCEL', 'DORITOS', 'CHEETOS', 'RUFFLES',
            
            # Cereales
            'KELLOGGS', 'QUAKER', 'NESQUIK', 'CORN FLAKES',
            
            # Cuidado personal
            'COLGATE', 'ORAL-B', 'PANTENE', 'HEAD SHOULDERS', 'DOVE',
            'PALMOLIVE', 'JOHNSON', 'NIVEA', 'GILLETTE',
            
            # Limpieza
            'AXION', 'ARIEL', 'TIDE', 'DOWNY', 'SUAVITEL', 'FABULOSO',
            'SCOTCH-BRITE', '3M', 'CHARMIN', 'KLEENEX', 'SCOTT',
            
            # Cuidado femenino
            'KOTEX', 'ALWAYS', 'STAYFREE', 'SABA',
            
            # Bebés
            'HUGGIES', 'PAMPERS', 'GERBER', 'ENFAMIL',
            
            # Aceites y condimentos
            'CAPULLO', 'NUTRIOLI', 'MAZOLA', 'KNORR', 'MAGGI',
            
            # Otros
            'WALMART', 'GREAT VALUE', 'AURRERA', 'SORIANA'
        ]
        
        for brand in brands:
            if brand in product_name_upper:
                return brand
        
        return None
    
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