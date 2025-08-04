#!/usr/bin/env python3
"""
BORG CLI - Command Line Interface for BORG Collective
Management and monitoring tools for the BORG system
"""

# Activate virtual environment if available
import sys
import os
venv_path = "/opt/borg/venv/bin/python3"
if os.path.exists(venv_path) and sys.executable != venv_path:
    os.execv(venv_path, [venv_path] + sys.argv)

import argparse
import json
import os
import sys
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List

# ASCII Banner
BANNER = '''
                                                                    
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
                                                                    
                        BORG Collective CLI
'''

class BorgCLI:
    """Command line interface for BORG management"""
    
    def __init__(self, db_path: str = "/opt/borg/brain/memory.db"):
        self.db_path = Path(db_path)
        if not self.db_path.exists():
            print(f"❌ BORG memory database not found at {db_path}")
            print("🔧 Make sure BORG is installed and running")
            sys.exit(1)
    
    def show_banner(self):
        """Show BORG ASCII banner"""
        print(BANNER)
    
    def status(self):
        """Show system status"""
        print("🤖 BORG Collective Status")
        print("=" * 50)
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Basic counts
            cursor.execute("SELECT COUNT(*) FROM conversation_logs")
            conversations = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM knowledge_base")
            knowledge_items = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM kv_store")
            memory_items = cursor.fetchone()[0]
            
            # Cost analysis
            cursor.execute("SELECT SUM(cost), AVG(cost) FROM conversation_logs WHERE cost > 0")
            cost_data = cursor.fetchone()
            total_cost = cost_data[0] or 0.0
            avg_cost = cost_data[1] or 0.0
            
            # Recent activity
            cursor.execute("""
                SELECT COUNT(*) FROM conversation_logs 
                WHERE timestamp > datetime('now', '-24 hours')
            """)
            recent_conversations = cursor.fetchone()[0]
            
            # AI model usage
            cursor.execute("""
                SELECT ai_model, COUNT(*), SUM(cost), AVG(success)
                FROM conversation_logs 
                GROUP BY ai_model
                ORDER BY COUNT(*) DESC
            """)
            
            print(f"📊 Memory Statistics:")
            print(f"  • Conversations: {conversations:,}")
            print(f"  • Knowledge Items: {knowledge_items:,}")
            print(f"  • Memory Items: {memory_items:,}")
            print(f"  • Recent Activity (24h): {recent_conversations:,}")
            print()
            
            print(f"💰 Cost Analysis:")
            print(f"  • Total Cost: ${total_cost:.4f}")
            print(f"  • Average per Conversation: ${avg_cost:.4f}")
            print()
            
            print(f"🤖 AI Model Usage:")
            for row in cursor.fetchall():
                model, count, cost, success_rate = row
                cost = cost or 0.0
                success_rate = (success_rate or 0.0) * 100
                print(f"  • {model}: {count:,} calls, ${cost:.4f}, {success_rate:.1f}% success")
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Error reading status: {e}")
    
    def inspect(self, namespace: str):
        """Inspect a memory namespace"""
        print(f"🔍 Inspecting namespace: {namespace}")
        print("=" * 50)
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT key, json_extract(value, '$'), importance, access_count
                FROM kv_store 
                WHERE namespace = ?
                ORDER BY importance DESC, access_count DESC
            """, (namespace,))
            
            results = cursor.fetchall()
            
            if not results:
                print(f"📭 No items found in namespace '{namespace}'")
                print()
                print("Available namespaces:")
                cursor.execute("SELECT DISTINCT namespace FROM kv_store ORDER BY namespace")
                for (ns,) in cursor.fetchall():
                    print(f"  • {ns}")
            else:
                print(f"Found {len(results)} items:")
                print()
                
                for key, value, importance, access_count in results:
                    # Truncate long values
                    value_str = str(value)
                    if len(value_str) > 100:
                        value_str = value_str[:97] + "..."
                    
                    print(f"🔑 {key}")
                    print(f"   Value: {value_str}")
                    print(f"   Importance: {importance}/10, Accessed: {access_count} times")
                    print()
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Error inspecting namespace: {e}")
    
    def conversations(self, limit: int = 10, model: str = None):
        """Show recent conversations"""
        print(f"💬 Recent Conversations (last {limit})")
        print("=" * 50)
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            sql = """
                SELECT timestamp, user_input, ai_model, cost, success, execution_time
                FROM conversation_logs
            """
            params = []
            
            if model:
                sql += " WHERE ai_model = ?"
                params.append(model)
            
            sql += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(sql, params)
            
            for row in cursor.fetchall():
                timestamp, user_input, ai_model, cost, success, exec_time = row
                
                # Format timestamp
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                time_str = dt.strftime('%H:%M:%S')
                
                # Truncate input
                input_preview = user_input[:80] + "..." if len(user_input) > 80 else user_input
                
                # Status emoji
                status_emoji = "✅" if success else "❌"
                
                print(f"{time_str} {status_emoji} [{ai_model}] ${cost:.4f} ({exec_time:.1f}s)")
                print(f"   {input_preview}")
                print()
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Error reading conversations: {e}")
    
    def knowledge(self, query: str = None, limit: int = 10):
        """Search knowledge base"""
        if query:
            print(f"🧠 Knowledge Search: '{query}'")
        else:
            print(f"🧠 Recent Knowledge (last {limit})")
        print("=" * 50)
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if query:
                cursor.execute("""
                    SELECT topic, content, source, confidence, access_count
                    FROM knowledge_base
                    WHERE topic LIKE ? OR content LIKE ?
                    ORDER BY confidence DESC, access_count DESC
                    LIMIT ?
                """, (f"%{query}%", f"%{query}%", limit))
            else:
                cursor.execute("""
                    SELECT topic, content, source, confidence, access_count
                    FROM knowledge_base
                    ORDER BY created_at DESC
                    LIMIT ?
                """, (limit,))
            
            results = cursor.fetchall()
            
            if not results:
                print("📭 No knowledge items found")
            else:
                for topic, content, source, confidence, access_count in results:
                    # Truncate content
                    content_preview = content[:150] + "..." if len(content) > 150 else content
                    
                    print(f"📚 {topic}")
                    print(f"   {content_preview}")
                    print(f"   Source: {source} | Confidence: {confidence:.2f} | Accessed: {access_count}x")
                    print()
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Error searching knowledge: {e}")
    
    def patterns(self, pattern_type: str = None, limit: int = 10):
        """Show learned patterns"""
        if pattern_type:
            print(f"🎯 Learned Patterns: {pattern_type}")
        else:
            print(f"🎯 All Learned Patterns (last {limit})")
        print("=" * 50)
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if pattern_type:
                cursor.execute("""
                    SELECT pattern_type, occurrences, success_rate, avg_cost, 
                           avg_execution_time, preferred_ai_model
                    FROM task_patterns
                    WHERE pattern_type = ?
                    ORDER BY occurrences DESC
                    LIMIT ?
                """, (pattern_type, limit))
            else:
                cursor.execute("""
                    SELECT pattern_type, occurrences, success_rate, avg_cost,
                           avg_execution_time, preferred_ai_model
                    FROM task_patterns
                    ORDER BY occurrences DESC
                    LIMIT ?
                """, (limit,))
            
            results = cursor.fetchall()
            
            if not results:
                print("📭 No patterns found")
            else:
                for row in results:
                    pattern_type, occurrences, success_rate, avg_cost, avg_time, preferred_ai = row
                    
                    print(f"🧩 {pattern_type}")
                    print(f"   Occurrences: {occurrences}")
                    print(f"   Success Rate: {success_rate*100:.1f}%")
                    print(f"   Avg Cost: ${avg_cost:.4f}")
                    print(f"   Avg Time: {avg_time:.1f}s")
                    print(f"   Preferred AI: {preferred_ai}")
                    print()
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Error reading patterns: {e}")
    
    def cleanup(self, days: int = 30, dry_run: bool = False):
        """Clean up old data"""
        print(f"🧹 BORG Memory Cleanup ({'DRY RUN' if dry_run else 'EXECUTING'})")
        print(f"Removing data older than {days} days")
        print("=" * 50)
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            
            # Count what will be deleted
            cleanup_queries = [
                ("Low-success conversations", """
                    SELECT COUNT(*) FROM conversation_logs 
                    WHERE timestamp < ? AND success = 0
                """),
                ("Low-quality research", """
                    SELECT COUNT(*) FROM research_logs 
                    WHERE timestamp < ? AND quality_score < 0.3
                """),
                ("Old system metrics", """
                    SELECT COUNT(*) FROM system_metrics 
                    WHERE timestamp < ?
                """),
                ("Unused knowledge", """
                    SELECT COUNT(*) FROM knowledge_base 
                    WHERE last_accessed < ? AND access_count < 2 AND confidence < 0.5
                """)
            ]
            
            total_to_delete = 0
            
            for description, query in cleanup_queries:
                cursor.execute(query, (cutoff,))
                count = cursor.fetchone()[0]
                total_to_delete += count
                print(f"  • {description}: {count:,} items")
            
            print(f"\nTotal items to delete: {total_to_delete:,}")
            
            if not dry_run and total_to_delete > 0:
                # Perform actual cleanup
                delete_queries = [
                    "DELETE FROM conversation_logs WHERE timestamp < ? AND success = 0",
                    "DELETE FROM research_logs WHERE timestamp < ? AND quality_score < 0.3",
                    "DELETE FROM system_metrics WHERE timestamp < ?",
                    "DELETE FROM knowledge_base WHERE last_accessed < ? AND access_count < 2 AND confidence < 0.5"
                ]
                
                for query in delete_queries:
                    cursor.execute(query, (cutoff,))
                
                conn.commit()
                print("\n✅ Cleanup completed!")
                
                # Show space saved
                cursor.execute("VACUUM")
                print("🗜️ Database optimized")
            
            elif dry_run:
                print("\n🔍 This was a dry run - no data was deleted")
                print("💡 Run without --dry-run to perform actual cleanup")
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Error during cleanup: {e}")
    
    def backup(self, backup_path: str = None):
        """Backup BORG memory database"""
        if not backup_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"/opt/borg/backups/memory_backup_{timestamp}.db"
        
        backup_file = Path(backup_path)
        backup_file.parent.mkdir(parents=True, exist_ok=True)
        
        print(f"💾 Backing up BORG memory database")
        print(f"Source: {self.db_path}")
        print(f"Target: {backup_file}")
        print("=" * 50)
        
        try:
            import shutil
            shutil.copy2(self.db_path, backup_file)
            
            # Verify backup
            backup_size = backup_file.stat().st_size
            original_size = self.db_path.stat().st_size
            
            print(f"✅ Backup completed!")
            print(f"Original size: {original_size:,} bytes")
            print(f"Backup size: {backup_size:,} bytes")
            
            if backup_size == original_size:
                print("🔍 Backup verified - sizes match")
            else:
                print("⚠️ Warning - backup size differs from original")
            
        except Exception as e:
            print(f"❌ Backup failed: {e}")
    
    def stats(self):
        """Show detailed statistics"""
        print("📊 BORG Collective Statistics")
        print("=" * 50)
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Database info
            cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
            table_count = cursor.fetchone()[0]
            
            db_size = self.db_path.stat().st_size
            
            print(f"💾 Database Info:")
            print(f"  • Tables: {table_count}")
            print(f"  • Size: {db_size:,} bytes ({db_size/1024/1024:.2f} MB)")
            print()
            
            # Table statistics
            tables = [
                'kv_store', 'conversation_logs', 'knowledge_base', 
                'task_patterns', 'research_logs', 'system_metrics'
            ]
            
            print(f"📋 Table Statistics:")
            for table in tables:
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    print(f"  • {table}: {count:,} records")
                except:
                    print(f"  • {table}: Not found")
            print()
            
            # Performance metrics
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_conversations,
                    AVG(execution_time) as avg_execution_time,
                    AVG(cost) as avg_cost,
                    AVG(CASE WHEN success THEN 1.0 ELSE 0.0 END) as success_rate
                FROM conversation_logs
            """)
            
            perf_data = cursor.fetchone()
            if perf_data and perf_data[0] > 0:
                total_conv, avg_time, avg_cost, success_rate = perf_data
                print(f"⚡ Performance Metrics:")
                print(f"  • Total Conversations: {total_conv:,}")
                print(f"  • Avg Execution Time: {avg_time:.2f}s")
                print(f"  • Avg Cost: ${avg_cost:.4f}")
                print(f"  • Success Rate: {success_rate*100:.1f}%")
                print()
            
            # Recent activity
            cursor.execute("""
                SELECT DATE(timestamp) as date, COUNT(*) as conversations
                FROM conversation_logs
                WHERE timestamp > datetime('now', '-7 days')
                GROUP BY DATE(timestamp)
                ORDER BY date DESC
            """)
            
            print(f"📈 Recent Activity (Last 7 Days):")
            for date, count in cursor.fetchall():
                print(f"  • {date}: {count:,} conversations")
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Error generating statistics: {e}")

def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="BORG Collective CLI - Management and monitoring tools",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  borg-cli status                    # Show system status
  borg-cli inspect preferences      # Inspect preferences namespace
  borg-cli conversations --limit 20 # Show last 20 conversations
  borg-cli knowledge --query python # Search knowledge about python
  borg-cli cleanup --days 7         # Clean data older than 7 days
  borg-cli backup                    # Backup memory database
        """
    )
    
    parser.add_argument("--db", default="/opt/borg/brain/memory.db", 
                       help="Path to BORG memory database")
    parser.add_argument("--no-banner", action="store_true", 
                       help="Don't show ASCII banner")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Status command
    subparsers.add_parser("status", help="Show system status")
    
    # Inspect command
    inspect_parser = subparsers.add_parser("inspect", help="Inspect memory namespace")
    inspect_parser.add_argument("namespace", help="Namespace to inspect")
    
    # Conversations command
    conv_parser = subparsers.add_parser("conversations", help="Show recent conversations")
    conv_parser.add_argument("--limit", type=int, default=10, help="Number of conversations")
    conv_parser.add_argument("--model", help="Filter by AI model")
    
    # Knowledge command
    knowledge_parser = subparsers.add_parser("knowledge", help="Search knowledge base")
    knowledge_parser.add_argument("--query", help="Search query")
    knowledge_parser.add_argument("--limit", type=int, default=10, help="Number of results")
    
    # Patterns command
    patterns_parser = subparsers.add_parser("patterns", help="Show learned patterns")
    patterns_parser.add_argument("--type", help="Pattern type to filter")
    patterns_parser.add_argument("--limit", type=int, default=10, help="Number of patterns")
    
    # Cleanup command
    cleanup_parser = subparsers.add_parser("cleanup", help="Clean up old data")
    cleanup_parser.add_argument("--days", type=int, default=30, help="Days to keep")
    cleanup_parser.add_argument("--dry-run", action="store_true", help="Show what would be deleted")
    
    # Backup command
    backup_parser = subparsers.add_parser("backup", help="Backup memory database")
    backup_parser.add_argument("--path", help="Backup file path")
    
    # Stats command
    subparsers.add_parser("stats", help="Show detailed statistics")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Initialize CLI
    cli = BorgCLI(args.db)
    
    # Show banner unless disabled
    if not args.no_banner and args.command != "help":
        cli.show_banner()
    
    # Execute command
    try:
        if args.command == "status":
            cli.status()
        elif args.command == "inspect":
            cli.inspect(args.namespace)
        elif args.command == "conversations":
            cli.conversations(args.limit, args.model)
        elif args.command == "knowledge":
            cli.knowledge(args.query, args.limit)
        elif args.command == "patterns":
            cli.patterns(args.type, args.limit)
        elif args.command == "cleanup":
            cli.cleanup(args.days, args.dry_run)
        elif args.command == "backup":
            cli.backup(args.path)
        elif args.command == "stats":
            cli.stats()
        else:
            parser.print_help()
    
    except KeyboardInterrupt:
        print("\n\n🛑 Operation cancelled by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()