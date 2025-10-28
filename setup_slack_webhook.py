#!/usr/bin/env python3
"""
Script para configurar el webhook de Slack usando localtunnel
Crea un túnel público para que Slack pueda acceder al bot local
"""

import subprocess
import time
import requests
import json
import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

def install_localtunnel():
    """Instala localtunnel usando npm"""
    print("📦 Instalando localtunnel...")
    try:
        result = subprocess.run(["npm", "install", "-g", "localtunnel"], 
                              capture_output=True, text=True, check=True)
        print("✅ localtunnel instalado exitosamente")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error instalando localtunnel: {e}")
        print(f"Salida: {e.stdout}")
        print(f"Error: {e.stderr}")
        return False

def start_tunnel():
    """Inicia el túnel público usando localtunnel"""
    print("🚇 Iniciando túnel público...")
    try:
        # Iniciar localtunnel en el puerto 3005
        process = subprocess.Popen(
            ["npx", "localtunnel", "--port", "3005", "--subdomain", "price-analyzer-bot"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Esperar un poco para que se establezca el túnel
        time.sleep(5)
        
        # Verificar si el proceso sigue corriendo
        if process.poll() is None:
            print("✅ Túnel iniciado exitosamente")
            print("🌐 URL pública: https://price-analyzer-bot.loca.lt")
            return process, "https://price-analyzer-bot.loca.lt"
        else:
            stdout, stderr = process.communicate()
            print(f"❌ Error iniciando túnel: {stderr}")
            return None, None
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return None, None

def test_public_url(url):
    """Prueba que la URL pública funcione"""
    print(f"🔍 Probando URL pública: {url}")
    try:
        response = requests.get(f"{url}/diagnostic", timeout=10)
        if response.status_code == 200:
            print("✅ URL pública funcionando correctamente")
            return True
        else:
            print(f"❌ URL pública retornó código: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error probando URL pública: {e}")
        return False

def main():
    print("🚀 CONFIGURACIÓN DEL WEBHOOK DE SLACK")
    print("=" * 50)
    
    # Verificar que el bot esté corriendo
    try:
        response = requests.get("http://localhost:3005/diagnostic", timeout=5)
        if response.status_code != 200:
            print("❌ El bot no está corriendo en localhost:3005")
            return
        print("✅ Bot corriendo en localhost:3005")
    except:
        print("❌ El bot no está corriendo en localhost:3005")
        return
    
    # Instalar localtunnel si no está instalado
    try:
        subprocess.run(["npx", "localtunnel", "--version"], 
                      capture_output=True, check=True)
        print("✅ localtunnel ya está instalado")
    except:
        if not install_localtunnel():
            return
    
    # Iniciar túnel
    tunnel_process, public_url = start_tunnel()
    if not tunnel_process or not public_url:
        return
    
    # Probar URL pública
    if not test_public_url(public_url):
        tunnel_process.terminate()
        return
    
    print("\n🎯 CONFIGURACIÓN COMPLETADA")
    print("=" * 50)
    print(f"🌐 URL pública: {public_url}")
    print(f"🔗 Webhook URL: {public_url}/slack/events")
    print("\n📋 PASOS SIGUIENTES:")
    print("1. Ve a https://api.slack.com/apps")
    print("2. Selecciona tu app 'A-Precios'")
    print("3. Ve a 'Event Subscriptions'")
    print(f"4. Cambia la Request URL a: {public_url}/slack/events")
    print("5. Guarda los cambios")
    print("\n⚠️  IMPORTANTE: Mantén este script corriendo para que el túnel permanezca activo")
    print("Presiona Ctrl+C para detener el túnel")
    
    try:
        # Mantener el túnel activo
        while True:
            time.sleep(30)
            # Verificar que el túnel siga activo
            if tunnel_process.poll() is not None:
                print("❌ El túnel se desconectó")
                break
            
            # Hacer ping para mantener la conexión
            try:
                requests.get(f"{public_url}/diagnostic", timeout=5)
                print("🔄 Túnel activo...")
            except:
                print("⚠️  Problema con el túnel...")
                
    except KeyboardInterrupt:
        print("\n🛑 Deteniendo túnel...")
        tunnel_process.terminate()
        print("✅ Túnel detenido")

if __name__ == "__main__":
    main()