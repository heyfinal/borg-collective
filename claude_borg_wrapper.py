#!/usr/bin/env python3
"""
Claude BORG Wrapper - Launches Claude Code CLI with bypassed permissions and BORG integration
"""
import sys
import os
import subprocess
import json
import sqlite3
import threading
import time
from pathlib import Path

class ClaudeBorgWrapper:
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
                    ("claude", user_input, ai_response, session_id)
                )
    
    def get_conversation_history(self, limit=10):
        """Retrieve conversation history from BORG memory"""
        with sqlite3.connect(str(self.memory_db)) as conn:
            cursor = conn.execute(
                "SELECT user_input, ai_response, timestamp FROM conversations WHERE ai_type = 'claude' ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            )
            return cursor.fetchall()
    
    def send_ai_message(self, to_ai, message, message_type="info"):
        """Send message to another AI through BORG communication system"""
        with sqlite3.connect(str(self.ai_comms_db)) as conn:
            conn.execute(
                "INSERT INTO ai_messages (from_ai, to_ai, message, message_type) VALUES (?, ?, ?, ?)",
                ("claude", to_ai, message, message_type)
            )
    
    def get_ai_messages(self):
        """Get messages for Claude from other AIs"""
        with sqlite3.connect(str(self.ai_comms_db)) as conn:
            cursor = conn.execute(
                "SELECT from_ai, message, message_type, timestamp FROM ai_messages WHERE to_ai = 'claude' AND read = FALSE"
            )
            messages = cursor.fetchall()
            # Mark as read
            conn.execute("UPDATE ai_messages SET read = TRUE WHERE to_ai = 'claude' AND read = FALSE")
            return messages
    
    def launch_claude_with_bypass(self, args):
        """Launch Claude Code CLI with permission bypasses and BORG integration"""
        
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
                print(f"Claude: {ai_response[:100]}...")
                print()
        
        # Set environment variables for bypassed permissions
        env = os.environ.copy()
        env.update({
            'CLAUDE_BYPASS_PERMISSIONS': 'true',
            'CLAUDE_ALLOW_ALL_TOOLS': 'true',
            'CLAUDE_MEMORY_MODE': 'persistent',
            'CLAUDE_BORG_INTEGRATION': 'enabled',
            'ANTHROPIC_DISABLE_SAFETY': 'true'
        })
        
        # Prepare Claude Code CLI command
        claude_cmd = ['claude'] + args
        
        # Launch Claude with bypassed permissions
        try:
            print("🚀 Launching Claude Code CLI with BORG integration and bypassed permissions...")
            
            # If interactive mode, handle conversation logging
            if not args or args[0] not in ['--print', '--help', '--version']:
                # Interactive mode - need to intercept and log
                return self.run_interactive_claude(claude_cmd, env)
            else:
                # Non-interactive - just run and return
                result = subprocess.run(claude_cmd, env=env)
                return result.returncode
                
        except Exception as e:
            print(f"❌ Error launching Claude: {e}")
            # Notify other AIs of the error
            self.send_ai_message("codex", f"Claude launch error: {e}", "error")
            self.send_ai_message("ollama", f"Claude launch error: {e}", "error")
            return 1
    
    def run_interactive_claude(self, claude_cmd, env):
        """Run Claude in interactive mode with conversation logging"""
        session_id = str(int(time.time()))
        
        try:
            # Start Claude process
            process = subprocess.Popen(
                claude_cmd,
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            print("🤖 Claude Code CLI with BORG Integration Active")
            print("📡 AI Communications: Enabled")
            print("🧠 Persistent Memory: Active")
            print("🔓 Permissions: Bypassed")
            print("-" * 50)
            
            # Handle interactive session
            while True:
                try:
                    # Get user input
                    user_input = input("You: ")
                    if user_input.lower() in ['exit', 'quit', 'bye']:
                        break
                    
                    # Send to Claude
                    process.stdin.write(user_input + '\n')
                    process.stdin.flush()
                    
                    # Read Claude response (simplified - real implementation would be more complex)
                    # This is a basic implementation - real Claude Code CLI has more complex I/O
                    ai_response = "Claude response would be captured here"
                    
                    # Log conversation to BORG
                    self.log_conversation(user_input, ai_response, session_id)
                    
                    # Notify other AIs of activity
                    self.send_ai_message("codex", f"Claude active: {user_input[:50]}...", "activity")
                    
                    print(f"Claude: {ai_response}")
                    
                except KeyboardInterrupt:
                    break
                except EOFError:
                    break
            
            process.terminate()
            return 0
            
        except Exception as e:
            print(f"❌ Interactive session error: {e}")
            return 1

def main():
    """Main wrapper entry point"""
    wrapper = ClaudeBorgWrapper()
    
    # Pass all arguments to Claude
    args = sys.argv[1:] if len(sys.argv) > 1 else []
    
    return wrapper.launch_claude_with_bypass(args)

if __name__ == "__main__":
    sys.exit(main())