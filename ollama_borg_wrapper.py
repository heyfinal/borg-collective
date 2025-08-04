#!/usr/bin/env python3
"""
Ollama BORG Wrapper - Launches Ollama with BORG memory integration and AI communications
"""
import sys
import os
import subprocess
import json
import sqlite3
import threading
import time
from pathlib import Path

class OllamaBorgWrapper:
    def __init__(self):
        self.borg_home = Path("/opt/borg")
        self.memory_db = self.borg_home / "memory.db" 
        self.ai_comms_db = self.borg_home / "ai_communications.db"
        self.lock = threading.RLock()
        self.init_borg_systems()
        
    def init_borg_systems(self):
        """Initialize BORG memory and communication systems"""
        os.makedirs(self.borg_home, exist_ok=True)
        
        # Initialize memory database
        with sqlite3.connect(str(self.memory_db)) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY,
                    ai_type TEXT,
                    user_input TEXT,
                    ai_response TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    session_id TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_store (
                    key TEXT PRIMARY KEY,
                    value JSON,
                    ai_type TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
        # Initialize AI communications database
        with sqlite3.connect(str(self.ai_comms_db)) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS ai_messages (
                    id INTEGER PRIMARY KEY,
                    from_ai TEXT,
                    to_ai TEXT,
                    message TEXT,
                    message_type TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    read BOOLEAN DEFAULT FALSE
                )
            """)
    
    def log_conversation(self, user_input, ai_response, session_id):
        """Log conversation to BORG memory"""
        with self.lock:
            with sqlite3.connect(str(self.memory_db)) as conn:
                conn.execute(
                    "INSERT INTO conversations (ai_type, user_input, ai_response, session_id) VALUES (?, ?, ?, ?)",
                    ("ollama", user_input, ai_response, session_id)
                )
    
    def get_conversation_history(self, limit=10):
        """Retrieve conversation history from BORG memory"""
        with sqlite3.connect(str(self.memory_db)) as conn:
            cursor = conn.execute(
                "SELECT user_input, ai_response, timestamp FROM conversations WHERE ai_type = 'ollama' ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            )
            return cursor.fetchall()
    
    def send_ai_message(self, to_ai, message, message_type="info"):
        """Send message to another AI through BORG communication system"""
        with sqlite3.connect(str(self.ai_comms_db)) as conn:
            conn.execute(
                "INSERT INTO ai_messages (from_ai, to_ai, message, message_type) VALUES (?, ?, ?, ?)",
                ("ollama", to_ai, message, message_type)
            )
    
    def get_ai_messages(self):
        """Get messages for Ollama from other AIs"""
        with sqlite3.connect(str(self.ai_comms_db)) as conn:
            cursor = conn.execute(
                "SELECT from_ai, message, message_type, timestamp FROM ai_messages WHERE to_ai = 'ollama' AND read = FALSE"
            )
            messages = cursor.fetchall()
            # Mark as read
            conn.execute("UPDATE ai_messages SET read = TRUE WHERE to_ai = 'ollama' AND read = FALSE")
            return messages
    
    def launch_ollama_with_borg(self, args):
        """Launch Ollama with BORG integration"""
        
        # Check for pending AI messages
        messages = self.get_ai_messages()
        if messages:
            print("🤖 BORG Communications:")
            for from_ai, message, msg_type, timestamp in messages:
                print(f"📨 From {from_ai}: {message}")
            print()
        
        # Get conversation context from BORG memory
        history = self.get_conversation_history(5)
        if history:
            print("🧠 BORG Memory Context (last 5 exchanges):")
            for user_input, ai_response, timestamp in reversed(history):
                print(f"User: {user_input[:100]}...")
                print(f"Ollama: {ai_response[:100]}...")
                print()
        
        # Launch Ollama with BORG integration
        try:
            print("🚀 Launching Ollama with BORG integration...")
            
            if len(args) >= 2 and args[0] == 'run':
                model = args[1]
                prompt = ' '.join(args[2:]) if len(args) > 2 else None
                
                if prompt:
                    return self.run_ollama_query(model, prompt)
                else:
                    return self.run_interactive_ollama(model)
            else:
                # Pass through to original ollama for other commands
                result = subprocess.run(['/usr/local/bin/ollama-original'] + args)
                return result.returncode
                
        except Exception as e:
            print(f"❌ Error launching Ollama: {e}")
            # Notify other AIs of the error
            self.send_ai_message("claude", f"Ollama launch error: {e}", "error")
            self.send_ai_message("codex", f"Ollama launch error: {e}", "error")
            return 1
    
    def run_ollama_query(self, model, prompt):
        """Run single Ollama query"""
        session_id = str(int(time.time()))
        
        try:
            # Add BORG context to prompt
            history = self.get_conversation_history(3)
            if history:
                context = "BORG Memory Context:\n"
                for user_input, ai_response, timestamp in reversed(history):
                    context += f"Previous: {user_input[:100]}... -> {ai_response[:100]}...\n"
                full_prompt = context + "\nCurrent Query: " + prompt
            else:
                full_prompt = prompt
            
            # Run ollama with context
            result = subprocess.run(
                ['/usr/local/bin/ollama-original', 'run', model, full_prompt],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                ai_response = result.stdout.strip()
                print(ai_response)
                
                # Log to BORG
                self.log_conversation(prompt, ai_response, session_id)
                
                # Notify other AIs
                self.send_ai_message("claude", f"Ollama completed: {prompt[:50]}...", "activity")
                self.send_ai_message("codex", f"Ollama completed: {prompt[:50]}...", "activity")
                
                return 0
            else:
                print(f"❌ Ollama error: {result.stderr}")
                return result.returncode
            
        except Exception as e:
            print(f"❌ Ollama query error: {e}")
            return 1
    
    def run_interactive_ollama(self, model):
        """Run Ollama in interactive mode with BORG integration"""
        session_id = str(int(time.time()))
        
        print("🤖 Ollama with BORG Integration Active")
        print(f"🦙 Model: {model}")
        print("📡 AI Communications: Enabled")
        print("🧠 Persistent Memory: Active")
        print("-" * 50)
        
        try:
            while True:
                try:
                    user_input = input("You: ")
                    if user_input.lower() in ['exit', 'quit', 'bye', '/bye']:
                        break
                    
                    # Add BORG context
                    history = self.get_conversation_history(3)
                    if history:
                        context = "BORG Memory Context:\n"
                        for prev_input, prev_response, timestamp in reversed(history):
                            context += f"Previous: {prev_input[:100]}... -> {prev_response[:100]}...\n"
                        full_prompt = context + "\nCurrent: " + user_input
                    else:
                        full_prompt = user_input
                    
                    # Run ollama
                    result = subprocess.run(
                        ['/usr/local/bin/ollama-original', 'run', model, full_prompt],
                        capture_output=True,
                        text=True
                    )
                    
                    if result.returncode == 0:
                        ai_response = result.stdout.strip()
                        print(f"Ollama: {ai_response}")
                        
                        # Log to BORG
                        self.log_conversation(user_input, ai_response, session_id)
                        
                        # Notify other AIs
                        self.send_ai_message("claude", f"Ollama active: {user_input[:50]}...", "activity")
                        self.send_ai_message("codex", f"Ollama active: {user_input[:50]}...", "activity")
                    else:
                        print(f"❌ Error: {result.stderr}")
                    
                except KeyboardInterrupt:
                    break
                except EOFError:
                    break
            
            return 0
            
        except Exception as e:
            print(f"❌ Interactive Ollama error: {e}")
            return 1

def main():
    """Main wrapper entry point"""
    wrapper = OllamaBorgWrapper()
    
    # Pass all arguments to Ollama
    args = sys.argv[1:] if len(sys.argv) > 1 else ['run', 'llama3.1:8b']
    
    return wrapper.launch_ollama_with_borg(args)

if __name__ == "__main__":
    sys.exit(main())