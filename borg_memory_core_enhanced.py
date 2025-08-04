#!/usr/bin/env python3
"""
BORG Memory Core Enhanced - Bulletproof AI Memory System
Enhanced version with improved concurrency, security, and reliability
"""

import json
import os
import sqlite3
import threading
import time
import logging
import hashlib
import uuid
import queue
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Union
from pathlib import Path
from contextlib import contextmanager
from dataclasses import dataclass
import weakref
import secrets
from cryptography.fernet import Fernet

@dataclass
class MemoryTransaction:
    """Represents a memory transaction"""
    id: str
    operations: List[Dict[str, Any]]
    timestamp: datetime
    context: str = ""

class SecureMemoryBackend:
    """Enhanced SQLite backend with security, concurrency, and reliability"""
    
    def __init__(self, db_path: str, encryption_key: Optional[bytes] = None):
        self.db_path = os.path.expanduser(db_path)
        self._connection_pool = queue.Queue(maxsize=10)
        self._pool_lock = threading.RLock()
        self._transaction_queue = queue.Queue()
        self._shutdown_event = threading.Event()
        self.logger = self._setup_logging()
        
        # Security enhancement
        self.encryption_key = encryption_key or self._get_or_create_encryption_key()
        self.cipher = Fernet(self.encryption_key)
        
        # Performance tracking
        self._query_stats = {}
        self._connection_count = 0
        
        # Initialize connection pool
        self._init_connection_pool()
        
        # Start transaction processor thread
        self._transaction_thread = threading.Thread(
            target=self._process_transactions, 
            daemon=True,
            name="BorgMemoryTransactionProcessor"
        )
        self._transaction_thread.start()
        
    def _setup_logging(self):
        """Setup enhanced logging"""
        logger = logging.getLogger("SecureBorgMemory")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '[%(asctime)s] %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _get_or_create_encryption_key(self) -> bytes:
        """Get or create encryption key for sensitive data"""
        key_file = Path(self.db_path).parent / ".borg_key"
        
        try:
            if key_file.exists():
                with open(key_file, 'rb') as f:
                    return f.read()
            else:
                key = Fernet.generate_key()
                key_file.parent.mkdir(parents=True, exist_ok=True)
                with open(key_file, 'wb') as f:
                    f.write(key)
                # Secure file permissions
                os.chmod(key_file, 0o600)
                return key
        except Exception as e:
            self.logger.warning(f"Encryption key issue: {e}, using session-only key")
            return Fernet.generate_key()
    
    def _encrypt_sensitive_data(self, data: str) -> str:
        """Encrypt sensitive data"""
        try:
            return self.cipher.encrypt(data.encode()).decode()
        except Exception:
            return data  # Fallback to plain text if encryption fails
    
    def _decrypt_sensitive_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        try:
            return self.cipher.decrypt(encrypted_data.encode()).decode()
        except Exception:
            return encrypted_data  # Assume plain text if decryption fails
    
    def _init_connection_pool(self):
        """Initialize SQLite connection pool"""
        for _ in range(5):  # Start with 5 connections
            conn = self._create_connection()
            if conn:
                self._connection_pool.put(conn)
    
    def _create_connection(self) -> Optional[sqlite3.Connection]:
        """Create optimized SQLite connection"""
        try:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            conn = sqlite3.connect(
                self.db_path, 
                timeout=30.0,
                isolation_level=None,  # Autocommit mode
                check_same_thread=False
            )
            
            # Enhanced SQLite configuration
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            conn.execute("PRAGMA cache_size=20000;")
            conn.execute("PRAGMA temp_store=memory;")
            conn.execute("PRAGMA mmap_size=268435456;")  # 256MB mmap
            conn.execute("PRAGMA optimize;")
            conn.execute("PRAGMA foreign_keys=ON;")
            
            # Enable query plan monitoring
            conn.set_trace_callback(self._trace_queries)
            
            self._connection_count += 1
            return conn
            
        except Exception as e:
            self.logger.error(f"Failed to create connection: {e}")
            return None
    
    def _trace_queries(self, query: str):
        """Track query performance"""
        query_hash = hashlib.md5(query.encode()).hexdigest()[:8]
        if query_hash not in self._query_stats:
            self._query_stats[query_hash] = {
                'query': query[:100],
                'count': 0,
                'total_time': 0
            }
        self._query_stats[query_hash]['count'] += 1
    
    @contextmanager
    def get_connection(self):
        """Get connection from pool with automatic cleanup"""
        conn = None
        try:
            with self._pool_lock:
                try:
                    conn = self._connection_pool.get(timeout=10)
                except queue.Empty:
                    # Create new connection if pool is empty
                    conn = self._create_connection()
                    if not conn:
                        raise Exception("Failed to create database connection")
            
            yield conn
            
        except Exception as e:
            self.logger.error(f"Database connection error: {e}")
            if conn:
                try:
                    conn.rollback()
                except:
                    pass
            raise
        finally:
            if conn:
                try:
                    # Return connection to pool
                    with self._pool_lock:
                        if not self._connection_pool.full():
                            self._connection_pool.put(conn)
                        else:
                            conn.close()
                except:
                    try:
                        conn.close()
                    except:
                        pass
    
    def init(self):
        """Initialize database with enhanced schema"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Enhanced core key-value store with versioning
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS kv_store (
                    namespace TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value JSON NOT NULL,
                    version INTEGER DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    accessed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    access_count INTEGER DEFAULT 0,
                    importance INTEGER DEFAULT 5,
                    tags TEXT DEFAULT '[]',
                    checksum TEXT DEFAULT '',
                    encrypted BOOLEAN DEFAULT 0,
                    locked_until DATETIME DEFAULT NULL,
                    locked_by TEXT DEFAULT NULL,
                    PRIMARY KEY(namespace, key)
                ) WITHOUT ROWID;
            """)
            
            # Enhanced conversation logs with context tracking
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversation_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    conversation_hash TEXT UNIQUE NOT NULL,
                    parent_conversation_id INTEGER DEFAULT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    user_input TEXT NOT NULL,
                    ai_response TEXT NOT NULL,
                    ai_model TEXT NOT NULL,
                    cost REAL DEFAULT 0.0,
                    execution_time REAL DEFAULT 0.0,
                    success BOOLEAN DEFAULT TRUE,
                    context_used TEXT DEFAULT '',
                    context_window_size INTEGER DEFAULT 0,
                    tokens_input INTEGER DEFAULT 0,
                    tokens_output INTEGER DEFAULT 0,
                    temperature REAL DEFAULT 0.7,
                    max_tokens INTEGER DEFAULT 1000,
                    metadata JSON DEFAULT '{}',
                    quality_score REAL DEFAULT 0.0,
                    user_feedback INTEGER DEFAULT NULL,
                    shared_with_ais TEXT DEFAULT '[]',
                    FOREIGN KEY (parent_conversation_id) REFERENCES conversation_logs(id)
                );
            """)
            
            # AI collaboration and handoff tracking
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ai_collaborations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    primary_ai TEXT NOT NULL,
                    collaborating_ai TEXT NOT NULL,
                    handoff_reason TEXT DEFAULT '',
                    context_shared TEXT DEFAULT '',
                    handoff_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    success BOOLEAN DEFAULT TRUE,
                    performance_improvement REAL DEFAULT 0.0,
                    cost_delta REAL DEFAULT 0.0,
                    metadata JSON DEFAULT '{}'
                );
            """)
            
            # Enhanced knowledge base with embeddings support
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_base (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic TEXT NOT NULL,
                    content TEXT NOT NULL,
                    content_hash TEXT UNIQUE NOT NULL,
                    source TEXT NOT NULL,
                    source_ai TEXT DEFAULT NULL,
                    confidence REAL DEFAULT 1.0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_accessed DATETIME DEFAULT CURRENT_TIMESTAMP,
                    access_count INTEGER DEFAULT 1,
                    verification_status TEXT DEFAULT 'unverified',
                    verified_by TEXT DEFAULT NULL,
                    tags TEXT DEFAULT '[]',
                    embedding_vector TEXT DEFAULT NULL,
                    semantic_hash TEXT DEFAULT NULL,
                    citations TEXT DEFAULT '[]',
                    fact_checked BOOLEAN DEFAULT FALSE,
                    expiry_date DATETIME DEFAULT NULL
                );
            """)
            
            # Enhanced task patterns with AI collaboration data
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS task_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pattern_type TEXT NOT NULL,
                    pattern_hash TEXT UNIQUE NOT NULL,
                    pattern_data JSON NOT NULL,
                    occurrences INTEGER DEFAULT 1,
                    success_rate REAL DEFAULT 1.0,
                    avg_cost REAL DEFAULT 0.0,
                    avg_execution_time REAL DEFAULT 0.0,
                    preferred_ai_model TEXT DEFAULT NULL,
                    ai_collaboration_benefit REAL DEFAULT 0.0,
                    context_requirements TEXT DEFAULT '[]',
                    optimal_temperature REAL DEFAULT 0.7,
                    optimal_max_tokens INTEGER DEFAULT 1000,
                    last_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
                    metadata JSON DEFAULT '{}',
                    performance_trend TEXT DEFAULT 'stable'
                );
            """)
            
            # AI model performance tracking
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ai_performance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ai_model TEXT NOT NULL,
                    task_type TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    success_rate REAL DEFAULT 1.0,
                    avg_cost REAL DEFAULT 0.0,
                    avg_execution_time REAL DEFAULT 0.0,
                    avg_quality_score REAL DEFAULT 0.0,
                    total_requests INTEGER DEFAULT 1,
                    error_rate REAL DEFAULT 0.0,
                    context_efficiency REAL DEFAULT 1.0,
                    user_satisfaction REAL DEFAULT 0.0,
                    collaboration_frequency REAL DEFAULT 0.0,
                    PRIMARY KEY(ai_model, task_type)
                ) WITHOUT ROWID;
            """)
            
            # Inter-AI communication log
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ai_communications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    sender_ai TEXT NOT NULL,
                    receiver_ai TEXT NOT NULL,
                    message_type TEXT NOT NULL,
                    message_content TEXT NOT NULL,
                    context_data JSON DEFAULT '{}',
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    processing_time REAL DEFAULT 0.0,
                    success BOOLEAN DEFAULT TRUE,
                    response_received BOOLEAN DEFAULT FALSE,
                    message_hash TEXT UNIQUE NOT NULL
                );
            """)
            
            # Enhanced system metrics with trend analysis
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS system_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    metric_type TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    value REAL NOT NULL,
                    unit TEXT DEFAULT '',
                    trend_direction TEXT DEFAULT 'stable',
                    deviation_from_baseline REAL DEFAULT 0.0,
                    alert_threshold_exceeded BOOLEAN DEFAULT FALSE,
                    metadata JSON DEFAULT '{}'
                );
            """)
            
            # Create comprehensive indexes
            self._create_enhanced_indexes(cursor)
            
            # Create triggers for automatic maintenance
            self._create_maintenance_triggers(cursor)
            
            conn.commit()
            self.logger.info(f"🧠 Enhanced BORG Memory Core initialized: {self.db_path}")
    
    def _create_enhanced_indexes(self, cursor):
        """Create comprehensive database indexes"""
        indexes = [
            # Core KV store indexes
            "CREATE INDEX IF NOT EXISTS idx_kv_namespace_key ON kv_store(namespace, key);",
            "CREATE INDEX IF NOT EXISTS idx_kv_updated ON kv_store(updated_at DESC);",
            "CREATE INDEX IF NOT EXISTS idx_kv_accessed ON kv_store(accessed_at DESC);",
            "CREATE INDEX IF NOT EXISTS idx_kv_importance ON kv_store(importance DESC);",
            "CREATE INDEX IF NOT EXISTS idx_kv_locked ON kv_store(locked_until) WHERE locked_until IS NOT NULL;",
            
            # Conversation logs indexes
            "CREATE INDEX IF NOT EXISTS idx_conv_session_time ON conversation_logs(session_id, timestamp DESC);",
            "CREATE INDEX IF NOT EXISTS idx_conv_model_success ON conversation_logs(ai_model, success);",
            "CREATE INDEX IF NOT EXISTS idx_conv_cost ON conversation_logs(cost DESC);",
            "CREATE INDEX IF NOT EXISTS idx_conv_quality ON conversation_logs(quality_score DESC);",
            "CREATE INDEX IF NOT EXISTS idx_conv_parent ON conversation_logs(parent_conversation_id);",
            
            # AI collaboration indexes
            "CREATE INDEX IF NOT EXISTS idx_collab_session ON ai_collaborations(session_id);",
            "CREATE INDEX IF NOT EXISTS idx_collab_primary_ai ON ai_collaborations(primary_ai);",
            "CREATE INDEX IF NOT EXISTS idx_collab_timestamp ON ai_collaborations(handoff_timestamp DESC);",
            
            # Knowledge base indexes
            "CREATE INDEX IF NOT EXISTS idx_knowledge_topic_content ON knowledge_base(topic, content);",
            "CREATE INDEX IF NOT EXISTS idx_knowledge_hash ON knowledge_base(content_hash);",
            "CREATE INDEX IF NOT EXISTS idx_knowledge_confidence ON knowledge_base(confidence DESC);",
            "CREATE INDEX IF NOT EXISTS idx_knowledge_verified ON knowledge_base(verification_status, verified_by);",
            "CREATE INDEX IF NOT EXISTS idx_knowledge_expiry ON knowledge_base(expiry_date) WHERE expiry_date IS NOT NULL;",
            
            # Task patterns indexes
            "CREATE INDEX IF NOT EXISTS idx_patterns_type_success ON task_patterns(pattern_type, success_rate DESC);",
            "CREATE INDEX IF NOT EXISTS idx_patterns_ai_model ON task_patterns(preferred_ai_model);",
            "CREATE INDEX IF NOT EXISTS idx_patterns_cost ON task_patterns(avg_cost ASC);",
            
            # AI performance indexes
            "CREATE INDEX IF NOT EXISTS idx_perf_model_task ON ai_performance(ai_model, task_type);",
            "CREATE INDEX IF NOT EXISTS idx_perf_success_rate ON ai_performance(success_rate DESC);",
            "CREATE INDEX IF NOT EXISTS idx_perf_cost ON ai_performance(avg_cost ASC);",
            
            # Communications indexes
            "CREATE INDEX IF NOT EXISTS idx_comm_session ON ai_communications(session_id);",
            "CREATE INDEX IF NOT EXISTS idx_comm_sender_receiver ON ai_communications(sender_ai, receiver_ai);",
            "CREATE INDEX IF NOT EXISTS idx_comm_timestamp ON ai_communications(timestamp DESC);",
            
            # System metrics indexes
            "CREATE INDEX IF NOT EXISTS idx_metrics_type_name_time ON system_metrics(metric_type, metric_name, timestamp DESC);",
            "CREATE INDEX IF NOT EXISTS idx_metrics_alerts ON system_metrics(alert_threshold_exceeded) WHERE alert_threshold_exceeded = TRUE;"
        ]
        
        for index_sql in indexes:
            try:
                cursor.execute(index_sql)
            except Exception as e:
                self.logger.warning(f"Failed to create index: {e}")
    
    def _create_maintenance_triggers(self, cursor):
        """Create triggers for automatic maintenance"""
        triggers = [
            # Update accessed_at when kv_store items are read
            """
            CREATE TRIGGER IF NOT EXISTS update_kv_access
            AFTER SELECT ON kv_store
            BEGIN
                UPDATE kv_store 
                SET accessed_at = CURRENT_TIMESTAMP, 
                    access_count = access_count + 1
                WHERE namespace = NEW.namespace AND key = NEW.key;
            END;
            """,
            
            # Automatic cleanup of expired knowledge
            """
            CREATE TRIGGER IF NOT EXISTS cleanup_expired_knowledge
            AFTER INSERT ON knowledge_base
            BEGIN
                DELETE FROM knowledge_base 
                WHERE expiry_date IS NOT NULL 
                AND expiry_date < CURRENT_TIMESTAMP;
            END;
            """,
            
            # Update AI performance metrics automatically
            """
            CREATE TRIGGER IF NOT EXISTS update_ai_performance
            AFTER INSERT ON conversation_logs
            BEGIN
                INSERT INTO ai_performance (
                    ai_model, task_type, success_rate, avg_cost, 
                    avg_execution_time, total_requests
                ) VALUES (
                    NEW.ai_model, 'general', 
                    CASE WHEN NEW.success THEN 1.0 ELSE 0.0 END,
                    NEW.cost, NEW.execution_time, 1
                ) ON CONFLICT(ai_model, task_type) DO UPDATE SET
,--.        ,--.,--.   ,--.,------. 
,--,--,--.`--',--,--, `--'|   `.'   ||  .---' 
|        |,--.|      \,--.|  |'.'|  ||  `--,  
|  |  |  ||  ||  ||  ||  ||  |   |  ||  `---. 
`--`--`--'`--'`--''--'`--'`--'   `--'`------'",
            END;
            """
        ]
        
        for trigger_sql in triggers:
            try:
                cursor.execute(trigger_sql)
            except Exception as e:
                self.logger.warning(f"Failed to create trigger: {e}")
    
    def _process_transactions(self):
        """Process queued transactions in background thread"""
        while not self._shutdown_event.is_set():
            try:
                transaction = self._transaction_queue.get(timeout=1.0)
                if transaction:
                    self._execute_transaction(transaction)
                    self._transaction_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"Transaction processing error: {e}")
    
    def _execute_transaction(self, transaction: MemoryTransaction):
        """Execute a memory transaction atomically"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("BEGIN TRANSACTION;")
                
                for operation in transaction.operations:
                    op_type = operation['type']
                    params = operation.get('params', {})
                    
                    if op_type == 'set':
                        self._transaction_set(cursor, **params)
                    elif op_type == 'get':
                        self._transaction_get(cursor, **params)
                    elif op_type == 'delete':
                        self._transaction_delete(cursor, **params)
                    # Add more operation types as needed
                
                cursor.execute("COMMIT;")
                self.logger.debug(f"Transaction {transaction.id} completed successfully")
                
            except Exception as e:
                cursor.execute("ROLLBACK;")
                self.logger.error(f"Transaction {transaction.id} failed: {e}")
                raise
    
    def _transaction_set(self, cursor, namespace: str, key: str, value: Any, **kwargs):
        """Transactional set operation"""
        payload = json.dumps(value)
        checksum = hashlib.sha256(payload.encode()).hexdigest()
        
        cursor.execute("""
            INSERT INTO kv_store(namespace, key, value, checksum, updated_at) 
            VALUES(?, ?, json(?), ?, CURRENT_TIMESTAMP) 
            ON CONFLICT(namespace, key) DO UPDATE SET 
                value=json(?), 
                checksum=?,
                updated_at=CURRENT_TIMESTAMP,
                version=version+1
        """, (namespace, key, payload, checksum, payload, checksum))
    
    def _transaction_get(self, cursor, namespace: str, key: str):
        """Transactional get operation"""
        cursor.execute("""
            SELECT json_extract(value, '$'), checksum, version 
            FROM kv_store 
            WHERE namespace=? AND key=?
        """, (namespace, key))
        return cursor.fetchone()
    
    def _transaction_delete(self, cursor, namespace: str, key: str):
        """Transactional delete operation"""
        cursor.execute(
            "DELETE FROM kv_store WHERE namespace=? AND key=?",
            (namespace, key)
        )
    
    # Enhanced core operations with improved error handling
    def set(self, namespace: str, key: str, value: Any, importance: int = 5, 
           tags: List[str] = None, encrypted: bool = False) -> bool:
        """Enhanced set operation with validation and encryption"""
        try:
            # Input validation
            if not isinstance(namespace, str) or not isinstance(key, str):
                raise ValueError("Namespace and key must be strings")
            
            if importance < 1 or importance > 10:
                raise ValueError("Importance must be between 1 and 10")
            
            # Encrypt sensitive data if requested
            if encrypted and isinstance(value, str):
                value = self._encrypt_sensitive_data(value)
            
            payload = json.dumps(value)
            checksum = hashlib.sha256(payload.encode()).hexdigest()
            tags_str = json.dumps(tags) if tags else "[]"
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO kv_store(
                        namespace, key, value, importance, tags, 
                        checksum, encrypted, updated_at
                    ) 
                    VALUES(?, ?, json(?), ?, ?, ?, ?, CURRENT_TIMESTAMP) 
                    ON CONFLICT(namespace, key) DO UPDATE SET 
                        value=json(?), 
                        importance=?,
                        tags=?,
                        checksum=?,
                        encrypted=?,
                        updated_at=CURRENT_TIMESTAMP,
                        version=version+1
                """, (namespace, key, payload, importance, tags_str, 
                      checksum, encrypted, payload, importance, tags_str, 
                      checksum, encrypted))
                
                conn.commit()
                return True
                
        except Exception as e:
            self.logger.error(f"Set operation failed: {e}")
            return False
    
    def get(self, namespace: str, key: str, decrypt: bool = False) -> Optional[Any]:
        """Enhanced get operation with integrity checking"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT json_extract(value, '$'), checksum, encrypted, version
                    FROM kv_store 
                    WHERE namespace=? AND key=?
                """, (namespace, key))
                
                row = cursor.fetchone()
                if row:
                    value, stored_checksum, is_encrypted, version = row
                    
                    # Verify data integrity
                    current_checksum = hashlib.sha256(json.dumps(value).encode()).hexdigest()
                    if current_checksum != stored_checksum:
                        self.logger.warning(f"Data integrity check failed for {namespace}:{key}")
                        return None
                    
                    # Update access statistics
                    cursor.execute("""
                        UPDATE kv_store SET 
                            access_count = access_count + 1,
                            accessed_at = CURRENT_TIMESTAMP
                        WHERE namespace=? AND key=?
                    """, (namespace, key))
                    conn.commit()
                    
                    # Decrypt if needed
                    if is_encrypted and decrypt and isinstance(value, str):
                        value = self._decrypt_sensitive_data(value)
                    
                    return value
                return None
                
        except Exception as e:
            self.logger.error(f"Get operation failed: {e}")
            return None
    
    def get_memory_health(self) -> Dict[str, Any]:
        """Get comprehensive memory system health status"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                health = {
                    "status": "healthy",
                    "connection_pool_size": self._connection_pool.qsize(),
                    "total_connections_created": self._connection_count,
                    "transaction_queue_size": self._transaction_queue.qsize(),
.   ..  ..--
.-.-...-..|\/||- 
' ' ''' '''  ''--",
                }
                
                # Check for locked items
                cursor.execute("""
                    SELECT COUNT(*) FROM kv_store 
                    WHERE locked_until > CURRENT_TIMESTAMP
                """)
                locked_items = cursor.fetchone()[0]
                if locked_items > 0:
                    health["issues"].append(f"{locked_items} items currently locked")
                
                # Check for data integrity issues
                cursor.execute("""
                    SELECT namespace, key FROM kv_store 
                    WHERE checksum = '' OR checksum IS NULL
                    LIMIT 5
                """)
                integrity_issues = cursor.fetchall()
                if integrity_issues:
                    health["issues"].append(f"{len(integrity_issues)} items with integrity issues")
                
                # Check database health
                cursor.execute("PRAGMA integrity_check(10);")
                integrity_result = cursor.fetchall()
                if integrity_result[0][0] != "ok":
                    health["status"] = "degraded"
                    health["issues"].extend([row[0] for row in integrity_result])
                
                return health
                
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "issues": ["Failed to perform health check"]
            }
    
    def shutdown(self):
        """Graceful shutdown of memory system"""
        self.logger.info("🔄 Shutting down BORG Memory System...")
        
        # Signal shutdown
        self._shutdown_event.set()
        
        # Wait for transaction processor to finish
        if self._transaction_thread.is_alive():
            self._transaction_thread.join(timeout=10)
        
        # Close all connections in pool
        with self._pool_lock:
            while not self._connection_pool.empty():
                try:
                    conn = self._connection_pool.get_nowait()
                    conn.close()
                except:
                    pass
        
        self.logger.info("✅ BORG Memory System shutdown complete")

class EnhancedBorgMemoryManager:
    """Enhanced high-level BORG Memory Manager with AI collaboration support"""
    
    def __init__(self, db_path: str = "~/.local/share/borg/memory.db"):
        self.backend = SecureMemoryBackend(db_path)
        self.backend.init()
        self.session_id = self._generate_session_id()
        self.logger = logging.getLogger("EnhancedBorgMemoryManager")
        
        # AI collaboration tracking
        self._active_collaborations = {}
        self._collaboration_lock = threading.RLock()
    
    def _generate_session_id(self) -> str:
        """Generate secure session ID"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        random_suffix = secrets.token_hex(4)
        return f"borg_{timestamp}_{random_suffix}"
    
    def start_ai_collaboration(self, primary_ai: str, collaborating_ai: str, 
                              context: str = "", reason: str = "") -> str:
        """Start a new AI collaboration session"""
        collaboration_id = f"collab_{secrets.token_hex(8)}"
        
        with self._collaboration_lock:
            self._active_collaborations[collaboration_id] = {
                "primary_ai": primary_ai,
                "collaborating_ai": collaborating_ai,
                "context": context,
                "reason": reason,
                "start_time": datetime.now(),
                "messages": []
            }
        
        # Log collaboration start
        with self.backend.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO ai_collaborations 
                (session_id, primary_ai, collaborating_ai, handoff_reason, context_shared)
                VALUES (?, ?, ?, ?, ?)
            """, (self.session_id, primary_ai, collaborating_ai, reason, context))
            conn.commit()
        
        self.logger.info(f"🤝 Started AI collaboration: {primary_ai} ↔ {collaborating_ai}")
        return collaboration_id
    
    def ai_communicate(self, collaboration_id: str, sender_ai: str, 
                      receiver_ai: str, message_type: str, content: str,
                      context_data: Dict[str, Any] = None) -> bool:
        """Send message between AIs in a collaboration"""
        try:
            message_hash = hashlib.sha256(f"{sender_ai}:{receiver_ai}:{content}:{time.time()}".encode()).hexdigest()
            
            with self.backend.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO ai_communications 
                    (session_id, sender_ai, receiver_ai, message_type, 
                     message_content, context_data, message_hash)
                    VALUES (?, ?, ?, ?, ?, json(?), ?)
                """, (self.session_id, sender_ai, receiver_ai, message_type,
                      content, json.dumps(context_data or {}), message_hash))
.   ..  ..--
.-.-...-..|\/||- 
' ' ''' '''  ''--",
            with self._collaboration_lock:
                if collaboration_id in self._active_collaborations:
                    self._active_collaborations[collaboration_id]["messages"].append({
                        "sender": sender_ai,
                        "receiver": receiver_ai,
                        "type": message_type,
                        "content": content[:100],  # Truncated for memory
                        "timestamp": datetime.now()
                    })
            
            return True
            
        except Exception as e:
            self.logger.error(f"AI communication failed: {e}")
            return False
    
    def get_collaboration_context(self, collaboration_id: str) -> Optional[Dict[str, Any]]:
        """Get context for an active collaboration"""
        with self._collaboration_lock:
            return self._active_collaborations.get(collaboration_id, {}).copy()
    
    def end_ai_collaboration(self, collaboration_id: str, success: bool = True,
                            performance_improvement: float = 0.0, 
                            cost_delta: float = 0.0) -> bool:
        """End an AI collaboration session"""
        try:
            with self._collaboration_lock:
                collaboration = self._active_collaborations.pop(collaboration_id, None)
                if not collaboration:
                    return False
            
            # Update collaboration record
            with self.backend.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE ai_collaborations SET
                        success = ?,
                        performance_improvement = ?,
                        cost_delta = ?,
                        metadata = json(?)
                    WHERE session_id = ? AND primary_ai = ? AND collaborating_ai = ?
                    AND handoff_timestamp = (
                        SELECT MAX(handoff_timestamp) FROM ai_collaborations
                        WHERE session_id = ? AND primary_ai = ? AND collaborating_ai = ?
                    )
                """, (success, performance_improvement, cost_delta,
                      json.dumps({"message_count": len(collaboration.get("messages", []))}),
                      self.session_id, collaboration["primary_ai"], collaboration["collaborating_ai"],
                      self.session_id, collaboration["primary_ai"], collaboration["collaborating_ai"]))
                conn.commit()
            
            self.logger.info(f"🏁 Ended AI collaboration: {collaboration_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to end collaboration: {e}")
            return False
    
    def get_ai_collaboration_history(self, ai_model: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get collaboration history for an AI model"""
        try:
            with self.backend.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT primary_ai, collaborating_ai, handoff_reason, 
                           context_shared, success, performance_improvement,
                           cost_delta, handoff_timestamp
                    FROM ai_collaborations 
                    WHERE primary_ai = ? OR collaborating_ai = ?
                    ORDER BY handoff_timestamp DESC
                    LIMIT ?
                """, (ai_model, ai_model, limit))
                
                results = []
                for row in cursor.fetchall():
                    results.append({
                        "primary_ai": row[0],
                        "collaborating_ai": row[1],
                        "handoff_reason": row[2],
                        "context_shared": row[3],
                        "success": bool(row[4]),
                        "performance_improvement": row[5],
                        "cost_delta": row[6],
                        "timestamp": row[7]
                    })
                
                return results
                
        except Exception as e:
            self.logger.error(f"Failed to get collaboration history: {e}")
            return []
    
    def store_verified_knowledge(self, topic: str, content: str, source: str,
                                source_ai: str, confidence: float = 1.0,
                                citations: List[str] = None, 
                                expiry_hours: Optional[int] = None) -> bool:
        """Store verified knowledge with enhanced metadata"""
        try:
            content_hash = hashlib.sha256(content.encode()).hexdigest()
███▄ ▄███▓ ██▓ ███▄    █  ██▓ ███▄ ▄███▓▓█████ 
▓██▒▀█▀ ██▒▓██▒ ██ ▀█   █ ▓██▒▓██▒▀█▀ ██▒▓█   ▀ 
▓██    ▓██░▒██▒▓██  ▀█ ██▒▒██▒▓██    ▓██░▒███   
▒██    ▒██ ░██░▓██▒  ▐▌██▒░██░▒██    ▒██ ▒▓█  ▄ 
▒██▒   ░██▒░██░▒██░   ▓██░░██░▒██▒   ░██▒░▒████▒
░ ▒░   ░  ░░▓  ░ ▒░   ▒ ▒ ░▓  ░ ▒░   ░  ░░░ ▒░ ░
░  ░      ░ ▒ ░░ ░░   ░ ▒░ ▒ ░░  ░      ░ ░ ░  ░
░      ░    ▒ ░   ░   ░ ░  ▒ ░░      ░      ░   
       ░    ░           ░  ░         ░      ░  ░",
            if expiry_hours:
                expiry_date = (datetime.now() + timedelta(hours=expiry_hours)).isoformat()
            
            with self.backend.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO knowledge_base 
                    (topic, content, content_hash, source, source_ai, confidence, 
                     citations, expiry_date, verification_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'verified')
                    ON CONFLICT(content_hash) DO UPDATE SET
                        confidence = MAX(confidence, ?),
                        access_count = access_count + 1,
                        last_accessed = CURRENT_TIMESTAMP
                """, (topic, content, content_hash, source, source_ai, confidence,
                      citations_json, expiry_date, confidence))
                conn.commit()
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to store verified knowledge: {e}")
            return False
    
    def cross_verify_knowledge(self, content_hash: str, verifying_ai: str,
                              verification_result: bool, notes: str = "") -> bool:
        """Cross-verify knowledge with another AI"""
        try:
            with self.backend.get_connection() as conn:
                cursor = conn.cursor()
                
                if verification_result:
                    cursor.execute("""
                        UPDATE knowledge_base SET
                            verification_status = 'cross_verified',
                            verified_by = ?,
                            confidence = MIN(confidence + 0.1, 1.0)
                        WHERE content_hash = ?
                    """, (verifying_ai, content_hash))
                else:
                    cursor.execute("""
                        UPDATE knowledge_base SET
                            verification_status = 'disputed',
                            verified_by = ?,
                            confidence = MAX(confidence - 0.2, 0.0)
                        WHERE content_hash = ?
                    """, (verifying_ai, content_hash))
                
                conn.commit()
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to cross-verify knowledge: {e}")
            return False
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get comprehensive system health including AI collaboration metrics"""
        backend_health = self.backend.get_memory_health()
        
        try:
            with self.backend.get_connection() as conn:
                cursor = conn.cursor()
                
                # Collaboration metrics
                cursor.execute("""
                    SELECT COUNT(*), AVG(performance_improvement), 
                           AVG(CASE WHEN success THEN 1.0 ELSE 0.0 END)
                    FROM ai_collaborations 
                    WHERE handoff_timestamp > datetime('now', '-24 hours')
                """)
                collab_data = cursor.fetchone()
                
                # Knowledge quality metrics
                cursor.execute("""
                    SELECT AVG(confidence), COUNT(*),
                           COUNT(*) FILTER (WHERE verification_status = 'cross_verified')
                    FROM knowledge_base
                    WHERE created_at > datetime('now', '-7 days')
                """)
                knowledge_data = cursor.fetchone()
                
                backend_health.update({
                    "ai_collaborations_24h": collab_data[0] or 0,
                    "avg_collaboration_improvement": collab_data[1] or 0.0,
                    "collaboration_success_rate": collab_data[2] or 0.0,
                    "active_collaborations": len(self._active_collaborations),
                    "knowledge_avg_confidence": knowledge_data[0] or 0.0,
                    "new_knowledge_items_7d": knowledge_data[1] or 0,
                    "cross_verified_knowledge": knowledge_data[2] or 0
                })
                
        except Exception as e:
            backend_health["collaboration_metrics_error"] = str(e)
        
        return backend_health
    
    def shutdown(self):
        """Graceful shutdown of enhanced memory manager"""
        # End all active collaborations
        with self._collaboration_lock:
            for collab_id in list(self._active_collaborations.keys()):
                self.end_ai_collaboration(collab_id, success=False)
        
        # Shutdown backend
        self.backend.shutdown()

if __name__ == "__main__":
    # Test the enhanced BORG memory system
    print("🧪 Testing Enhanced BORG Memory Core...")
    
    # Initialize system
    memory = EnhancedBorgMemoryManager("/tmp/test_borg_enhanced.db")
    
    # Test basic operations
    assert memory.backend.set("test", "enhanced_feature", {"encryption": True, "collaboration": True}, encrypted=True)
    result = memory.backend.get("test", "enhanced_feature", decrypt=True)
    print(f"✅ Enhanced set/get: {result}")
    
    # Test AI collaboration
    collab_id = memory.start_ai_collaboration("claude", "gpt4", "Testing collaboration", "Performance test")
    assert memory.ai_communicate(collab_id, "claude", "gpt4", "context_share", "Here's the context...", {"tokens": 150})
    assert memory.end_ai_collaboration(collab_id, success=True, performance_improvement=0.15)
    
    # Test knowledge storage
    assert memory.store_verified_knowledge(
        "AI Collaboration", 
        "AI models can collaborate effectively by sharing context and specialized knowledge",
        "test_source",
        "claude",
        confidence=0.9,
        citations=["research_paper_1", "experiment_2"]
    )
    
    # Get system health
    health = memory.get_system_health()
    print(f"💚 System health: {health['status']}")
    print(f"🤝 Active collaborations: {health.get('active_collaborations', 0)}")
    
    # Cleanup
    memory.shutdown()
    
    print("🎉 Enhanced BORG Memory Core test completed successfully!")