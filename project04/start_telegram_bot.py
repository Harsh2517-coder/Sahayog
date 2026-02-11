"""
Startup script for Financial Ledger Telegram Bot
"""
import os
import sys
from pathlib import Path

# Try to load dotenv, but make it optional
try:
    from dotenv import load_dotenv
except ImportError:
    print("Warning: python-dotenv not found. Install with: pip install python-dotenv")
    print("Continuing without .env file support...")
    load_dotenv = lambda x: None

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Load .env file
env_file = BASE_DIR / '.env'
if env_file.exists():
    try:
        load_dotenv(env_file)
    except Exception as e:
        print(f"Warning: Could not load .env file: {e}")

TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')

if not TELEGRAM_BOT_TOKEN:
    print("=" * 60)
    print("ERROR: TELEGRAM_BOT_TOKEN not found!")
    print("=" * 60)
    print("\nPlease create a .env file in the project04 directory with:")
    print("TELEGRAM_BOT_TOKEN=your_token_here")
    print("\nOr set the environment variable:")
    print("export TELEGRAM_BOT_TOKEN=your_token_here")
    print("=" * 60)
    sys.exit(1)

try:
    from backend.telegram_bot import main
    
    print("\n" + "=" * 60)
    print("Starting Financial Ledger Telegram Bot...")
    print("=" * 60)
    print(f"Token Status: [OK] Loaded")
    print("Waiting for messages...")
    print("Send /start to your bot on Telegram to test!")
    print("Press Ctrl+C to stop")
    print("=" * 60 + "\n")
    
    main()
except KeyboardInterrupt:
    print("\n\nBot stopped by user.")
except Exception as e:
    print(f"\n\nERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

