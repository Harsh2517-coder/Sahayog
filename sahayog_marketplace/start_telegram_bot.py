"""
Startup script for Sahyog Marketplace Telegram Bot
"""

import os
import sys
from pathlib import Path

# Add current directory to path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Verify we're using the right Python
print(f"Python executable: {sys.executable}")
print(f"Python version: {sys.version}")
print(f"Working directory: {BASE_DIR}")

# Check if we're in a virtual environment
if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
    print("✅ Virtual environment detected")
else:
    print("⚠️  Warning: Not running in a virtual environment")
    venv_python = BASE_DIR / 'venv' / 'Scripts' / 'python.exe'
    if venv_python.exists():
        print(f"💡 Try running: {venv_python} start_telegram_bot.py")

# Import and run the bot
try:
    from telegram_bot import main
    
    if __name__ == '__main__':
        print("\n🤖 Starting Sahyog Marketplace Telegram Bot...\n")
        main()
except ImportError as e:
    print(f"\n❌ Import Error: {e}")
    print("\n💡 Make sure you're using the virtual environment Python:")
    print(f"   {BASE_DIR / 'venv' / 'Scripts' / 'python.exe'} start_telegram_bot.py")
    sys.exit(1)

