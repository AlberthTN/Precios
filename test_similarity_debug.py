#!/usr/bin/env python3
"""
Script para debuggear el algoritmo de similitud
Prueba específicamente por qué Scotch-Brite no hace match con SCOTCH BRITE ESPONJA MULTIUSO
"""

import re

def normalize_name(name: str) -> str:
    if not name:
        return ""
    # Convertir a minúsculas y limpiar
    normalized = name.lower().strip()
    # Reemplazar guiones y otros separadores por espacios
    normalized = re.sub(r'[-_/\\]', ' ', normalized)
    # Remover caracteres especiales excepto espacios
    normalized = re.sub(r'[^\w\s]', '', normalized)
    # Normalizar espacios múltiples
    normalized = re.sub(r'\s+', ' ', normalized)
    return normalized.strip()

def calculate_similarity(name1: str, name2: str) -> float:
    if not name1 or not name2:
        return 0.0
    
    norm1 = normalize_name(name1)
    norm2 = normalize_name(name2)
    
    print(f"  Normalizados: '{norm1}' vs '{norm2}'")
    
    # Similitud exacta
    if norm1 == norm2:
        print(f"  ✓ Match exacto: 1.0")
        return 1.0
    
    # Verificar si uno contiene al otro
    if norm1 in norm2 or norm2 in norm1:
        print(f"  ✓ Uno contiene al otro: 0.9")
        return 0.9
    
    # Verificar palabras clave comunes
    words1 = set(norm1.split())
    words2 = set(norm2.split())
    
    print(f"  Palabras 1: {words1}")
    print(f"  Palabras 2: {words2}")
    
    if words1 and words2:
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        jaccard = len(intersection) / len(union) if union else 0
        
        print(f"  Intersección: {intersection}")
        print(f"  Unión: {union}")
        print(f"  Jaccard: {jaccard}")
        
        # Si hay al menos una palabra en común significativa
        if intersection and any(len(word) > 3 for word in intersection):
            result = max(jaccard, 0.7)
            print(f"  ✓ Palabra significativa encontrada: {result}")
            return result
        
        print(f"  Jaccard final: {jaccard}")
        return jaccard
    
    print(f"  Sin palabras: 0.0")
    return 0.0

def test_similarity_cases():
    """Probar diferentes casos de similitud"""
    
    test_cases = [
        # Caso problemático identificado
        ("Scotch-Brite", "SCOTCH BRITE ESPONJA MULTIUSO"),
        
        # Casos que funcionan
        ("Axion", "AXION DETERGENTE LIQUIDO 500ML"),
        ("Cif", "CIF LIMPIADOR CREMOSO 500ML"),
        
        # Casos adicionales para entender el patrón
        ("Scotch Brite", "SCOTCH BRITE ESPONJA MULTIUSO"),
        ("scotch brite", "SCOTCH BRITE ESPONJA MULTIUSO"),
        ("SCOTCH-BRITE", "SCOTCH BRITE ESPONJA MULTIUSO"),
        ("Scotch", "SCOTCH BRITE ESPONJA MULTIUSO"),
        ("Brite", "SCOTCH BRITE ESPONJA MULTIUSO"),
        
        # Casos extremos
        ("", "SCOTCH BRITE ESPONJA MULTIUSO"),
        ("Scotch-Brite", ""),
        ("ABC", "XYZ"),
    ]
    
    print("=" * 80)
    print("🧪 PRUEBAS DE ALGORITMO DE SIMILITUD")
    print("=" * 80)
    
    for i, (name1, name2) in enumerate(test_cases, 1):
        print(f"\n📋 Caso {i}: '{name1}' vs '{name2}'")
        print("-" * 60)
        
        similarity = calculate_similarity(name1, name2)
        
        status = "✅ MATCH" if similarity >= 0.5 else "❌ NO MATCH"
        print(f"  🎯 Resultado: {similarity:.3f} - {status}")
        
        if similarity < 0.5 and ("scotch" in name1.lower() and "scotch" in name2.lower()):
            print(f"  ⚠️  PROBLEMA: Debería hacer match pero no lo hace!")

def test_normalization():
    """Probar específicamente la normalización"""
    
    print("\n" + "=" * 80)
    print("🧪 PRUEBAS DE NORMALIZACIÓN")
    print("=" * 80)
    
    test_names = [
        "Scotch-Brite",
        "SCOTCH BRITE ESPONJA MULTIUSO",
        "Scotch Brite",
        "scotch-brite",
        "SCOTCH-BRITE",
        "Axion",
        "AXION DETERGENTE LIQUIDO 500ML",
        "Cif",
        "CIF LIMPIADOR CREMOSO 500ML"
    ]
    
    for name in test_names:
        normalized = normalize_name(name)
        print(f"  '{name}' → '{normalized}'")

def main():
    """Función principal"""
    test_normalization()
    test_similarity_cases()
    
    print("\n" + "=" * 80)
    print("📊 ANÁLISIS DEL PROBLEMA")
    print("=" * 80)
    
    # Análisis específico del caso problemático
    name1 = "Scotch-Brite"
    name2 = "SCOTCH BRITE ESPONJA MULTIUSO"
    
    norm1 = normalize_name(name1)
    norm2 = normalize_name(name2)
    
    print(f"Caso problemático:")
    print(f"  Original 1: '{name1}'")
    print(f"  Original 2: '{name2}'")
    print(f"  Normalizado 1: '{norm1}'")
    print(f"  Normalizado 2: '{norm2}'")
    
    words1 = set(norm1.split())
    words2 = set(norm2.split())
    intersection = words1.intersection(words2)
    
    print(f"  Palabras 1: {words1}")
    print(f"  Palabras 2: {words2}")
    print(f"  Intersección: {intersection}")
    
    if intersection:
        print(f"  ✓ Hay palabras en común: {intersection}")
        significant_words = [word for word in intersection if len(word) > 3]
        print(f"  Palabras significativas (>3 chars): {significant_words}")
        
        if significant_words:
            print(f"  ✅ DEBERÍA hacer match con similitud >= 0.7")
        else:
            print(f"  ❌ No hay palabras significativas")
    else:
        print(f"  ❌ No hay palabras en común")

if __name__ == "__main__":
    main()