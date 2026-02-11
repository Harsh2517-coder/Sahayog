# Telegram Bots - Quick Start Guide

## Overview
This project contains **5 Telegram bots** (1 Master + 4 Service Bots):

### 🚀 Master Bot (NEW!)
- **Sahayog Master Bot** - Central hub to access all services
- Beautiful interface with buttons
- Status monitoring for all bots
- Quick access to all features

### Service Bots
1. **Route Optimization Bot** (project01_route_opt)
2. **Sahyog Marketplace Bot** (sahayog_marketplace)
3. **Financial Ledger Bot** (project04)
4. **Waste Auditing Bot** (project02_auditing) - Requires Flask Server

## Starting All Bots

### Option 1: Start All Bots at Once (Recommended)
```batch
START_ALL_BOTS.bat
```
This will open 8 separate windows:
- 🚀 **Sahayog Master Bot** (Central Hub - Start here!)
- Route Optimization Django Server (http://localhost:8001)
- Route Optimization Bot
- Marketplace Django Server (http://localhost:8000)
- Sahyog Marketplace Bot
- Financial Ledger Bot
- Auditing Flask Server (http://localhost:5000)
- Waste Auditing Bot

**💡 Tip:** Use the Master Bot to access all services from one place!

### Option 2: Start Master Bot Only
```batch
START_MASTER_BOT.bat
```
This starts only the Master Bot, which provides access to information about all other bots.

### Option 3: Start Individual Bots

#### Master Bot
- Python 3.x
- Token: `TELEGRAM_BOT_TOKEN_MASTER` in `.env` file
- Location: Root directory `.env`
- **Purpose:** Central hub to access all 4 bots
- **Features:** Beautiful interface, status monitoring, quick access

### Route Optimization Bot (Project 01)
```batch
cd project01_route_opt
START_TELEGRAM_BOT.bat
```

#### Sahyog Marketplace Bot
**IMPORTANT:** This bot requires Django server to be running first!

1. Start Django Server:
```batch
cd sahayog_marketplace
START_SERVER.bat
```

2. In a separate window, start the bot:
```batch
cd sahayog_marketplace
START_TELEGRAM_BOT.bat
```

Or use the combined script:
```batch
cd sahayog_marketplace
START_ALL.bat
```

#### Financial Ledger Bot (Project 04)
```batch
cd project04
START_TELEGRAM_BOT.bat
```

#### Waste Auditing Bot (Project 02)
**IMPORTANT:** This bot requires Flask server to be running first!

1. Start Flask Server:
```batch
cd project02_auditing
py app.py
```

2. In a separate window, start the bot:
```batch
cd project02_auditing
START_TELEGRAM_BOT.bat
```

## Stopping Bots

### Stop All Bots
```batch
KILL_ALL_BOTS.bat
```

### Stop Individual Bots
Simply close the window for the specific bot you want to stop.

## Bot Requirements

### Route Optimization Bot
- Python 3.x
- Token: `TELEGRAM_BOT_TOKEN` in `.env` file
- Location: `project01_route_opt/.env`

### Sahyog Marketplace Bot
- Python 3.x (uses virtual environment)
- Token: `TELEGRAM_BOT_TOKEN_MARKETPLACE` in `.env` file
- Location: `sahayog_marketplace/.env`
- Virtual environment: `sahayog_marketplace/venv/`
- **Requires Django Server** running on `http://localhost:8000`
- Django server is started automatically by `START_ALL_BOTS.bat`

### Financial Ledger Bot
- Python 3.11 (specific path: `C:\Users\mayan\AppData\Local\Programs\Python\Python311\python.exe`)
- Token: `TELEGRAM_BOT_TOKEN` in `.env` file
- Location: `project04/.env`

### Waste Auditing Bot
- Python 3.x
- Token: `TELEGRAM_BOT_TOKEN_AUDIT` in `.env` file
- Location: `project02_auditing/.env`
- **Requires Flask Server** running on `http://localhost:5000`
- Flask server is started automatically by `START_ALL_BOTS.bat`

## Environment Variables

Each bot needs a `.env` file in its respective directory:

### project01_route_opt/.env
```
TELEGRAM_BOT_TOKEN=your_token_here
```

### sahayog_marketplace/.env
```
TELEGRAM_BOT_TOKEN=your_token_here
```

### project04/.env
```
TELEGRAM_BOT_TOKEN=your_token_here
```

### project02_auditing/.env
```
TELEGRAM_BOT_TOKEN_AUDIT=your_token_here
AUDIT_API_URL=http://localhost:5000/api/telegram
```

### Root directory .env (for Master Bot)
```
TELEGRAM_BOT_TOKEN_MASTER=your_master_bot_token_here
```

## Troubleshooting

### Bot Not Starting
1. Check if `.env` file exists in the bot's directory
2. Verify the bot token is correct
3. Make sure Python is installed and in PATH
4. For marketplace bot, ensure virtual environment is set up

### Multiple Bots Conflict
- Each bot runs in its own window
- Each bot uses its own token
- No conflicts should occur

### Port Conflicts
- Only the auditing bot uses Flask (port 5000)
- Other bots only use Telegram API (no local ports)

## Notes
- All bots can run simultaneously
- Each bot runs independently
- Close individual windows to stop specific bots
- Use `KILL_ALL_BOTS.bat` to stop all at once

