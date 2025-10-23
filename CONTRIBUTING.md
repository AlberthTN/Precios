
## 🔄 Proceso de Review

### Criterios de Aceptación
- [ ] El código sigue las convenciones establecidas
- [ ] Incluye tests apropiados
- [ ] La documentación está actualizada
- [ ] No rompe funcionalidad existente
- [ ] Los commits tienen mensajes descriptivos

### Tipos de Commits
Usamos [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` Nueva funcionalidad
- `fix:` Corrección de bug
- `docs:` Cambios en documentación
- `style:` Cambios de formato (no afectan funcionalidad)
- `refactor:` Refactorización de código
- `test:` Agregar o modificar tests
- `chore:` Tareas de mantenimiento

Ejemplos:
## 🆘 Obtener Ayuda

- **Issues**: Para bugs y sugerencias
- **Discussions**: Para preguntas generales
- **Email**: [tu-email@ejemplo.com] para consultas privadas

## 🎯 Roadmap

### Próximas Funcionalidades
- [ ] Soporte para análisis de videos
- [ ] Integración con más tiendas
- [ ] Dashboard web para administración
- [ ] API REST pública
- [ ] Soporte multiidioma

### Mejoras Técnicas
- [ ] Migración a FastAPI
- [ ] Implementar Redis para cache
- [ ] Agregar métricas y monitoring
- [ ] Dockerización completa
- [ ] CI/CD con GitHub Actions

¡Gracias por contribuir! 🙏# 🤝 Guía de Contribución

¡Gracias por tu interés en contribuir al Slack Bot Analizador de Productos! Esta guía te ayudará a empezar.

## 📋 Código de Conducta

Este proyecto se adhiere a un código de conducta. Al participar, se espera que mantengas este código.

## 🚀 Cómo Contribuir

### 1. Reportar Bugs
- Usa el sistema de issues de GitHub
- Incluye pasos detallados para reproducir el bug
- Proporciona información del entorno (Python version, OS, etc.)
- Adjunta logs relevantes

### 2. Sugerir Mejoras
- Abre un issue describiendo la mejora propuesta
- Explica por qué sería útil para el proyecto
- Proporciona ejemplos de uso si es posible

### 3. Contribuir Código

#### Configuración del Entorno de Desarrollo
```bash
# 1. Fork y clona el repositorio
git clone https://github.com/tu-usuario/slack-product-analyzer.git
cd slack-product-analyzer

# 2. Crea entorno virtual
python -m venv .venv
.venv\Scripts\activate

# 3. Instala dependencias de desarrollo
pip install -r requirements.txt
pip install pytest black flake8

# 4. Configura pre-commit hooks (opcional)
pip install pre-commit
pre-commit install
```

#### Proceso de Desarrollo
1. **Crea una rama** para tu feature:
   ```bash
   git checkout -b feature/nueva-funcionalidad
   ```

2. **Desarrolla tu código** siguiendo las convenciones:
   - Usa nombres descriptivos para variables y funciones
   - Agrega docstrings a funciones importantes
   - Mantén funciones pequeñas y enfocadas
   - Agrega logs apropiados

3. **Ejecuta tests**:
   ```bash
   pytest
   ```

4. **Formatea el código**:
   ```bash
   black .
   flake8 .
   ```

5. **Commit tus cambios**:
   ```bash
   git add .
   git commit -m "feat: agrega nueva funcionalidad X"
   ```

6. **Push y crea Pull Request**:
   ```bash
   git push origin feature/nueva-funcionalidad
   ```

## 📝 Convenciones de Código

### Estilo de Código
- Seguimos **PEP 8** para Python
- Usa **Black** para formateo automático
- Máximo 88 caracteres por línea
- Usa **type hints** cuando sea posible

### Convenciones de Naming
```python
# Variables y funciones: snake_case
user_context = {}
def process_message():
    pass

# Clases: PascalCase
class MessageProcessor:
    pass

# Constantes: UPPER_SNAKE_CASE
MAX_MESSAGE_LENGTH = 3800
```

### Docstrings
```python
def analyze_image(image_data: str, store_name: str) -> dict:
    """
    Analiza una imagen de productos usando IA.
    
    Args:
        image_data (str): Imagen en formato base64
        store_name (str): Nombre de la tienda
        
    Returns:
        dict: Resultado del análisis con productos identificados
        
    Raises:
        ValueError: Si la imagen no es válida
    """
    pass
```

## 🧪 Testing

### Ejecutar Tests
```bash
# Todos los tests
pytest

# Tests específicos
pytest tests/test_slack_integration.py

# Con coverage
pytest --cov=.
```

### Escribir Tests
```python
import pytest
from slack_integration import format_response_text

def test_format_response_text():
    """Test que el formato de respuesta funciona correctamente."""
    input_text = "**TIENDA:** Walmart"
    expected = "\n🏪 **TIENDA:** Walmart"
    assert format_response_text(input_text) == expected
```

## 📦 Estructura del Proyecto