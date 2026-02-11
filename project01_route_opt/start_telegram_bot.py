"""
Start Telegram Bot for Route Optimization
Run this script to start the Telegram bot integration
"""

import os
import sys
from pathlib import Path

# Add current directory to path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Try to load .env file first
env_file = BASE_DIR / '.env'
if env_file.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
    except ImportError:
        # Fallback: read .env file manually
        try:
            with open(env_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        os.environ[key.strip()] = value.strip()
        except Exception as e:
            print(f"Warning: Could not read .env file: {e}")
    except Exception as e:
        print(f"Warning: Could not load .env file: {e}")

# Check for bot token
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')

if not TELEGRAM_BOT_TOKEN:
    print("=" * 60)
    print("TELEGRAM BOT SETUP REQUIRED")
    print("=" * 60)
    print("\nTo use the Telegram bot, you need to:")
    print("1. Create a bot with @BotFather on Telegram")
    print("   - Open Telegram and search for @BotFather")
    print("   - Send /newbot command")
    print("   - Follow the instructions to create your bot")
    print("   - Copy the bot token you receive")
    print("\n2. Set the bot token:")
    print("   Option A - Environment variable:")
    print("   export TELEGRAM_BOT_TOKEN='8235043034:AAHNuwSzoQvI24wNBWQLvbHZLMvU2SZFCeY'")
    print("\n   Option B - Create .env file in this directory:")
    print("   TELEGRAM_BOT_TOKEN=8235043034:AAHNuwSzoQvI24wNBWQLvbHZLMvU2SZFCeY")
    print("\n3. Install required package:")
    print("   pip install python-telegram-bot")
    print("\n4. Run this script again")
    print("=" * 60)
    
    # Try to load from .env file
    env_file = BASE_DIR / '.env'
    if env_file.exists():
        try:
            from dotenv import load_dotenv
            load_dotenv(env_file)
            TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
            if TELEGRAM_BOT_TOKEN:
                print(f"\n[OK] Found token in .env file")
            else:
                print(f"\n[ERROR] No TELEGRAM_BOT_TOKEN found in .env file")
                sys.exit(1)
        except ImportError:
            print("\n[ERROR] python-dotenv is not installed!")
            print("Please install it: pip install python-dotenv")
            sys.exit(1)
    else:
        print(f"\n[ERROR] .env file not found at: {env_file}")
        print("Please create a .env file with: TELEGRAM_BOT_TOKEN=your_token_here")
        sys.exit(1)

# Import and run the bot
try:
    from route_optimizer.telegram_bot import main
    print("\n" + "=" * 60)
    print("Starting Route Optimization Telegram Bot...")
    print("=" * 60)
    print("\nBot is running! Send /start to your bot on Telegram.")
    print("Press Ctrl+C to stop.\n")
    main()
except ImportError as e:
    print(f"\n[ERROR] Error importing telegram_bot: {e}")
    print("\nPlease install python-telegram-bot:")
    print("pip install python-telegram-bot")
    sys.exit(1)
except KeyboardInterrupt:
    print("\n\nBot stopped by user.")
except Exception as e:
    print(f"\n[ERROR] Error running bot: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

