#!/usr/bin/env python3
"""
BORG Installation Test
Tests that all required packages can be imported
"""

import sys
import importlib

def test_import(module_name, package_name=None):
    """Test if a module can be imported"""
    try:
        importlib.import_module(module_name)
        print(f"✅ {module_name} - OK")
        return True
    except ImportError as e:
        print(f"❌ {module_name} - FAILED: {e}")
        if package_name:
            print(f"   Install with: apt install {package_name} OR pip install {module_name}")
        return False

def main():
    """Test all required imports"""
    print("🧪 BORG Installation Test")
    print("=" * 40)
    
    # Core Python modules (should always work)
    core_modules = [
        "json", "os", "sys", "time", "logging", "threading", 
        "sqlite3", "hashlib", "pathlib", "datetime", "uuid"
    ]
    
    print("\n📦 Core Python modules:")
    core_ok = all(test_import(mod) for mod in core_modules)
    
    # System packages (from apt)
    system_modules = [
        ("requests", "python3-requests"),
        ("psutil", "python3-psutil"), 
        ("watchdog", "python3-watchdog"),
        ("flask", "python3-flask"),
        ("numpy", "python3-numpy"),
        ("cryptography", "python3-cryptography"),
        ("keyring", "python3-keyring"),
        ("certifi", "python3-certifi"),
        ("feedparser", "python3-feedparser"),
        ("aiohttp", "python3-aiohttp")
    ]
    
    print("\n📦 System packages:")
    system_ok = all(test_import(mod, pkg) for mod, pkg in system_modules)
    
    # Virtual env packages (from pip)
    venv_modules = [
        ("anthropic", "anthropic"),
        ("openai", "openai"),
        ("flask_socketio", "flask-socketio"),
        ("dash", "dash"),
        ("netaddr", "netaddr")
    ]
    
    print("\n📦 Virtual environment packages:")
    venv_ok = all(test_import(mod, pkg) for mod, pkg in venv_modules)
    
    # Summary
    print("\n" + "=" * 40)
    if core_ok and system_ok and venv_ok:
        print("✅ All packages imported successfully!")
        print("🚀 BORG installation is ready!")
        return 0
    else:
        print("❌ Some packages failed to import")
        print("🔧 Check installation and try again")
        return 1

if __name__ == "__main__":
    sys.exit(main())