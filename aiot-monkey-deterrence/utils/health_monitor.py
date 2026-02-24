"""
Phase 4: Security & Reliability
Health monitoring and automatic recovery
"""
import time
import threading
import psutil
from datetime import datetime
from typing import Dict, Callable, Optional
from enum import Enum

class SystemHealth(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    CRITICAL = "critical"
    FAILED = "failed"

class HealthMonitor:
    """Monitor system health with automatic recovery"""
    
    def __init__(self):
        self.health_status = SystemHealth.HEALTHY
        self.last_check = time.time()
        self.checks = {}
        self.alerts = []
        
    def register_check(self, name: str, check_fn: Callable, interval: float = 60.0):
        """Register health check function"""
        self.checks[name] = {
            'function': check_fn,
            'interval': interval,
            'last_run': 0,
            'status': SystemHealth.HEALTHY,
            'message': ''
        }
        
    def run_checks(self) -> Dict:
        """Run all health checks"""
        current_time = time.time()
        results = {}
        overall_status = SystemHealth.HEALTHY
        
        for name, check_info in self.checks.items():
            # Check if interval elapsed
            if current_time - check_info['last_run'] < check_info['interval']:
                results[name] = check_info
                continue
                
            try:
                status, message = check_info['function']()
                check_info['status'] = status
                check_info['message'] = message
                check_info['last_run'] = current_time
                
                # Update overall status
                if status.value > overall_status.value:
                    overall_status = status
                    
            except Exception as e:
                check_info['status'] = SystemHealth.FAILED
                check_info['message'] = str(e)
                overall_status = SystemHealth.FAILED
                
            results[name] = check_info
            
        self.health_status = overall_status
        self.last_check = current_time
        return results
        
    def get_health_report(self) -> Dict:
        """Get comprehensive health report"""
        return {
            'overall_status': self.health_status.value,
            'last_check': datetime.fromtimestamp(self.last_check).isoformat(),
            'checks': {name: {
                'status': check['status'].value,
                'message': check['message'],
                'last_run': datetime.fromtimestamp(check['last_run']).isoformat()
            } for name, check in self.checks.items()}
        }

# Standard health checks
def check_memory() -> tuple:
    """Check memory usage"""
    memory = psutil.virtual_memory()
    percent = memory.percent
    
    if percent > 90:
        return SystemHealth.CRITICAL, f"Memory usage critical: {percent}%"
    elif percent > 75:
        return SystemHealth.DEGRADED, f"Memory usage high: {percent}%"
    else:
        return SystemHealth.HEALTHY, f"Memory usage normal: {percent}%"

def check_disk() -> tuple:
    """Check disk usage"""
    disk = psutil.disk_usage('/')
    percent = disk.percent
    
    if percent > 90:
        return SystemHealth.CRITICAL, f"Disk usage critical: {percent}%"
    elif percent > 80:
        return SystemHealth.DEGRADED, f"Disk usage high: {percent}%"
    else:
        return SystemHealth.HEALTHY, f"Disk usage normal: {percent}%"

class AutoRestartManager:
    """Automatic restart on crash"""
    
    def __init__(self, restart_callback: Callable):
        self.restart_callback = restart_callback
        self.crash_count = 0
        self.last_crash_time = 0
        self.max_crashes = 3
        self.crash_window = 300  # 5 minutes
        
    def handle_crash(self, error: Exception):
        """Handle application crash"""
        current_time = time.time()
        
        # Reset counter if outside window
        if current_time - self.last_crash_time > self.crash_window:
            self.crash_count = 0
            
        self.crash_count += 1
        self.last_crash_time = current_time
        
        print(f"Crash detected ({self.crash_count}/{self.max_crashes}): {error}")
        
        if self.crash_count >= self.max_crashes:
            print("Max crash limit reached. Manual intervention required.")
            return False
            
        # Attempt restart
        try:
            print("Attempting automatic restart...")
            self.restart_callback()
            return True
        except Exception as e:
            print(f"Restart failed: {e}")
            return False

class GracefulDegradationManager:
    """Manage graceful degradation of services"""
    
    def __init__(self):
        self.services = {}
        self.degraded_services = set()
        
    def register_service(self, name: str, fallback: Optional[Callable] = None):
        """Register service with optional fallback"""
        self.services[name] = {
            'active': True,
            'fallback': fallback,
            'failure_count': 0
        }
        
    def service_failed(self, name: str):
        """Handle service failure"""
        if name not in self.services:
            return
            
        self.services[name]['failure_count'] += 1
        
        # Degrade after 3 failures
        if self.services[name]['failure_count'] >= 3:
            self.degrade_service(name)
            
    def degrade_service(self, name: str):
        """Degrade service to fallback"""
        if name not in self.services:
            return
            
        self.services[name]['active'] = False
        self.degraded_services.add(name)
        
        print(f"Service '{name}' degraded to fallback mode")
        
    def restore_service(self, name: str):
        """Restore degraded service"""
        if name not in self.services:
            return
            
        self.services[name]['active'] = True
        self.services[name]['failure_count'] = 0
        self.degraded_services.discard(name)
        
        print(f"Service '{name}' restored to normal operation")
        
    def get_status(self) -> Dict:
        """Get all service statuses"""
        return {
            name: {
                'active': service['active'],
                'failure_count': service['failure_count']
            }
            for name, service in self.services.items()
        }
