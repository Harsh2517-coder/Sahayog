# 🚀 Sahayog Master Bot - Setup Guide

## Overview
The Master Bot is your central hub to access all 4 Sahayog services from one place!

## Features
- ✅ Beautiful interface with interactive buttons
- ✅ Access to all 4 bots from one menu
- ✅ Real-time status monitoring
- ✅ Detailed information about each bot
- ✅ Web portal links
- ✅ Command references

## Setup Instructions

### Step 1: Get Your Master Bot Token
1. Open Telegram and search for **@BotFather**
2. Send `/newbot` command
3. Follow the instructions to create your master bot
4. Copy the token you receive

### Step 2: Add Token and Bot Usernames to .env File
Create or edit `.env` file in the **root directory** (same folder as `START_ALL_BOTS.bat`):

```
# Master Bot Token
TELEGRAM_BOT_TOKEN_MASTER=your_master_bot_token_here

# Bot Usernames (without @ symbol)
ROUTE_BOT_USERNAME=YourRouteBot
MARKETPLACE_BOT_USERNAME=Sahayog_Marketplace_bot
FINANCIAL_BOT_USERNAME=YourFinancialBot
AUDITING_BOT_USERNAME=YourAuditingBot
```

**Important:** 
- Get bot usernames from @BotFather when you created each bot
- Usernames should be without the `@` symbol
- If you don't have usernames, you can add them later or update `master_telegram_bot.py` directly

### Step 3: Start the Master Bot

#### Option A: Start All Bots (Recommended)
```batch
START_ALL_BOTS.bat
```
This starts the Master Bot + all 4 service bots + all servers.

#### Option B: Start Master Bot Only
```batch
START_MASTER_BOT.bat
```

## How to Use

### 1. Start the Bot
- Run `START_ALL_BOTS.bat` or `START_MASTER_BOT.bat`
- Open Telegram and search for your Master Bot
- Send `/start` command

### 2. Main Menu
You'll see a beautiful menu with buttons:
- 🗺️ Route Optimization
- 🛒 Marketplace
- 💰 Financial Ledger
- 🔍 Waste Auditing
- 📊 All Bots Status
- ℹ️ About

### 3. Navigate
- Click any button to see detailed information
- Use "Back to Menu" to return
- Check status of all bots anytime

## Commands

- `/start` - Show main menu
- `/help` - Get help and command references
- `/status` - Check status of all bots

## Bot Information

Each bot section shows:
- Description and features
- Main commands
- Web portal links (if available)
- Status information

## Notes

- Master Bot doesn't interfere with other bots
- All bots run independently
- Master Bot is just a hub/launcher
- You can still use individual bots directly

## Troubleshooting

### Bot Not Starting
1. Check if token is in `.env` file
2. Verify token is correct
3. Make sure Python is installed
4. Check console for error messages

### Token Not Found
- Ensure `.env` file is in root directory
- Check token variable name: `TELEGRAM_BOT_TOKEN_MASTER`
- Restart the bot after adding token

## Support

For issues with individual bots, check their respective README files:
- Route Optimization: `project01_route_opt/README.md`
- Marketplace: `sahayog_marketplace/README.md`
- Financial Ledger: `project04/README.md`
- Auditing: Check `project02_auditing/` folder

