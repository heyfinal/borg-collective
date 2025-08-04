#!/usr/bin/env python3
"""
BORG Daemon - Autonomous AI Collective
Main daemon that integrates memory, AI routing, and task processing
"""

import os
import sys
import json
import time
import shutil
import logging
import signal
import subprocess
from datetime import datetime
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from typing import Dict, Any, Optional

# Import BORG components
from borg_memory_core import BorgMemoryManager
from borg_ai_router import BorgAIRouter

class BorgTaskHandler(FileSystemEventHandler):
    """File system event handler for task processing"""
    
    def __init__(self, daemon):
        self.daemon = daemon
    
    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith('.task'):
            self.daemon.logger.info(f"📥 New task detected: {os.path.basename(event.src_path)}")
            self.daemon.process_task(event.src_path)

class BorgDaemon:
    """Main BORG daemon orchestrating all systems"""
    
    def __init__(self, borg_home: str = "/opt/borg"):
        self.borg_home = Path(borg_home)
        self.running = True
        self.error_count = 0
        self.max_errors = 5
        
        # Initialize core systems
        self.logger = self._setup_logging()
        self.memory = BorgMemoryManager(str(self.borg_home / "brain" / "memory.db"))
        self.ai_router = BorgAIRouter(str(self.borg_home / "brain" / "memory.db"))
        
        # Initialize directories
        self._create_directories()
        
        # Initialize daemon state in memory
        self._initialize_daemon_memory()
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.logger.info("🤖 BORG Daemon initialized")
    
    def _setup_logging(self):
        """Setup comprehensive logging system"""
        log_dir = self.borg_home / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Main logger
        logger = logging.getLogger("BorgDaemon")
        logger.setLevel(logging.INFO)
        
        # File handler
        file_handler = logging.FileHandler(log_dir / "borg_daemon.log")
        file_handler.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '[%(asctime)s] %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        return logger
    
    def _create_directories(self):
        """Create necessary directory structure"""
        directories = [
            "inbox", "outbox", "completed", "errors", 
            "brain", "logs", "config", "backups",
            "intelligence", "research", "tasks"
        ]
        
        for directory in directories:
            (self.borg_home / directory).mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"📁 Directory structure created at {self.borg_home}")
    
    def _initialize_daemon_memory(self):
        """Initialize daemon state in memory"""
        startup_time = datetime.now().isoformat()
        
        # Store daemon configuration
        self.memory.remember("daemon", "startup_time", startup_time, importance=10)
        self.memory.remember("daemon", "version", "1.0.0", importance=10)
        self.memory.remember("daemon", "home_directory", str(self.borg_home), importance=10)
        
        # Store capabilities
        capabilities = [
            "Multi-AI routing (Claude Code, Claude API, OpenAI, Ollama)",
            "Persistent memory with learning",
            "Task processing and automation",
            "Cost optimization and tracking",
            "Pattern recognition and adaptation",
            "Research and intelligence gathering",
            "Self-healing and maintenance"
        ]
        self.memory.remember("daemon", "capabilities", capabilities, importance=9)
        
        # Initialize preferences with defaults
        default_preferences = {
            "cost_optimization": True,
            "learning_enabled": True,
            "auto_backup": True,
            "max_context_length": 100000,
            "default_ai_timeout": 300,
            "cleanup_interval_days": 30
        }
        
        for key, value in default_preferences.items():
            if self.memory.recall("preferences", key) is None:
                self.memory.remember("preferences", key, value, importance=7)
        
        self.logger.info("🧠 Daemon memory initialized")
    
    def start(self):
        """Start the BORG daemon"""
        self.logger.info("🚀 BORG Daemon starting...")
        self._display_startup_banner()
        
        # Verify system components
        if not self._verify_system():
            self.logger.error("❌ System verification failed")
            return False
        
        # Start file watcher
        observer = Observer()
        handler = BorgTaskHandler(self)
        observer.schedule(handler, str(self.borg_home / "inbox"), recursive=False)
        observer.start()
        
        self.logger.info(f"👁️ Watching for tasks in: {self.borg_home / 'inbox'}")
        
        try:
            # Main daemon loop
            while self.running:
                self._daemon_heartbeat()
                time.sleep(5)  # Check every 5 seconds
                
        except KeyboardInterrupt:
            self.logger.info("🛑 Received interrupt signal")
        except Exception as e:
            self.logger.error(f"💥 Daemon error: {e}")
            self.error_count += 1
            
            if self.error_count >= self.max_errors:
                self.logger.error("🚨 Too many errors, initiating shutdown")
                self.running = False
        
        finally:
            observer.stop()
            observer.join()
            self._shutdown()
    
    def _display_startup_banner(self):
        """Display BORG startup banner"""
        banner = """
┌┬┐┬┌┐┌┬╔╦╗╔═╗
││││││││║║║║╣ 
┴ ┴┴┘└┘┴╩ ╩╚═╝
        """
        print(banner)
        
        # Show system status
        memory_stats = self.memory.get_stats()
        print(f"📊 Memory: {memory_stats.get('kv_store_count', 0)} items, "
              f"{memory_stats.get('conversation_logs_count', 0)} conversations")
        print(f"💰 Total cost tracked: ${memory_stats.get('total_cost', 0.0):.4f}")
        print(f"📁 Working directory: {self.borg_home}")
        print("")
    
    def _verify_system(self) -> bool:
        """Verify system components"""
        checks = {
            "Memory system": self._verify_memory,
            "AI router": self._verify_ai_router,
            "File permissions": self._verify_permissions,
            "AI models": self._verify_ai_models
        }
        
        all_passed = True
        
        for check_name, check_func in checks.items():
            try:
                result = check_func()
                status = "✅" if result else "❌"
                self.logger.info(f"{status} {check_name}: {'PASS' if result else 'FAIL'}")
                if not result:
                    all_passed = False
            except Exception as e:
                self.logger.error(f"❌ {check_name}: ERROR - {e}")
                all_passed = False
        
        return all_passed
    
    def _verify_memory(self) -> bool:
        """Verify memory system is working"""
        try:
            test_value = f"test_{datetime.now().timestamp()}"
            self.memory.remember("system_test", "verification", test_value)
            recalled = self.memory.recall("system_test", "verification")
            return recalled == test_value
        except Exception:
            return False
    
    def _verify_ai_router(self) -> bool:
        """Verify AI router is working"""
        try:
            recs = self.ai_router.get_ai_recommendations("test prompt")
            return "recommendations" in recs and len(recs["recommendations"]) > 0
        except Exception:
            return False
    
    def _verify_permissions(self) -> bool:
        """Verify file permissions"""
        required_dirs = ["inbox", "outbox", "completed", "errors"]
        
        for dirname in required_dirs:
            dir_path = self.borg_home / dirname
            if not os.access(dir_path, os.W_OK):
                return False
        
        return True
    
    def _verify_ai_models(self) -> bool:
        """Verify AI model availability"""
        available_models = []
        
        # Check Claude Code
        try:
            subprocess.run(["claude", "--version"], capture_output=True, timeout=5)
            available_models.append("claude_code")
        except:
            pass
        
        # Check Ollama
        try:
            subprocess.run(["ollama", "list"], capture_output=True, timeout=5)
            available_models.append("ollama")
        except:
            pass
        
        # Check API keys
        if os.getenv("ANTHROPIC_API_KEY"):
            available_models.append("claude_api")
        
        if os.getenv("OPENAI_API_KEY"):
            available_models.append("openai")
        
        self.memory.remember("system", "available_ai_models", available_models, importance=8)
        
        return len(available_models) > 0
    
    def _daemon_heartbeat(self):
        """Perform periodic daemon maintenance"""
        current_time = datetime.now()
        
        # Update heartbeat
        self.memory.remember("daemon", "last_heartbeat", current_time.isoformat(), importance=5)
        
        # Periodic cleanup (every hour)
        last_cleanup = self.memory.recall("daemon", "last_cleanup")
        if not last_cleanup or (current_time - datetime.fromisoformat(last_cleanup)).seconds > 3600:
            self._perform_maintenance()
            self.memory.remember("daemon", "last_cleanup", current_time.isoformat(), importance=5)
    
    def _perform_maintenance(self):
        """Perform system maintenance"""
        self.logger.info("🔧 Performing system maintenance...")
        
        try:
            # Memory cleanup
            cleanup_days = self.memory.recall("preferences", "cleanup_interval_days", 30)
            self.memory.maintain(cleanup_days)
            
            # Check system resources
            import psutil
            cpu_percent = psutil.cpu_percent()
            memory_percent = psutil.virtual_memory().percent
            disk_usage = psutil.disk_usage(str(self.borg_home)).percent
            
            # Store metrics
░██           ░██░███     ░███ ░██████████ 
                                 ░████   ░████ ░██         
░█████████████  ░██░████████  ░██░██░██ ░██░██ ░██         
░██   ░██   ░██ ░██░██    ░██ ░██░██ ░████ ░██ ░█████████  
░██   ░██   ░██ ░██░██    ░██ ░██░██  ░██  ░██ ░██         
░██   ░██   ░██ ░██░██    ░██ ░██░██       ░██ ░██         
░██   ░██   ░██ ░██░██    ░██ ░██░██       ░██ ░██████████ 
                                                           ",
            
            # Log resource usage
            self.logger.info(f"📊 Resources - CPU: {cpu_percent}%, Memory: {memory_percent}%, Disk: {disk_usage}%")
            
            # Warn on high usage
            if cpu_percent > 80:
                self.logger.warning(f"⚠️ High CPU usage: {cpu_percent}%")
            if memory_percent > 85:
                self.logger.warning(f"⚠️ High memory usage: {memory_percent}%")
            if disk_usage > 90:
                self.logger.warning(f"⚠️ High disk usage: {disk_usage}%")
            
        except Exception as e:
            self.logger.error(f"Maintenance error: {e}")
    
    def process_task(self, task_file_path: str):
        """Process incoming task file"""
        task_file = Path(task_file_path)
        task_start_time = time.time()
        
        try:
            self.logger.info(f"🔄 Processing task: {task_file.name}")
            
            # Read task file
            with open(task_file, 'r') as f:
                content = f.read().strip()
            
            # Parse task (JSON or plain text)
            try:
                task_data = json.loads(content)
                prompt = task_data.get('command', task_data.get('prompt', content))
                context = task_data.get('context', '')
                force_model = task_data.get('ai_model', task_data.get('force_model'))
                priority = task_data.get('priority', 'normal')
                user_id = task_data.get('user', 'anonymous')
            except json.JSONDecodeError:
                # Plain text task
                prompt = content
                context = ''
                force_model = None
                priority = 'normal'
                user_id = 'anonymous'
            
            # Route to AI and process
            response, model_used, cost, metadata = self.ai_router.route_request(
                prompt=prompt,
                context=context,
                force_model=force_model
            )
            
            processing_time = time.time() - task_start_time
            
            # Generate response file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            response_file = self.borg_home / "outbox" / f"response_{timestamp}_{task_file.stem}.json"
            
            response_data = {
                "task_id": task_file.stem,
                "timestamp": datetime.now().isoformat(),
                "user": user_id,
                "priority": priority,
                "original_prompt": prompt,
                "ai_model_used": model_used,
                "processing_time": processing_time,
                "api_cost": cost,
                "response": response,
                "metadata": metadata,
                "borg_session": self.memory.session_id
            }
            
            with open(response_file, 'w') as f:
                json.dump(response_data, f, indent=2)
            
            # Move task to completed
            completed_file = self.borg_home / "completed" / task_file.name
            shutil.move(task_file, completed_file)
            
            # Update statistics
            self._update_task_stats(True, cost, processing_time, model_used)
            
            self.logger.info(
                f"✅ Task completed - Model: {model_used}, "
                f"Cost: ${cost:.4f}, Time: {processing_time:.2f}s"
            )
            
            # Learn from successful task
            self.memory.backend.learn_task_pattern(
                pattern_type="task_completion",
                pattern_data={
                    "prompt_length": len(prompt),
                    "has_context": bool(context),
                    "priority": priority,
                    "user": user_id
                },
                success=True,
                cost=cost,
                execution_time=processing_time,
                ai_model=model_used
            )
            
        except Exception as e:
            processing_time = time.time() - task_start_time
            error_msg = str(e)
            
            self.logger.error(f"❌ Task processing failed: {error_msg}")
            
            # Generate error response
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            error_file = self.borg_home / "errors" / f"error_{timestamp}_{task_file.stem}.json"
            
            error_data = {
                "task_id": task_file.stem,
                "timestamp": datetime.now().isoformat(),
                "error": error_msg,
                "processing_time": processing_time,
                "original_content": content if 'content' in locals() else "Could not read task file"
            }
            
            with open(error_file, 'w') as f:
                json.dump(error_data, f, indent=2)
            
            # Move task to errors
            error_task_file = self.borg_home / "errors" / task_file.name
            try:
                shutil.move(task_file, error_task_file)
            except:
                # If move fails, at least remove the original
                task_file.unlink(missing_ok=True)
            
            # Update error statistics
            self._update_task_stats(False, 0.0, processing_time, "none")
            
            self.error_count += 1
    
    def _update_task_stats(self, success: bool, cost: float, processing_time: float, model: str):
        """Update task processing statistics"""
        current_stats = self.memory.recall("stats", "task_processing", {
            "total_tasks": 0,
            "successful_tasks": 0,
            "total_cost": 0.0,
            "total_time": 0.0,
            "model_usage": {}
        })
        
        current_stats["total_tasks"] += 1
        if success:
            current_stats["successful_tasks"] += 1
        current_stats["total_cost"] += cost
        current_stats["total_time"] += processing_time
        
        # Update model usage
        if model not in current_stats["model_usage"]:
            current_stats["model_usage"][model] = {"count": 0, "cost": 0.0}
        current_stats["model_usage"][model]["count"] += 1
        current_stats["model_usage"][model]["cost"] += cost
        
        self.memory.remember("stats", "task_processing", current_stats, importance=8)
    
    def _signal_handler(self, signum, frame):
        """Handle system signals"""
        self.logger.info(f"🔔 Received signal {signum}")
        self.running = False
    
    def _shutdown(self):
        """Graceful daemon shutdown"""
        self.logger.info("🔄 BORG Daemon shutting down...")
        
        # Save final statistics
        shutdown_stats = {
            "shutdown_time": datetime.now().isoformat(),
            "total_uptime": time.time() - self._start_time if hasattr(self, '_start_time') else 0,
            "final_memory_stats": self.memory.get_stats(),
            "final_ai_stats": self.ai_router.get_session_summary()
        }
        
        self.memory.remember("daemon", "last_shutdown", shutdown_stats, importance=9)
        
        # Perform final maintenance
        self.memory.maintain()
        
        self.logger.info("✅ BORG Daemon shutdown complete")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        return {
            "daemon": {
                "status": "running" if self.running else "stopped",
                "startup_time": self.memory.recall("daemon", "startup_time"),
                "last_heartbeat": self.memory.recall("daemon", "last_heartbeat"),
                "error_count": self.error_count
            },
            "memory": self.memory.get_stats(),
            "ai_router": self.ai_router.get_session_summary(),
            "tasks": self.memory.recall("stats", "task_processing", {}),
            "system": {
                "home_directory": str(self.borg_home),
                "available_ai_models": self.memory.recall("system", "available_ai_models", [])
            }
        }

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="BORG Daemon - Autonomous AI Collective")
    parser.add_argument("--home", default="/opt/borg", help="BORG home directory")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    
    args = parser.parse_args()
    
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Create and start daemon
    daemon = BorgDaemon(args.home)
    daemon._start_time = time.time()
    
    try:
        daemon.start()
    except Exception as e:
        daemon.logger.error(f"Failed to start BORG daemon: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()