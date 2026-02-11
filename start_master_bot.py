"""
Startup script for Sahayog Master Telegram Bot
"""
import os
import sys
from pathlib import Path

# Add current directory to path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Try to load dotenv, but make it optional
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("Warning: python-dotenv not found. Install with: pip install python-dotenv")
    print("Continuing without .env file support...")

TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN_MASTER', '')

if not TELEGRAM_BOT_TOKEN:
    print("=" * 60)
    print("ERROR: TELEGRAM_BOT_TOKEN_MASTER not found!")
    print("=" * 60)
    print("\nPlease create a .env file in the root directory with:")
    print("TELEGRAM_BOT_TOKEN_MASTER=your_token_here")
    print("\nOr set the environment variable:")
    print("export TELEGRAM_BOT_TOKEN_MASTER=your_token_here")
    print("=" * 60)
    sys.exit(1)

try:
    from master_telegram_bot import main
    
    print("\n" + "=" * 60)
    print("Starting Sahayog Master Telegram Bot...")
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

