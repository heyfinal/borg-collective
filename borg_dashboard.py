#!/usr/bin/env python3
"""
BORG Dashboard - HTTP Dashboard for miniME System
Real-time monitoring of BORG Collective operations
"""

import os
import sys
import json
import time
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
import psutil
import sqlite3
from pathlib import Path

# Import BORG components
from borg_memory_core import BorgMemoryManager

class BorgDashboard:
    """BORG HTTP Dashboard with real-time monitoring"""
    
    def __init__(self, borg_home="/opt/borg", port=8080):
        self.borg_home = Path(borg_home)
        self.port = port
        self.memory = BorgMemoryManager(str(self.borg_home / "brain" / "memory.db"))
        
        # Flask app setup
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = 'borg-dashboard-collective'
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        
        self._setup_routes()
        self._setup_socketio()
    
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def dashboard():
            return render_template('dashboard.html')
        
        @self.app.route('/api/stats')
        def get_stats():
            """Get comprehensive system statistics"""
            return jsonify(self._get_dashboard_stats())
        
        @self.app.route('/api/memory')
        def get_memory():
            """Get memory system statistics"""
            return jsonify(self.memory.get_stats())
        
        @self.app.route('/api/tasks')
        def get_tasks():
            """Get recent task information"""
            return jsonify(self._get_task_stats())
        
        @self.app.route('/api/costs')
        def get_costs():
            """Get AI cost breakdown"""
            return jsonify(self._get_cost_breakdown())
        
        @self.app.route('/api/health')
        def health_check():
            """System health check"""
            return jsonify({
                "status": "operational",
                "timestamp": datetime.now().isoformat(),
                "uptime": self._get_uptime()
            })
    
    def _setup_socketio(self):
        """Setup WebSocket events"""
        
        @self.socketio.on('connect')
        def handle_connect():
            emit('status', {'msg': 'Connected to BORG Collective Dashboard'})
        
        @self.socketio.on('request_update')
        def handle_update_request():
            emit('dashboard_update', self._get_dashboard_stats())
    
    def _get_dashboard_stats(self):
        """Get comprehensive dashboard statistics"""
        
        # System metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # BORG memory stats
        memory_stats = self.memory.get_stats()
        
        # Task directory stats
        task_stats = self._get_task_stats()
        
        return {
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_used_gb": round(memory.used / (1024**3), 2),
                "memory_total_gb": round(memory.total / (1024**3), 2),
                "disk_percent": round((disk.used / disk.total) * 100, 1),
                "disk_used_gb": round(disk.used / (1024**3), 2),
                "disk_total_gb": round(disk.total / (1024**3), 2)
            },
            "borg": memory_stats,
            "tasks": task_stats,
            "costs": self._get_cost_breakdown(),
            "timestamp": datetime.now().isoformat()
        }
    
    def _get_task_stats(self):
        """Get task processing statistics"""
        try:
            inbox_path = self.borg_home / "inbox"
            outbox_path = self.borg_home / "outbox" 
            completed_path = self.borg_home / "completed"
            errors_path = self.borg_home / "errors"
            
            return {
.   ..  ..--
.-.-...-..|\/||- 
' ' ''' '''  ''--",
            }
        except Exception as e:
            return {"error": str(e)}
    
    def _get_cost_breakdown(self):
        """Get AI cost breakdown"""
        try:
            stats = self.memory.get_stats()
            return {
                "total_cost": stats.get('total_cost', 0.0),
                "avg_cost": stats.get('avg_cost_per_conversation', 0.0),
                "model_usage": stats.get('ai_model_usage', {})
            }
        except Exception as e:
            return {"error": str(e)}
    
    def _get_uptime(self):
        """Get system uptime"""
        try:
            boot_time = psutil.boot_time()
            uptime_seconds = time.time() - boot_time
            uptime_hours = round(uptime_seconds / 3600, 1)
            return f"{uptime_hours} hours"
        except:
            return "Unknown"
    
    def run(self):
        """Start the dashboard server"""
        print(f"""
                                                                    
8 888888888o       ,o888888o.     8 888888888o.      ,o888888o.    
8 8888    `88.  . 8888     `88.   8 8888    `88.    8888     `88.  
8 8888     `88 ,8 8888       `8b  8 8888     `88 ,8 8888       `8. 
,--.        ,--.,--.   ,--.,------. 
,--,--,--.`--',--,--, `--'|   `.'   ||  .---' 
|        |,--.|      \,--.|  |'.'|  ||  `--,  
|  |  |  ||  ||  ||  ||  ||  |   |  ||  `---. 
`--`--`--'`--'`--''--'`--'`--'   `--'`------'",
        print(f"📊 Access at: http://192.168.1.176:{self.port}")
        print(f"🧠 Memory DB: {self.borg_home / 'brain' / 'memory.db'}")
        
        self.socketio.run(self.app, host='0.0.0.0', port=self.port, debug=False)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='BORG Dashboard')
    parser.add_argument('--port', type=int, default=8080, help='Port to run dashboard on')
    parser.add_argument('--home', type=str, default='/opt/borg', help='BORG home directory')
    
    args = parser.parse_args()
    
    dashboard = BorgDashboard(borg_home=args.home, port=args.port)
    dashboard.run()