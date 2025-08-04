#!/usr/bin/env python3
"""
BORG Memory Core - Advanced AI Memory System
Merging the best of AI Memory Nexus with enhanced miniME features
"""

import json
import os
import sqlite3
import threading
import time
import logging
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import uuid

class BorgMemoryBackend:
    """Advanced SQLite backend with JSON1 extension and enhanced features"""
    
    def __init__(self, db_path: str):
        self.db_path = os.path.expanduser(db_path)
        self._lock = threading.RLock()
        self._conn = None
        self.logger = self._setup_logging()
        
    def _setup_logging(self):
        """Setup logging for memory operations"""
        logger = logging.getLogger("BorgMemory")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('[%(asctime)s] %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def init(self):
        """Initialize the SQLite database with advanced schema"""
        with self._lock:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
            
            # Enable advanced SQLite features
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA foreign_keys=ON;")
            self._conn.execute("PRAGMA synchronous=NORMAL;")
            self._conn.execute("PRAGMA cache_size=10000;")
            self._conn.execute("PRAGMA temp_store=memory;")
            
            # Core key-value store with namespaces
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS kv_store (
                    namespace TEXT,
                    key TEXT,
                    value JSON,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    access_count INTEGER DEFAULT 0,
                    importance INTEGER DEFAULT 5,
                    tags TEXT,
                    PRIMARY KEY(namespace, key)
                ) WITHOUT ROWID;
            """)
            
            # Enhanced conversation logs with AI routing info
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS conversation_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    conversation_hash TEXT UNIQUE,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    user_input TEXT,
                    ai_response TEXT,
                    ai_model TEXT,
                    cost REAL DEFAULT 0.0,
                    execution_time REAL DEFAULT 0.0,
                    success BOOLEAN DEFAULT TRUE,
                    context_used TEXT,
                    tokens_input INTEGER DEFAULT 0,
                    tokens_output INTEGER DEFAULT 0,
                    metadata JSON
                );
            """)
            
            # Knowledge extraction and learning
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_base (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic TEXT,
                    content TEXT,
                    source TEXT,
                    confidence REAL DEFAULT 1.0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_accessed DATETIME DEFAULT CURRENT_TIMESTAMP,
                    access_count INTEGER DEFAULT 1,
                    verification_status TEXT DEFAULT 'unverified',
                    tags TEXT,
                    embedding_vector TEXT
                );
            """)
            
            # Task execution patterns and learning
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS task_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pattern_type TEXT,
                    pattern_hash TEXT UNIQUE,
                    pattern_data JSON,
                    occurrences INTEGER DEFAULT 1,
                    success_rate REAL DEFAULT 1.0,
                    avg_cost REAL DEFAULT 0.0,
                    avg_execution_time REAL DEFAULT 0.0,
                    preferred_ai_model TEXT,
                    last_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
                    metadata JSON
                );
            """)
            
            # Research and intelligence logs
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS research_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    research_type TEXT,
                    query TEXT,
                    results JSON,
                    source TEXT,
                    quality_score REAL DEFAULT 0.0,
                    tags TEXT
                );
            """)
            
            # System performance and health metrics
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS system_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    metric_type TEXT,
                    metric_name TEXT,
                    value REAL,
                    unit TEXT,
                    metadata JSON
                );
            """)
            
            # User preferences and adaptive settings
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS adaptive_preferences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT,
                    preference_key TEXT,
                    value JSON,
                    confidence REAL DEFAULT 1.0,
                    learn_count INTEGER DEFAULT 1,
                    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(category, preference_key)
                );
            """)
            
            # Create performance indexes
            self._create_indexes()
            
            self._conn.commit()
            self.logger.info(f"🧠 BORG Memory Core initialized: {self.db_path}")
    
    def _create_indexes(self):
        """Create database indexes for performance"""
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_kv_namespace ON kv_store(namespace);",
            "CREATE INDEX IF NOT EXISTS idx_kv_updated ON kv_store(updated_at);",
            "CREATE INDEX IF NOT EXISTS idx_conv_session ON conversation_logs(session_id);",
            "CREATE INDEX IF NOT EXISTS idx_conv_model ON conversation_logs(ai_model);",
            "CREATE INDEX IF NOT EXISTS idx_conv_timestamp ON conversation_logs(timestamp);",
            "CREATE INDEX IF NOT EXISTS idx_knowledge_topic ON knowledge_base(topic);",
            "CREATE INDEX IF NOT EXISTS idx_knowledge_access ON knowledge_base(last_accessed);",
            "CREATE INDEX IF NOT EXISTS idx_patterns_type ON task_patterns(pattern_type);",
            "CREATE INDEX IF NOT EXISTS idx_patterns_success ON task_patterns(success_rate);",
            "CREATE INDEX IF NOT EXISTS idx_research_type ON research_logs(research_type);",
            "CREATE INDEX IF NOT EXISTS idx_metrics_type ON system_metrics(metric_type, metric_name);",
            "CREATE INDEX IF NOT EXISTS idx_prefs_category ON adaptive_preferences(category);"
        ]
        
        for index_sql in indexes:
            self._conn.execute(index_sql)
    
    # Core Key-Value Operations (from Nexus)
    def set(self, namespace: str, key: str, value, importance: int = 5, tags: List[str] = None):
        """Set value with enhanced metadata"""
        payload = json.dumps(value)
        tags_str = json.dumps(tags) if tags else "[]"
        
        with self._lock:
            cursor = self._conn.cursor()
            cursor.execute("""
                INSERT INTO kv_store(namespace, key, value, importance, tags) 
                VALUES(?, ?, json(?), ?, ?) 
                ON CONFLICT(namespace, key) DO UPDATE SET 
                    value=json(?), 
                    updated_at=CURRENT_TIMESTAMP,
                    importance=?,
                    tags=?
            """, (namespace, key, payload, importance, tags_str, payload, importance, tags_str))
            self._conn.commit()
    
    def get(self, namespace: str, key: str):
        """Get value and update access statistics"""
        with self._lock:
            cursor = self._conn.cursor()
            cursor.execute("""
                SELECT json_extract(value, '$') FROM kv_store 
                WHERE namespace=? AND key=?
            """, (namespace, key))
            
            row = cursor.fetchone()
            if row:
                # Update access count
                cursor.execute("""
                    UPDATE kv_store SET 
                        access_count = access_count + 1,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE namespace=? AND key=?
                """, (namespace, key))
                self._conn.commit()
                return row[0]
            return None
    
    def delete(self, namespace: str, key: str):
        """Delete key-value pair"""
        with self._lock:
            self._conn.execute(
                "DELETE FROM kv_store WHERE namespace=? AND key=?",
                (namespace, key)
            )
            self._conn.commit()
    
    def scan(self, namespace: str, limit: int = None):
        """Scan namespace with optional limit"""
        with self._lock:
            cursor = self._conn.cursor()
            sql = """
                SELECT key, json_extract(value, '$'), importance, access_count
                FROM kv_store WHERE namespace=? 
                ORDER BY importance DESC, access_count DESC
            """
            params = (namespace,)
            
            if limit:
                sql += " LIMIT ?"
                params = (namespace, limit)
                
            cursor.execute(sql, params)
            for key, value, importance, access_count in cursor.fetchall():
                yield key, value, {"importance": importance, "access_count": access_count}
    
    # Enhanced Conversation Logging
░██           ░██░███     ░███ ░██████████ 
                                 ░████   ░████ ░██         
░█████████████  ░██░████████  ░██░██░██ ░██░██ ░██         
░██   ░██   ░██ ░██░██    ░██ ░██░██ ░████ ░██ ░█████████  
░██   ░██   ░██ ░██░██    ░██ ░██░██  ░██  ░██ ░██         
░██   ░██   ░██ ░██░██    ░██ ░██░██       ░██ ░██         
░██   ░██   ░██ ░██░██    ░██ ░██░██       ░██ ░██████████ 
                                                           ",
                        metadata: Dict[str, Any] = None):
        """Log conversation with comprehensive metadata"""
        
        # Generate conversation hash for deduplication
        conv_hash = hashlib.sha256(f"{user_input}:{ai_model}:{ai_response[:100]}".encode()).hexdigest()
        
        metadata_json = json.dumps(metadata or {})
        
        with self._lock:
            try:
                self._conn.execute("""
                    INSERT INTO conversation_logs 
                    (session_id, conversation_hash, user_input, ai_response, ai_model, 
                     cost, execution_time, success, context_used, tokens_input, 
                     tokens_output, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, json(?))
                """, (session_id, conv_hash, user_input, ai_response, ai_model,
                      cost, execution_time, success, context_used, tokens_input,
.    ..---.
          o         o  |\  /||    
.--.--.   .  .--.   .  | \/ ||--- 
|  |  |   |  |  |   |  |    ||    
'  '  `--' `-'  `--' `-'    ''---'",
                # Extract knowledge if successful
                if success and ai_response:
                    self._extract_knowledge(user_input, ai_response, ai_model)
                    
            except sqlite3.IntegrityError:
                # Duplicate conversation, update existing
                self._conn.execute("""
                    UPDATE conversation_logs SET
                        timestamp = CURRENT_TIMESTAMP,
                        cost = cost + ?,
                        metadata = json(?)
                    WHERE conversation_hash = ?
                """, (cost, metadata_json, conv_hash))
                self._conn.commit()
    
    def _extract_knowledge(self, user_input: str, ai_response: str, source: str):
        """Extract and store knowledge from successful conversations"""
        # Simple knowledge extraction - can be enhanced with NLP
        if len(ai_response) > 100:  # Only extract from substantial responses
            # Extract topic from user input
            topic = user_input[:50].replace('?', '').replace('what is', '').strip()
            
            if topic:
                self.store_knowledge(
                    topic=topic,
                    content=ai_response[:500],  # First 500 chars
                    source=f"conversation_{source}",
                    confidence=0.8
                )
    
    # Knowledge Management
    def store_knowledge(self, topic: str, content: str, source: str, 
                       confidence: float = 1.0, tags: List[str] = None):
        """Store extracted or researched knowledge"""
        tags_str = json.dumps(tags) if tags else "[]"
        
        with self._lock:
            self._conn.execute("""
                INSERT INTO knowledge_base 
                (topic, content, source, confidence, tags)
                VALUES (?, ?, ?, ?, ?)
            """, (topic, content, source, confidence, tags_str))
            self._conn.commit()
    
    def search_knowledge(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search knowledge base"""
        with self._lock:
            cursor = self._conn.cursor()
            cursor.execute("""
                SELECT topic, content, source, confidence, access_count
                FROM knowledge_base 
                WHERE topic LIKE ? OR content LIKE ?
                ORDER BY confidence DESC, access_count DESC
                LIMIT ?
            """, (f"%{query}%", f"%{query}%", limit))
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    "topic": row[0],
                    "content": row[1],
                    "source": row[2],
                    "confidence": row[3],
                    "access_count": row[4]
                })
                
                # Update access count
                cursor.execute("""
                    UPDATE knowledge_base SET 
                        access_count = access_count + 1,
                        last_accessed = CURRENT_TIMESTAMP
                    WHERE topic = ?
                """, (row[0],))
            
            self._conn.commit()
            return results
    
    # Pattern Learning
    def learn_task_pattern(self, pattern_type: str, pattern_data: Dict[str, Any], 
                          success: bool, cost: float, execution_time: float, 
                          ai_model: str):
        """Learn from task execution patterns"""
        pattern_json = json.dumps(pattern_data)
        pattern_hash = hashlib.md5(f"{pattern_type}:{pattern_json}".encode()).hexdigest()
        
        with self._lock:
            cursor = self._conn.cursor()
            
            # Check if pattern exists
            cursor.execute("""
                SELECT occurrences, success_rate, avg_cost, avg_execution_time
                FROM task_patterns WHERE pattern_hash = ?
            """, (pattern_hash,))
            
            existing = cursor.fetchone()
            
            if existing:
                # Update existing pattern
                occurrences, old_success_rate, old_avg_cost, old_avg_time = existing
                new_occurrences = occurrences + 1
                
                # Calculate new averages
                new_success_rate = ((old_success_rate * occurrences) + (1.0 if success else 0.0)) / new_occurrences
                new_avg_cost = ((old_avg_cost * occurrences) + cost) / new_occurrences
                new_avg_time = ((old_avg_time * occurrences) + execution_time) / new_occurrences
                
                cursor.execute("""
d8,            d8,                     
               `8P            `8P                      
                                                       
  88bd8b,d88b   88b  88bd88b   88b  88bd8b,d88b  d8888b
  88P'`?8P'?8b  88P  88P' ?8b  88P  88P'`?8P'?8bd8b_,dP
 d88  d88  88P d88  d88   88P d88  d88  d88  88P88b    
d88' d88'  88bd88' d88'   88bd88' d88' d88'  88b`?888P'"
}






                   o8o               o8o  ooo        ooooo oooooooooooo 
                   `"'               `"'  `88.       .888' `888'     `8 
ooo. .oo.  .oo.   oooo  ooo. .oo.   oooo   888b     d'888   888         
`888P"Y88bP"Y88b  `888  `888P"Y88b  `888   8 Y88. .P  888   888oooo8    
 888   888   888   888   888   888   888   8  `888'   888   888    "    
 888   888   888   888   888   888   888   8    Y     888   888       o 
o888o o888o o888o o888o o888o o888o o888o o8o        o888o o888ooooood8
                        avg_cost = ?,
                        avg_execution_time = ?,
                        preferred_ai_model = ?,
                        last_seen = CURRENT_TIMESTAMP
                    WHERE pattern_hash = ?
                """, (new_occurrences, new_success_rate, new_avg_cost, 
                      new_avg_time, ai_model, pattern_hash))
            else:
                # Insert new pattern
                cursor.execute("""
                    INSERT INTO task_patterns 
                    (pattern_type, pattern_hash, pattern_data, success_rate, 
                     avg_cost, avg_execution_time, preferred_ai_model)
                    VALUES (?, ?, json(?), ?, ?, ?, ?)
                """, (pattern_type, pattern_hash, pattern_json, 
                      1.0 if success else 0.0, cost, execution_time, ai_model))
            
            self._conn.commit()
    
    def get_best_ai_for_pattern(self, pattern_type: str, pattern_data: Dict[str, Any]) -> Optional[str]:
88               88  88b           d88  88888888888  
                    ""               ""  888b         d888  88           
                                         88`8b       d8'88  88           
88,dPYba,,adPYba,   88  8b,dPPYba,   88  88 `8b     d8' 88  88aaaaa      
88P'   "88"    "8a  88  88P'   `"8a  88  88  `8b   d8'  88  88"""""      
88      88      88  88  88       88  88  88   `8b d8'   88  88           
88      88      88  88  88       88  88  88    `888'    88  88           
88      88      88  88  88       88  88  88     `8'     88  88888888888",
        with self._lock:
            cursor = self._conn.cursor()
            cursor.execute("""
                SELECT preferred_ai_model, success_rate, avg_cost
                FROM task_patterns 
                WHERE pattern_type = ? AND occurrences >= 3
                ORDER BY success_rate DESC, avg_cost ASC
                LIMIT 1
            """, (pattern_type,))
            
            result = cursor.fetchone()
            return result[0] if result else None
    
    # System Metrics
    def record_metric(self, metric_type: str, metric_name: str, value: float, 
                     unit: str = "", metadata: Dict[str, Any] = None):
        """Record system performance metrics"""
        metadata_json = json.dumps(metadata or {})
        
        with self._lock:
            self._conn.execute("""
                INSERT INTO system_metrics 
                (metric_type, metric_name, value, unit, metadata)
                VALUES (?, ?, ?, ?, json(?))
            """, (metric_type, metric_name, value, unit, metadata_json))
            self._conn.commit()
    
    # Research Logging
    def log_research(self, session_id: str, research_type: str, query: str, 
                    results: Dict[str, Any], source: str, quality_score: float = 0.0,
                    tags: List[str] = None):
        """Log research activities"""
        results_json = json.dumps(results)
        tags_str = json.dumps(tags) if tags else "[]"
        
        with self._lock:
            self._conn.execute("""
                INSERT INTO research_logs 
                (session_id, research_type, query, results, source, quality_score, tags)
                VALUES (?, ?, ?, json(?), ?, ?, ?)
            """, (session_id, research_type, query, results_json, source, quality_score, tags_str))
            self._conn.commit()
    
    # Adaptive Preferences
    def learn_preference(self, category: str, key: str, value: Any, confidence: float = 1.0):
        """Learn and adapt user preferences"""
        value_json = json.dumps(value)
        
        with self._lock:
            cursor = self._conn.cursor()
            cursor.execute("""
                INSERT INTO adaptive_preferences (category, preference_key, value, confidence)
                VALUES (?, ?, json(?), ?)
                ON CONFLICT(category, preference_key) DO UPDATE SET
                    value = json(?),
                    confidence = (confidence + ?) / 2,
                    learn_count = learn_count + 1,
                    last_updated = CURRENT_TIMESTAMP
            """, (category, key, value_json, confidence, value_json, confidence))
            self._conn.commit()
    
    def get_preference(self, category: str, key: str, default: Any = None):
        """Get learned preference"""
        with self._lock:
            cursor = self._conn.cursor()
            cursor.execute("""
                SELECT json_extract(value, '$'), confidence 
                FROM adaptive_preferences 
                WHERE category = ? AND preference_key = ?
            """, (category, key))
            
            result = cursor.fetchone()
            if result and result[1] > 0.5:  # Only return if confidence > 0.5
                return result[0]
            return default
    
    # Cleanup and Maintenance
    def cleanup(self, days: int = 30):
        """Clean up old data"""
        cutoff = datetime.now() - timedelta(days=days)
        cutoff_str = cutoff.isoformat()
        
        with self._lock:
            # Clean old conversations with low importance
            self._conn.execute("""
                DELETE FROM conversation_logs 
                WHERE timestamp < ? AND success = 0
            """, (cutoff_str,))
            
            # Clean old research logs
            self._conn.execute("""
                DELETE FROM research_logs 
                WHERE timestamp < ? AND quality_score < 0.3
            """, (cutoff_str,))
            
            # Clean old metrics
            self._conn.execute("""
                DELETE FROM system_metrics 
                WHERE timestamp < ?
            """, (cutoff_str,))
            
            # Clean unused knowledge
            self._conn.execute("""
                DELETE FROM knowledge_base 
                WHERE last_accessed < ? AND access_count < 2 AND confidence < 0.5
            """, (cutoff_str,))
            
            self._conn.commit()
            
        self.logger.info(f"🧹 BORG Memory cleanup completed for data older than {days} days")
    
    # Statistics and Analytics
    def get_memory_stats(self) -> Dict[str, Any]:
        """Get comprehensive memory statistics"""
        with self._lock:
            cursor = self._conn.cursor()
            
            stats = {}
            
            # Basic counts
            for table in ['kv_store', 'conversation_logs', 'knowledge_base', 'task_patterns']:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                stats[f"{table}_count"] = cursor.fetchone()[0]
            
            # Cost analysis
            cursor.execute("SELECT SUM(cost), AVG(cost) FROM conversation_logs")
            cost_data = cursor.fetchone()
            stats['total_cost'] = cost_data[0] or 0.0
            stats['avg_cost_per_conversation'] = cost_data[1] or 0.0
            
            # AI model usage
            cursor.execute("""
                SELECT ai_model, COUNT(*), SUM(cost), AVG(success)
                FROM conversation_logs 
                GROUP BY ai_model
            """)
            
            model_stats = {}
            for row in cursor.fetchall():
                model, count, total_cost, success_rate = row
                model_stats[model] = {
                    "usage_count": count,
                    "total_cost": total_cost or 0.0,
                    "success_rate": success_rate or 0.0
                }
            stats['ai_model_usage'] = model_stats
            
            # Knowledge quality
            cursor.execute("""
                SELECT AVG(confidence), COUNT(*)
                FROM knowledge_base 
                WHERE access_count > 0
            """)
            knowledge_data = cursor.fetchone()
            stats['avg_knowledge_confidence'] = knowledge_data[0] or 0.0
            stats['active_knowledge_items'] = knowledge_data[1] or 0
            
            return stats

class BorgMemoryManager:
    """High-level BORG Memory Manager"""
    
    def __init__(self, db_path: str = "~/.local/share/borg/memory.db"):
        self.backend = BorgMemoryBackend(db_path)
        self.backend.init()
        self.session_id = self._generate_session_id()
        self.logger = logging.getLogger("BorgMemoryManager")
    
    def _generate_session_id(self) -> str:
        """Generate unique session ID"""
        return f"borg_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
    
    # Convenience methods for common operations
    def remember(self, namespace: str, key: str, value: Any, importance: int = 5):
        """Remember something in a namespace"""
        self.backend.set(namespace, key, value, importance)
    
    def recall(self, namespace: str, key: str, default: Any = None):
        """Recall something from memory"""
        result = self.backend.get(namespace, key)
        return result if result is not None else default
    
    def forget(self, namespace: str, key: str):
        """Forget something"""
        self.backend.delete(namespace, key)
    
    def log_ai_interaction(self, user_input: str, ai_response: str, ai_model: str,
                          cost: float = 0.0, execution_time: float = 0.0,
                          success: bool = True, metadata: Dict[str, Any] = None):
        """Log an AI interaction"""
        self.backend.log_conversation(
            self.session_id, user_input, ai_response, ai_model,
            cost, execution_time, success, "", 0, 0, metadata
        )
    
    def search_memory(self, query: str, namespace: str = None) -> List[Dict[str, Any]]:
        """Search across memory"""
        if namespace:
            # Search in specific namespace
            results = []
            for key, value, metadata in self.backend.scan(namespace):
                if query.lower() in str(value).lower():
                    results.append({
                        "namespace": namespace,
                        "key": key,
                        "value": value,
                        "metadata": metadata
                    })
            return results
        else:
            # Search knowledge base
            return self.backend.search_knowledge(query)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get memory system statistics"""
        return self.backend.get_memory_stats()
    
    def maintain(self, cleanup_days: int = 30):
        """Maintain memory system"""
        self.backend.cleanup(cleanup_days)

if __name__ == "__main__":
    # Test the BORG memory system
    borg = BorgMemoryManager()
    
    # Test basic operations
    borg.remember("preferences", "ai_model", "claude", importance=9)
    borg.remember("directives", "primary_goal", "Assist user with maximum efficiency")
    
    # Test AI interaction logging
    borg.log_ai_interaction(
        "What is Python?",
        "Python is a high-level programming language...",
        "claude",
        cost=0.003,
        execution_time=2.5,
        success=True
    )
    
    # Test search
    results = borg.search_memory("Python")
    print(f"Search results: {len(results)}")
    
    # Get stats
    stats = borg.get_stats()
    print(f"Memory stats: {stats}")
    
    print("🤖 BORG Memory Core test completed successfully!")