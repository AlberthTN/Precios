#!/usr/bin/env python3
"""
Script para probar directamente el webhook de Slack
Simula el envío de una imagen para diagnosticar por qué no llega al bot
"""

import requests
import json
import time
import hashlib
import hmac
import os
from datetime import datetime
from dotenv import load_dotenv

# Cargar variables de entorno del archivo .env
load_dotenv()

# Configuración
WEBHOOK_URL = "http://localhost:3005/slack/events"
SLACK_SIGNING_SECRET = os.getenv("SLACK_SIGNING_SECRET", "")

def create_slack_signature(timestamp, body, secret):
    """Crear firma de Slack válida"""
    if not secret:
        return ""
    
    sig_basestring = f"v0:{timestamp}:{body}"
    signature = hmac.new(
        secret.encode(),
        sig_basestring.encode(),
        hashlib.sha256
    ).hexdigest()
    return f"v0={signature}"

def test_url_verification():
    """Test 1: Verificación de URL (challenge)"""
    print("🔍 TEST 1: Verificación de URL")
    print("=" * 50)
    
    timestamp = str(int(time.time()))
    challenge = "test_challenge_12345"
    
    payload = {
        "type": "url_verification",
        "challenge": challenge,
        "token": "verification_token"
    }
    
    body = json.dumps(payload)
    signature = create_slack_signature(timestamp, body, SLACK_SIGNING_SECRET)
    
    headers = {
        "Content-Type": "application/json",
        "X-Slack-Request-Timestamp": timestamp,
        "X-Slack-Signature": signature,
        "User-Agent": "Slackbot 1.0 (+https://api.slack.com/robots)"
    }
    
    try:
        response = requests.post(WEBHOOK_URL, data=body, headers=headers, timeout=10)
        print(f"✅ Status Code: {response.status_code}")
        print(f"📄 Response: {response.text}")
        
        if response.status_code == 200:
            print("✅ URL verification exitosa")
        else:
            print("❌ URL verification falló")
            
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print()

def test_message_event():
    """Test 2: Evento de mensaje simple"""
    print("🔍 TEST 2: Evento de mensaje simple")
    print("=" * 50)
    
    timestamp = str(int(time.time()))
    
    payload = {
        "type": "event_callback",
        "event": {
            "type": "message",
            "user": "U12345678",
            "text": "Hola bot, esto es una prueba",
            "ts": str(time.time()),
            "channel": "C12345678",
            "event_ts": str(time.time())
        },
        "team_id": "T12345678",
        "api_app_id": "A12345678",
        "event_id": "Ev12345678",
        "event_time": int(time.time())
    }
    
    body = json.dumps(payload)
    signature = create_slack_signature(timestamp, body, SLACK_SIGNING_SECRET)
    
    headers = {
        "Content-Type": "application/json",
        "X-Slack-Request-Timestamp": timestamp,
        "X-Slack-Signature": signature,
        "User-Agent": "Slackbot 1.0 (+https://api.slack.com/robots)"
    }
    
    try:
        response = requests.post(WEBHOOK_URL, data=body, headers=headers, timeout=10)
        print(f"✅ Status Code: {response.status_code}")
        print(f"📄 Response: {response.text}")
        
        if response.status_code == 200:
            print("✅ Mensaje simple procesado")
        else:
            print("❌ Mensaje simple falló")
            
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print()

def test_file_share_event():
    """Test 3: Evento de compartir archivo (imagen)"""
    print("🔍 TEST 3: Evento de compartir archivo (imagen)")
    print("=" * 50)
    
    timestamp = str(int(time.time()))
    
    payload = {
        "type": "event_callback",
        "event": {
            "type": "message",
            "user": "U12345678",
            "text": "",
            "ts": str(time.time()),
            "channel": "C12345678",
            "event_ts": str(time.time()),
            "files": [
                {
                    "id": "F12345678",
                    "name": "test_image.jpg",
                    "title": "Test Image",
                    "mimetype": "image/jpeg",
                    "filetype": "jpg",
                    "url_private": "https://files.slack.com/files-pri/T12345678-F12345678/test_image.jpg",
                    "url_private_download": "https://files.slack.com/files-pri/T12345678-F12345678/download/test_image.jpg",
                    "thumb_360": "https://files.slack.com/files-tmb/T12345678-F12345678-abc123/test_image_360.jpg",
                    "thumb_480": "https://files.slack.com/files-tmb/T12345678-F12345678-abc123/test_image_480.jpg",
                    "size": 123456,
                    "is_public": False
                }
            ]
        },
        "team_id": "T12345678",
        "api_app_id": "A12345678",
        "event_id": "Ev12345678",
        "event_time": int(time.time())
    }
    
    body = json.dumps(payload)
    signature = create_slack_signature(timestamp, body, SLACK_SIGNING_SECRET)
    
    headers = {
        "Content-Type": "application/json",
        "X-Slack-Request-Timestamp": timestamp,
        "X-Slack-Signature": signature,
        "User-Agent": "Slackbot 1.0 (+https://api.slack.com/robots)"
    }
    
    try:
        response = requests.post(WEBHOOK_URL, data=body, headers=headers, timeout=10)
        print(f"✅ Status Code: {response.status_code}")
        print(f"📄 Response: {response.text}")
        
        if response.status_code == 200:
            print("✅ Evento de archivo procesado")
        else:
            print("❌ Evento de archivo falló")
            
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print()

def test_health_endpoint():
    """Test 4: Endpoint de salud"""
    print("🔍 TEST 4: Endpoint de salud")
    print("=" * 50)
    
    try:
        response = requests.get("http://localhost:3005/health", timeout=5)
        print(f"✅ Status Code: {response.status_code}")
        print(f"📄 Response: {response.text}")
        
        if response.status_code == 200:
            print("✅ Endpoint de salud funcionando")
        else:
            print("❌ Endpoint de salud falló")
            
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print()

def main():
    """Ejecutar todos los tests"""
    print("🚀 INICIANDO TESTS DEL WEBHOOK DE SLACK")
    print("=" * 60)
    print(f"🕐 Timestamp: {datetime.now()}")
    print(f"🔗 URL: {WEBHOOK_URL}")
    print(f"🔐 Signing Secret: {'✅ Configurado' if SLACK_SIGNING_SECRET else '❌ No configurado'}")
    print("=" * 60)
    print()
    
    # Ejecutar tests
    test_health_endpoint()
    test_url_verification()
    test_message_event()
    test_file_share_event()
    
    print("🎯 RESUMEN DE TESTS COMPLETADO")
    print("=" * 60)
    print("Si todos los tests pasaron pero las imágenes reales no llegan,")
    print("el problema está en la configuración del webhook en Slack.")
    print()
    print("Pasos a seguir:")
    print("1. Verificar la URL del webhook en la Slack App")
    print("2. Confirmar que la URL sea accesible desde internet")
    print("3. Revisar los permisos de la Slack App")
    print("4. Verificar que el bot esté invitado al canal")

if __name__ == "__main__":
    main()