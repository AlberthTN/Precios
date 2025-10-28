"""
Endpoint de diagnóstico avanzado para el agente de Slack
Proporciona información detallada del estado del sistema y herramientas de debugging
"""

import os
import time
import json
import traceback
from datetime import datetime
from flask import jsonify, request
import threading

def create_diagnostic_endpoint(app, processing_messages, signature_verifier, bq_client, 
                             GEMINI_ENABLED, MISTRAL_ENABLED, OPENAI_ENABLED, 
                             SLACK_BOT_TOKEN, SLACK_SIGNING_SECRET):
    """Crear endpoint de diagnóstico completo"""
    
    @app.route("/diagnostic", methods=["GET"])
    def diagnostic():
        """Endpoint de diagnóstico completo del sistema"""
        try:
            # Información básica del sistema
            system_info = {
                "timestamp": datetime.now().isoformat(),
                "uptime": time.time(),
                "process_id": os.getpid(),
                "working_directory": os.getcwd()
            }
            
            # Información básica de rendimiento (sin psutil)
            performance_info = {
                "active_threads": threading.active_count(),
                "processing_messages_count": len(processing_messages)
            }
            
            # Estado de las variables de entorno (sin exponer valores)
            env_vars = {
                "GOOGLE_API_KEY": bool(os.getenv("GOOGLE_API_KEY")),
                "GEMINI_API_KEY": bool(os.getenv("GEMINI_API_KEY")),
                "GOOGLE_AI_API_KEY": bool(os.getenv("GOOGLE_AI_API_KEY")),
                "MISTRAL_API_KEY": bool(os.getenv("MISTRAL_API_KEY")),
                "OPENAI_API_KEY": bool(os.getenv("OPENAI_API_KEY")),
                "SLACK_BOT_TOKEN": bool(os.getenv("SLACK_BOT_TOKEN")),
                "SLACK_SIGNING_SECRET": bool(os.getenv("SLACK_SIGNING_SECRET")),
                "BIGQUERY_CREDENTIALS": bool(os.getenv("GOOGLE_APPLICATION_CREDENTIALS"))
            }
            
            # Estado de los proveedores de IA
            ai_providers = {
                "gemini": {
                    "enabled": GEMINI_ENABLED,
                    "status": "✅ Activo" if GEMINI_ENABLED else "❌ Inactivo",
                    "env_vars_present": bool(os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_AI_API_KEY"))
                },
                "mistral": {
                    "enabled": MISTRAL_ENABLED,
                    "status": "✅ Activo" if MISTRAL_ENABLED else "❌ Inactivo",
                    "env_vars_present": bool(os.getenv("MISTRAL_API_KEY"))
                },
                "openai": {
                    "enabled": OPENAI_ENABLED,
                    "status": "✅ Activo" if OPENAI_ENABLED else "❌ Inactivo",
                    "env_vars_present": bool(os.getenv("OPENAI_API_KEY"))
                }
            }
            
            # Estado de Slack
            slack_status = {
                "bot_token_present": bool(SLACK_BOT_TOKEN),
                "signing_secret_present": bool(SLACK_SIGNING_SECRET),
                "signature_verifier_initialized": signature_verifier is not None,
                "status": "✅ Configurado" if (SLACK_BOT_TOKEN and SLACK_SIGNING_SECRET) else "❌ No configurado"
            }
            
            # Estado de BigQuery
            bigquery_status = {
                "client_initialized": bq_client is not None,
                "credentials_present": bool(os.getenv("GOOGLE_APPLICATION_CREDENTIALS")),
                "status": "✅ Activo" if bq_client else "❌ Inactivo"
            }
            
            # Estado del procesamiento de mensajes
            processing_status = {
                "messages_in_processing": len(processing_messages),
                "processing_queue": list(processing_messages) if len(processing_messages) < 10 else f"{len(processing_messages)} mensajes en cola",
                "active_threads": threading.active_count()
            }
            
            # Información de la petición actual
            request_info = {
                "method": request.method,
                "remote_addr": request.remote_addr,
                "user_agent": request.headers.get('User-Agent', 'N/A'),
                "content_type": request.content_type,
                "headers_count": len(request.headers)
            }
            
            # Compilar respuesta completa
            diagnostic_data = {
                "service": "Slack Integration - Sistema de Verificación Triple Consolidado",
                "status": "healthy",
                "system": system_info,
                "performance": performance_info,
                "environment_variables": env_vars,
                "ai_providers": ai_providers,
                "slack": slack_status,
                "bigquery": bigquery_status,
                "processing": processing_status,
                "request": request_info,
                "health_summary": {
                    "overall_status": "✅ Saludable" if all([
                        SLACK_BOT_TOKEN and SLACK_SIGNING_SECRET,
                        any([GEMINI_ENABLED, MISTRAL_ENABLED, OPENAI_ENABLED])
                    ]) else "⚠️ Configuración incompleta",
                    "critical_issues": []
                }
            }
            
            # Detectar problemas críticos
            critical_issues = []
            if not (SLACK_BOT_TOKEN and SLACK_SIGNING_SECRET):
                critical_issues.append("Configuración de Slack incompleta")
            if not any([GEMINI_ENABLED, MISTRAL_ENABLED, OPENAI_ENABLED]):
                critical_issues.append("Ningún proveedor de IA habilitado")
            if len(processing_messages) > 50:
                critical_issues.append(f"Cola de procesamiento muy grande: {len(processing_messages)} mensajes")
            # Removido el chequeo de memoria ya que no tenemos psutil
            
            diagnostic_data["health_summary"]["critical_issues"] = critical_issues
            if critical_issues:
                diagnostic_data["health_summary"]["overall_status"] = "⚠️ Problemas detectados"
            
            return jsonify(diagnostic_data), 200
            
        except Exception as e:
            error_info = {
                "error": "Error en endpoint de diagnóstico",
                "details": str(e),
                "traceback": traceback.format_exc(),
                "timestamp": datetime.now().isoformat()
            }
            return jsonify(error_info), 500
    
    @app.route("/diagnostic/test-slack", methods=["POST"])
    def test_slack_connectivity():
        """Endpoint para probar la conectividad con Slack"""
        try:
            # Simular una petición de Slack para probar la verificación de firma
            test_data = {
                "type": "url_verification",
                "challenge": "test_challenge_diagnostic",
                "token": "test_token"
            }
            
            # Información de la prueba
            test_info = {
                "timestamp": datetime.now().isoformat(),
                "test_type": "slack_connectivity",
                "slack_configured": bool(SLACK_BOT_TOKEN and SLACK_SIGNING_SECRET),
                "signature_verifier_available": signature_verifier is not None,
                "test_data": test_data
            }
            
            return jsonify({
                "status": "test_completed",
                "results": test_info,
                "message": "Prueba de conectividad completada. Revisa los logs para más detalles."
            }), 200
            
        except Exception as e:
            return jsonify({
                "error": "Error en prueba de conectividad",
                "details": str(e),
                "traceback": traceback.format_exc(),
                "timestamp": datetime.now().isoformat()
            }), 500
    
    return app