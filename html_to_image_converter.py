"""
Conversor de HTML a imagen PNG.
Soporta múltiples métodos de conversión con fallbacks automáticos.
"""

import os
import tempfile
import subprocess
import base64
from typing import Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class HTMLToImageConverter:
    """Conversor de HTML a imagen PNG con múltiples métodos de fallback."""
    
    def __init__(self):
        """Inicializar el conversor."""
        self.temp_dir = tempfile.gettempdir()
        
    def convert_html_to_png(self, html_content: str, 
                           width: int = 1200, 
                           height: int = None,
                           output_path: Optional[str] = None) -> Tuple[bool, str, Optional[bytes]]:
        """
        Convierte HTML a PNG usando el mejor método disponible.
        
        Args:
            html_content: Contenido HTML a convertir
            width: Ancho de la imagen en píxeles
            height: Alto de la imagen en píxeles (auto si None)
            output_path: Ruta donde guardar la imagen (temporal si None)
        
        Returns:
            Tupla (éxito, mensaje, bytes_imagen)
        """
        
        # Intentar métodos en orden de preferencia
        methods = [
            self._convert_with_playwright,
            self._convert_with_wkhtmltopdf,
            self._convert_with_weasyprint,
            self._convert_with_imgkit
        ]
        
        for method in methods:
            try:
                success, message, image_bytes = method(html_content, width, height, output_path)
                if success:
                    return success, message, image_bytes
                else:
                    logger.warning(f"Método {method.__name__} falló: {message}")
            except Exception as e:
                logger.warning(f"Error en {method.__name__}: {e}")
                continue
        
        return False, "Todos los métodos de conversión fallaron", None
    
    def _convert_with_playwright(self, html_content: str, width: int, height: int, output_path: str) -> Tuple[bool, str, Optional[bytes]]:
        """Convierte usando Playwright (método preferido)."""
        try:
            import asyncio
            import threading
            from playwright.async_api import async_playwright
            
            if not output_path:
                output_path = os.path.join(self.temp_dir, f"table_{os.getpid()}.png")
            
            # Función async para manejar Playwright
            async def convert_async():
                async with async_playwright() as p:
                    browser = await p.chromium.launch(headless=True)
                    page = await browser.new_page()
                    
                    # Configurar viewport
                    await page.set_viewport_size({"width": width, "height": height or 800})
                    
                    # Cargar HTML
                    await page.set_content(html_content)
                    
                    # Esperar a que se cargue completamente
                    await page.wait_for_load_state("networkidle")
                    
                    # Tomar screenshot
                    await page.screenshot(path=output_path, full_page=True)
                    
                    await browser.close()
            
            # Ejecutar en un hilo separado para evitar conflictos con asyncio
            def run_in_thread():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    loop.run_until_complete(convert_async())
                finally:
                    loop.close()
            
            thread = threading.Thread(target=run_in_thread)
            thread.start()
            thread.join()
            
            # Leer bytes de la imagen
            with open(output_path, 'rb') as f:
                image_bytes = f.read()
            
            return True, f"Conversión exitosa con Playwright: {output_path}", image_bytes
            
        except ImportError:
            return False, "Playwright no está instalado", None
        except Exception as e:
            return False, f"Error en Playwright: {e}", None
    
    def _convert_with_wkhtmltopdf(self, html_content: str, width: int, height: int, output_path: str) -> Tuple[bool, str, Optional[bytes]]:
        """Convierte usando wkhtmltoimage."""
        try:
            import pdfkit
            
            if not output_path:
                output_path = os.path.join(self.temp_dir, f"table_{os.getpid()}.png")
            
            # Crear archivo HTML temporal
            html_path = os.path.join(self.temp_dir, f"temp_{os.getpid()}.html")
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            # Configurar opciones mejoradas para renderización de fuentes
            options = {
                'format': 'png',
                'width': width,
                'quality': 100,
                'enable-local-file-access': None,
                'javascript-delay': 2000,
                'encoding': 'UTF-8',
                'load-error-handling': 'ignore',
                'load-media-error-handling': 'ignore'
            }
            
            if height:
                options['height'] = height
            
            # Convertir usando wkhtmltoimage con opciones mejoradas
            subprocess.run([
                'wkhtmltoimage',
                '--format', 'png',
                '--width', str(width),
                '--quality', '100',
                '--javascript-delay', '2000',
                '--encoding', 'UTF-8',
                '--load-error-handling', 'ignore',
                '--load-media-error-handling', 'ignore',
                html_path,
                output_path
            ], check=True, capture_output=True)
            
            # Leer bytes de la imagen
            with open(output_path, 'rb') as f:
                image_bytes = f.read()
            
            # Limpiar archivos temporales
            os.unlink(html_path)
            
            return True, f"Conversión exitosa con wkhtmltoimage: {output_path}", image_bytes
            
        except (ImportError, subprocess.CalledProcessError, FileNotFoundError) as e:
            return False, f"wkhtmltoimage no disponible: {e}", None
        except Exception as e:
            return False, f"Error en wkhtmltoimage: {e}", None
    
    def _convert_with_weasyprint(self, html_content: str, width: int, height: int, output_path: str) -> Tuple[bool, str, Optional[bytes]]:
        """Convierte usando WeasyPrint."""
        try:
            from weasyprint import HTML, CSS
            from weasyprint.css import get_all_computed_styles
            from weasyprint.css.targets import get_image_from_uri as original_get_image_from_uri
            
            if not output_path:
                output_path = os.path.join(self.temp_dir, f"table_{os.getpid()}.png")
            
            # CSS adicional para el tamaño
            additional_css = f"""
            @page {{
                size: {width}px {height or 'auto'};
                margin: 0;
            }}
            body {{
                width: {width}px;
                margin: 0;
                padding: 0;
            }}
            """
            
            # Crear documento HTML
            html_doc = HTML(string=html_content)
            css_doc = CSS(string=additional_css)
            
            # Renderizar a PNG
            html_doc.write_png(output_path, stylesheets=[css_doc])
            
            # Leer bytes de la imagen
            with open(output_path, 'rb') as f:
                image_bytes = f.read()
            
            return True, f"Conversión exitosa con WeasyPrint: {output_path}", image_bytes
            
        except ImportError:
            return False, "WeasyPrint no está instalado", None
        except Exception as e:
            return False, f"Error en WeasyPrint: {e}", None
    
    def _convert_with_imgkit(self, html_content: str, width: int, height: int, output_path: str) -> Tuple[bool, str, Optional[bytes]]:
        """Convierte usando imgkit (wrapper de wkhtmltoimage)."""
        try:
            import imgkit
            
            if not output_path:
                output_path = os.path.join(self.temp_dir, f"table_{os.getpid()}.png")
            
            # Configurar opciones
            options = {
                'format': 'png',
                'width': width,
                'quality': 100,
                'enable-local-file-access': None
            }
            
            if height:
                options['height'] = height
            
            # Convertir
            imgkit.from_string(html_content, output_path, options=options)
            
            # Leer bytes de la imagen
            with open(output_path, 'rb') as f:
                image_bytes = f.read()
            
            return True, f"Conversión exitosa con imgkit: {output_path}", image_bytes
            
        except ImportError:
            return False, "imgkit no está instalado", None
        except Exception as e:
            return False, f"Error en imgkit: {e}", None
    
    def convert_and_encode_base64(self, html_content: str, width: int = 1200, height: int = None) -> Tuple[bool, str, Optional[str]]:
        """
        Convierte HTML a PNG y devuelve en base64.
        
        Returns:
            Tupla (éxito, mensaje, base64_string)
        """
        success, message, image_bytes = self.convert_html_to_png(html_content, width, height)
        
        if success and image_bytes:
            base64_string = base64.b64encode(image_bytes).decode('utf-8')
            return True, message, base64_string
        
        return False, message, None
    
    def get_installation_instructions(self) -> str:
        """Devuelve instrucciones de instalación para las dependencias."""
        return """
        Para usar el conversor HTML a PNG, instala una de estas opciones:
        
        1. Playwright (Recomendado):
           pip install playwright
           playwright install chromium
        
        2. wkhtmltopdf:
           - Windows: Descargar desde https://wkhtmltopdf.org/downloads.html
           - Linux: sudo apt-get install wkhtmltopdf
           - macOS: brew install wkhtmltopdf
        
        3. WeasyPrint:
           pip install weasyprint
        
        4. imgkit:
           pip install imgkit
           (Requiere wkhtmltopdf instalado)
        """

# Función de utilidad para uso directo
def convert_html_to_png_bytes(html_content: str, width: int = 1200, height: int = None) -> Optional[bytes]:
    """
    Función de utilidad para convertir HTML a PNG bytes.
    
    Args:
        html_content: Contenido HTML
        width: Ancho en píxeles
        height: Alto en píxeles (auto si None)
    
    Returns:
        Bytes de la imagen PNG o None si falla
    """
    converter = HTMLToImageConverter()
    success, message, image_bytes = converter.convert_html_to_png(html_content, width, height)
    
    if success:
        logger.info(f"Conversión exitosa: {message}")
        return image_bytes
    else:
        logger.error(f"Error en conversión: {message}")
        return None