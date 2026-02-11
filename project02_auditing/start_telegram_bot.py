#!/usr/bin/env python
"""
Start script for Sahyog Auditing Telegram Bot
"""
import os
import sys
from pathlib import Path

# Get the directory of this script
script_dir = Path(__file__).parent.absolute()

# Check for virtual environment
venv_python = script_dir / "venv" / "Scripts" / "python.exe"
if not venv_python.exists():
    venv_python = script_dir / "venv" / "bin" / "python"

if venv_python.exists():
    print(f"✅ Virtual environment detected")
    print(f"🐍 Python executable: {venv_python}")
    print(f"📁 Working directory: {script_dir}")
    print()
    
    # Change to script directory
    os.chdir(script_dir)
    
    # Run the bot using venv Python
    os.execv(str(venv_python), [str(venv_python), str(script_dir / "telegram_bot.py")])
else:
    print("⚠️ Virtual environment not found, using system Python")
    print(f"📁 Working directory: {script_dir}")
    print()
    
    # Change to script directory
    os.chdir(script_dir)
    
    # Try to run with current Python
    try:
        import telegram
        import requests
        import dotenv
        # All imports successful, run bot
        exec(open(script_dir / "telegram_bot.py").read())
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("💡 Please install dependencies:")
        print("   py -m pip install -r requirements.txt")
        print("   or")
        print("   python -m venv venv")
        print("   venv\\Scripts\\activate")
        print("   pip install -r requirements.txt")
        sys.exit(1)

