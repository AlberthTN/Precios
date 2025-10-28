"""
Sistema de Monitoreo en Tiempo Real para Slack Agent
Proporciona métricas en tiempo real y dashboard de monitoreo
"""

import time
import threading
from collections import defaultdict, deque
from datetime import datetime, timedelta
from flask import jsonify
import json

class RealTimeMonitor:
    def __init__(self):
        self.request_count = 0
        self.error_count = 0
        self.success_count = 0
        self.start_time = time.time()
        
        # Métricas por minuto (últimos 60 minutos)
        self.requests_per_minute = deque(maxlen=60)
        self.errors_per_minute = deque(maxlen=60)
        
        # Métricas detalladas de requests
        self.recent_requests = deque(maxlen=100)  # Últimos 100 requests
        self.response_times = deque(maxlen=1000)  # Últimos 1000 response times
        
        # Contadores por tipo de evento
        self.event_types = defaultdict(int)
        self.channels = defaultdict(int)
        self.users = defaultdict(int)
        
        # Errores recientes
        self.recent_errors = deque(maxlen=50)
        
        # Lock para thread safety
        self.lock = threading.Lock()
        
        # Inicializar métricas por minuto
        self._initialize_minute_metrics()
        
        # Iniciar thread de actualización de métricas
        self.monitor_thread = threading.Thread(target=self._update_minute_metrics, daemon=True)
        self.monitor_thread.start()
    
    def _initialize_minute_metrics(self):
        """Inicializa las métricas por minuto con ceros"""
        for _ in range(60):
            self.requests_per_minute.append(0)
            self.errors_per_minute.append(0)
    
    def _update_minute_metrics(self):
        """Actualiza las métricas por minuto cada 60 segundos"""
        while True:
            time.sleep(60)  # Esperar 1 minuto
            with self.lock:
                # Agregar nuevos contadores (se resetean cada minuto)
                self.requests_per_minute.append(0)
                self.errors_per_minute.append(0)
    
    def log_request(self, request_data):
        """Registra una nueva petición"""
        with self.lock:
            self.request_count += 1
            
            # Actualizar contador del minuto actual
            if self.requests_per_minute:
                self.requests_per_minute[-1] += 1
            
            # Guardar detalles del request
            request_info = {
                'timestamp': datetime.now().isoformat(),
                'method': request_data.get('method', 'POST'),
                'path': request_data.get('path', '/slack/events'),
                'content_length': request_data.get('content_length', 0),
                'user_agent': request_data.get('user_agent', ''),
                'remote_addr': request_data.get('remote_addr', ''),
                'request_id': request_data.get('request_id', '')
            }
            
            self.recent_requests.append(request_info)
            
            # Analizar tipo de evento si está disponible
            if 'event_type' in request_data:
                self.event_types[request_data['event_type']] += 1
            
            if 'channel' in request_data:
                self.channels[request_data['channel']] += 1
                
            if 'user' in request_data:
                self.users[request_data['user']] += 1
    
    def log_success(self, response_time=None):
        """Registra una respuesta exitosa"""
        with self.lock:
            self.success_count += 1
            if response_time:
                self.response_times.append(response_time)
    
    def log_error(self, error_info):
        """Registra un error"""
        with self.lock:
            self.error_count += 1
            
            # Actualizar contador de errores del minuto actual
            if self.errors_per_minute:
                self.errors_per_minute[-1] += 1
            
            # Guardar detalles del error
            error_data = {
                'timestamp': datetime.now().isoformat(),
                'error_type': error_info.get('type', 'Unknown'),
                'message': error_info.get('message', ''),
                'request_id': error_info.get('request_id', ''),
                'traceback': error_info.get('traceback', '')
            }
            
            self.recent_errors.append(error_data)
    
    def get_metrics(self):
        """Obtiene todas las métricas actuales"""
        with self.lock:
            uptime = time.time() - self.start_time
            
            # Calcular estadísticas de response time
            avg_response_time = 0
            min_response_time = 0
            max_response_time = 0
            
            if self.response_times:
                avg_response_time = sum(self.response_times) / len(self.response_times)
                min_response_time = min(self.response_times)
                max_response_time = max(self.response_times)
            
            # Calcular requests por segundo
            requests_per_second = self.request_count / uptime if uptime > 0 else 0
            
            # Calcular tasa de error
            error_rate = (self.error_count / self.request_count * 100) if self.request_count > 0 else 0
            
            return {
                'timestamp': datetime.now().isoformat(),
                'uptime_seconds': round(uptime, 2),
                'uptime_formatted': str(timedelta(seconds=int(uptime))),
                'total_requests': self.request_count,
                'total_errors': self.error_count,
                'total_success': self.success_count,
                'requests_per_second': round(requests_per_second, 2),
                'error_rate_percent': round(error_rate, 2),
                'response_time': {
                    'average_ms': round(avg_response_time, 2),
                    'min_ms': round(min_response_time, 2),
                    'max_ms': round(max_response_time, 2),
                    'samples': len(self.response_times)
                },
                'requests_per_minute': list(self.requests_per_minute),
                'errors_per_minute': list(self.errors_per_minute),
                'event_types': dict(self.event_types),
                'top_channels': dict(sorted(self.channels.items(), key=lambda x: x[1], reverse=True)[:10]),
                'top_users': dict(sorted(self.users.items(), key=lambda x: x[1], reverse=True)[:10]),
                'recent_requests': list(self.recent_requests)[-10:],  # Últimos 10
                'recent_errors': list(self.recent_errors)[-10:]  # Últimos 10 errores
            }
    
    def get_health_status(self):
        """Obtiene el estado de salud del sistema"""
        with self.lock:
            uptime = time.time() - self.start_time
            error_rate = (self.error_count / self.request_count * 100) if self.request_count > 0 else 0
            
            # Determinar estado de salud
            if error_rate > 50:
                status = "critical"
            elif error_rate > 20:
                status = "warning"
            elif uptime < 300:  # Menos de 5 minutos
                status = "starting"
            else:
                status = "healthy"
            
            return {
                'status': status,
                'uptime_seconds': round(uptime, 2),
                'error_rate_percent': round(error_rate, 2),
                'total_requests': self.request_count,
                'last_request': self.recent_requests[-1]['timestamp'] if self.recent_requests else None,
                'last_error': self.recent_errors[-1]['timestamp'] if self.recent_errors else None
            }

# Instancia global del monitor
monitor = RealTimeMonitor()

def create_monitoring_endpoints(app, monitor_instance=None):
    """Crea los endpoints de monitoreo en la aplicación Flask"""
    
    # Usar la instancia pasada o la global
    monitor_to_use = monitor_instance if monitor_instance else monitor
    
    @app.route('/monitoring/metrics', methods=['GET'])
    def get_metrics():
        """Endpoint para obtener métricas completas"""
        try:
            metrics = monitor_to_use.get_metrics()
            return jsonify({
                'success': True,
                'data': metrics
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    @app.route('/monitoring/health', methods=['GET'])
    def get_health():
        """Endpoint para obtener estado de salud"""
        try:
            health = monitor_to_use.get_health_status()
            return jsonify({
                'success': True,
                'data': health
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    @app.route('/monitoring/dashboard', methods=['GET'])
    def get_dashboard():
        """Endpoint para obtener datos del dashboard"""
        try:
            metrics = monitor_to_use.get_metrics()
            health = monitor_to_use.get_health_status()
            
            dashboard_data = {
                'health': health,
                'metrics': metrics,
                'charts': {
                    'requests_timeline': {
                        'labels': [f'-{60-i}min' for i in range(60)],
                        'data': metrics['requests_per_minute']
                    },
                    'errors_timeline': {
                        'labels': [f'-{60-i}min' for i in range(60)],
                        'data': metrics['errors_per_minute']
                    }
                }
            }
            
            return jsonify({
                'success': True,
                'data': dashboard_data
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    return app

def get_monitor():
    """Obtiene la instancia del monitor"""
    return monitor