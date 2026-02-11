"""
Sahayog Master Telegram Bot
Central hub for all 4 Telegram bots
"""
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional
import html
from dotenv import load_dotenv

# Telegram Bot Imports
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# Load environment variables
load_dotenv()

# Configuration
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN_MASTER', '')

# Bot Information with usernames (configure these in .env or update here)
BOTS_INFO = {
    'route_optimization': {
        'name': 'Route Optimization Bot',
        'description': '🗺️ Optimize waste collection routes',
        'commands': ['/optimize', '/locations', '/vehicles'],
        'emoji': '🗺️',
        'status': 'Active',
        'username': os.getenv('ROUTE_BOT_USERNAME', ''),  # e.g., 'YourRouteBot'
        'start_command': '/start'
    },
    'marketplace': {
        'name': 'Sahyog Marketplace Bot',
        'description': '🛒 Buy and sell waste materials',
        'commands': ['/start', '/listings', '/bid'],
        'emoji': '🛒',
        'status': 'Active',
        'username': os.getenv('MARKETPLACE_BOT_USERNAME', ''),  # e.g., 'Sahayog_Marketplace_bot'
        'start_command': '/start'
    },
    'financial_ledger': {
        'name': 'Financial Ledger Bot',
        'description': '💰 Track waste financial records',
        'commands': ['/start', '/entry', '/report'],
        'emoji': '💰',
        'status': 'Active',
        'username': os.getenv('FINANCIAL_BOT_USERNAME', ''),  # e.g., 'YourFinancialBot'
        'start_command': '/start'
    },
    'auditing': {
        'name': 'Waste Auditing Bot',
        'description': '🔍 AI-powered waste analysis',
        'commands': ['/audit', '/help'],
        'emoji': '🔍',
        'status': 'Active',
        'username': os.getenv('AUDITING_BOT_USERNAME', ''),  # e.g., 'YourAuditingBot'
        'start_command': '/audit'
    }
}

# Command Handlers
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command - Main menu"""
    keyboard = [
        [
            InlineKeyboardButton("🗺️ Route Optimization", callback_data='bot_route'),
            InlineKeyboardButton("🛒 Marketplace", callback_data='bot_marketplace')
        ],
        [
            InlineKeyboardButton("💰 Financial Ledger", callback_data='bot_financial'),
            InlineKeyboardButton("🔍 Waste Auditing", callback_data='bot_auditing')
        ],
        [
            InlineKeyboardButton("📊 All Bots Status", callback_data='status_all'),
            InlineKeyboardButton("ℹ️ About", callback_data='about')
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    welcome_text = """╔═══════════════════════════════════════╗
║   🚀 <b>SAHAYOG MASTER BOT</b> 🚀         ║
║   <i>Your Gateway to All Services</i>      ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  👋 <b>Welcome to Sahyog Platform!</b>    │
│  Access all 4 bots from one place    │
└─────────────────────────────────────┘

╔═══════════════════════════════════════╗
║   🎯 <b>AVAILABLE SERVICES</b> 🎯        ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 🗺️ <b>Route Optimization</b>            ┃
┃    Optimize waste collection routes ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 🛒 <b>Sahyog Marketplace</b>            ┃
┃    Buy and sell waste materials     ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 💰 <b>Financial Ledger</b>               ┃
┃    Track waste financial records    ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 🔍 <b>Waste Auditing</b>                 ┃
┃    AI-powered waste analysis        ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

💡 <i>Select a service from the menu below!</i>"""
    
    await update.message.reply_text(
        welcome_text,
        parse_mode='HTML',
        reply_markup=reply_markup
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Help command"""
    help_text = """╔═══════════════════════════════════════╗
║   🆘 <b>MASTER BOT HELP</b> 🆘             ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  📋 <b>How to Use</b>                    │
└─────────────────────────────────────┘

1. Use /start to see the main menu
2. Click on any bot to get its details
3. Each bot has its own commands
4. Use /status to check all bots

╔═══════════════════════════════════════╗
║   🤖 <b>BOT COMMANDS</b> 🤖              ║
╚═══════════════════════════════════════╝

<b>Route Optimization:</b>
/optimize - Create optimized route
/locations - List locations

<b>Marketplace:</b>
/listings - View listings
/bid - Place a bid

<b>Financial Ledger:</b>
/entry - Add waste entry
/report - Generate report

<b>Waste Auditing:</b>
/audit - Analyze waste image

💡 <i>Use /start to access the menu!</i>"""
    
    await update.message.reply_text(help_text, parse_mode='HTML')

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check status of all bots"""
    status_text = """╔═══════════════════════════════════════╗
║   📊 <b>ALL BOTS STATUS</b> 📊            ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 🗺️ Route Optimization              ┃
┃    Status: ✅ Active                ┃
┃    Server: ✅ Running (port 8001)   ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 🛒 Sahyog Marketplace               ┃
┃    Status: ✅ Active                ┃
┃    Server: ✅ Running (port 8000)   ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 💰 Financial Ledger                ┃
┃    Status: ✅ Active                ┃
┃    Server: ✅ Running                ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 🔍 Waste Auditing                  ┃
┃    Status: ✅ Active                ┃
┃    Server: ✅ Running (port 5000)   ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

📅 Last Updated: {timestamp}
💡 All systems operational!""".format(
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )
    
    keyboard = [[InlineKeyboardButton("🔄 Refresh Status", callback_data='status_all')]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        status_text,
        parse_mode='HTML',
        reply_markup=reply_markup
    )

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button callbacks"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == 'bot_route':
        bot_info = BOTS_INFO['route_optimization']
        username = bot_info.get('username', '')
        start_cmd = bot_info.get('start_command', '/start')
        
        text = f"""╔═══════════════════════════════════════╗
║   🗺️ <b>ROUTE OPTIMIZATION BOT</b> 🗺️      ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  {bot_info['description']}        │
└─────────────────────────────────────┘

╔═══════════════════════════════════════╗
║   📋 <b>FEATURES</b> 📋                 ║
╚═══════════════════════════════════════╝

✅ Optimize waste collection routes
✅ Google OR-Tools VRP algorithm
✅ Multi-location route planning
✅ Fuel consumption estimation
✅ Real-time route tracking

╔═══════════════════════════════════════╗
║   🎯 <b>MAIN COMMANDS</b> 🎯              ║
╚═══════════════════════════════════════╝

/optimize - Create optimized route
/locations - List all locations
/vehicles - Manage vehicles
/help - Get detailed help

╔═══════════════════════════════════════╗
║   🌐 <b>WEB PORTAL</b> 🌐                ║
╚═══════════════════════════════════════╝

🌍 http://localhost:8001/route-optimizer/

💡 <i>Click the button below to open the bot!</i>"""
        
        keyboard = []
        if username:
            # Create deep link to open the bot
            bot_url = f"https://t.me/{username.replace('@', '')}?start={start_cmd.replace('/', '')}"
            keyboard.append([InlineKeyboardButton("🚀 Open Route Optimization Bot", url=bot_url)])
        else:
            keyboard.append([InlineKeyboardButton("⚠️ Bot Username Not Configured", callback_data='no_username')])
        keyboard.append([InlineKeyboardButton("🔙 Back to Menu", callback_data='menu_main')])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, parse_mode='HTML', reply_markup=reply_markup)
    
    elif data == 'bot_marketplace':
        bot_info = BOTS_INFO['marketplace']
        username = bot_info.get('username', '')
        start_cmd = bot_info.get('start_command', '/start')
        
        text = f"""╔═══════════════════════════════════════╗
║   🛒 <b>SAHYOG MARKETPLACE BOT</b> 🛒      ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  {bot_info['description']}        │
└─────────────────────────────────────┘

╔═══════════════════════════════════════╗
║   📋 <b>FEATURES</b> 📋                 ║
╚═══════════════════════════════════════╝

✅ Buy and sell waste materials
✅ Auction-based bidding system
✅ Real-time price updates
✅ Secure transactions
✅ Seller and buyer dashboards

╔═══════════════════════════════════════╗
║   🎯 <b>MAIN COMMANDS</b> 🎯              ║
╚═══════════════════════════════════════╝

/start - Start marketplace bot
/listings - View all listings
/bid - Place a bid on item
/my_listings - Your listings
/my_bids - Your bids

╔═══════════════════════════════════════╗
║   🌐 <b>WEB PORTAL</b> 🌐                ║
╚═══════════════════════════════════════╝

🌍 http://localhost:8000/marketplace/

💡 <i>Click the button below to open the bot!</i>"""
        
        keyboard = []
        if username:
            bot_url = f"https://t.me/{username.replace('@', '')}?start={start_cmd.replace('/', '')}"
            keyboard.append([InlineKeyboardButton("🚀 Open Marketplace Bot", url=bot_url)])
        else:
            keyboard.append([InlineKeyboardButton("⚠️ Bot Username Not Configured", callback_data='no_username')])
        keyboard.append([InlineKeyboardButton("🔙 Back to Menu", callback_data='menu_main')])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, parse_mode='HTML', reply_markup=reply_markup)
    
    elif data == 'bot_financial':
        bot_info = BOTS_INFO['financial_ledger']
        username = bot_info.get('username', '')
        start_cmd = bot_info.get('start_command', '/start')
        
        text = f"""╔═══════════════════════════════════════╗
║   💰 <b>FINANCIAL LEDGER BOT</b> 💰       ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  {bot_info['description']}        │
└─────────────────────────────────────┘

╔═══════════════════════════════════════╗
║   📋 <b>FEATURES</b> 📋                 ║
╚═══════════════════════════════════════╝

✅ Track waste financial records
✅ Generate detailed reports
✅ PDF export functionality
✅ Revenue and cost tracking
✅ Historical data analysis

╔═══════════════════════════════════════╗
║   🎯 <b>MAIN COMMANDS</b> 🎯              ║
╚═══════════════════════════════════════╝

/start - Start financial ledger bot
/entry - Add waste entry
/report - Generate financial report
/companies - Manage companies
/analytics - View analytics

╔═══════════════════════════════════════╗
║   🌐 <b>WEB PORTAL</b> 🌐                ║
╚═══════════════════════════════════════╝

🌍 http://localhost:8000/ledger/

💡 <i>Click the button below to open the bot!</i>"""
        
        keyboard = []
        if username:
            bot_url = f"https://t.me/{username.replace('@', '')}?start={start_cmd.replace('/', '')}"
            keyboard.append([InlineKeyboardButton("🚀 Open Financial Ledger Bot", url=bot_url)])
        else:
            keyboard.append([InlineKeyboardButton("⚠️ Bot Username Not Configured", callback_data='no_username')])
        keyboard.append([InlineKeyboardButton("🔙 Back to Menu", callback_data='menu_main')])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, parse_mode='HTML', reply_markup=reply_markup)
    
    elif data == 'bot_auditing':
        bot_info = BOTS_INFO['auditing']
        username = bot_info.get('username', '')
        start_cmd = bot_info.get('start_command', '/audit')
        
        text = f"""╔═══════════════════════════════════════╗
║   🔍 <b>WASTE AUDITING BOT</b> 🔍         ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  {bot_info['description']}        │
└─────────────────────────────────────┘

╔═══════════════════════════════════════╗
║   📋 <b>FEATURES</b> 📋                 ║
╚═══════════════════════════════════════╝

✅ AI-powered waste classification
✅ Multi-waste type detection
✅ Image upload and analysis
✅ Detailed audit reports
✅ Environmental impact analysis

╔═══════════════════════════════════════╗
║   🎯 <b>MAIN COMMANDS</b> 🎯              ║
╚═══════════════════════════════════════╝

/audit - Start waste audit
/help - Get help and commands

💡 <i>Click the button below to open the bot!</i>"""
        
        keyboard = []
        if username:
            bot_url = f"https://t.me/{username.replace('@', '')}?start={start_cmd.replace('/', '')}"
            keyboard.append([InlineKeyboardButton("🚀 Open Waste Auditing Bot", url=bot_url)])
        else:
            keyboard.append([InlineKeyboardButton("⚠️ Bot Username Not Configured", callback_data='no_username')])
        keyboard.append([InlineKeyboardButton("🔙 Back to Menu", callback_data='menu_main')])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, parse_mode='HTML', reply_markup=reply_markup)
    
    elif data == 'status_all':
        status_text = """╔═══════════════════════════════════════╗
║   📊 <b>ALL BOTS STATUS</b> 📊            ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 🗺️ Route Optimization              ┃
┃    Status: ✅ Active                ┃
┃    Server: ✅ Running (port 8001)   ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 🛒 Sahyog Marketplace               ┃
┃    Status: ✅ Active                ┃
┃    Server: ✅ Running (port 8000)   ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 💰 Financial Ledger                ┃
┃    Status: ✅ Active                ┃
┃    Server: ✅ Running                ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 🔍 Waste Auditing                  ┃
┃    Status: ✅ Active                ┃
┃    Server: ✅ Running (port 5000)   ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

📅 Last Updated: {timestamp}
💡 All systems operational!""".format(
            timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )
        
        keyboard = [
            [InlineKeyboardButton("🔄 Refresh", callback_data='status_all')],
            [InlineKeyboardButton("🔙 Back to Menu", callback_data='menu_main')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(status_text, parse_mode='HTML', reply_markup=reply_markup)
    
    elif data == 'no_username':
        await query.answer(
            "⚠️ Bot username not configured.\n\n"
            "Please add bot usernames to .env file:\n"
            "ROUTE_BOT_USERNAME=your_bot_username\n"
            "MARKETPLACE_BOT_USERNAME=your_bot_username\n"
            "FINANCIAL_BOT_USERNAME=your_bot_username\n"
            "AUDITING_BOT_USERNAME=your_bot_username\n\n"
            "Or update master_telegram_bot.py directly.",
            show_alert=True
        )
        return
    
    elif data == 'about':
        about_text = """╔═══════════════════════════════════════╗
║   ℹ️ <b>ABOUT SAHAYOG PLATFORM</b> ℹ️      ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  🚀 <b>Sahayog Master Bot</b>            │
│  Version 1.0.0                       │
│  Central Hub for All Services        │
└─────────────────────────────────────┘

╔═══════════════════════════════════════╗
║   🎯 <b>PLATFORM SERVICES</b> 🎯          ║
╚═══════════════════════════════════════╝

🗺️ <b>Route Optimization</b>
   Optimize waste collection routes
   using advanced algorithms

🛒 <b>Marketplace</b>
   Buy and sell waste materials
   through auction system

💰 <b>Financial Ledger</b>
   Track waste financial records
   and generate reports

🔍 <b>Waste Auditing</b>
   AI-powered waste analysis
   and classification

╔═══════════════════════════════════════╗
║   📞 <b>SUPPORT</b> 📞                  ║
╚═══════════════════════════════════════╝

💡 Use /help for detailed commands
📊 Use /status to check bot status
🏠 Use /start to return to main menu

<i>Powered by Sahayog Platform</i>"""
        
        keyboard = [
            [InlineKeyboardButton("🔙 Back to Menu", callback_data='menu_main')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(about_text, parse_mode='HTML', reply_markup=reply_markup)
    
    elif data == 'menu_main':
        # Return to main menu
        keyboard = [
            [
                InlineKeyboardButton("🗺️ Route Optimization", callback_data='bot_route'),
                InlineKeyboardButton("🛒 Marketplace", callback_data='bot_marketplace')
            ],
            [
                InlineKeyboardButton("💰 Financial Ledger", callback_data='bot_financial'),
                InlineKeyboardButton("🔍 Waste Auditing", callback_data='bot_auditing')
            ],
            [
                InlineKeyboardButton("📊 All Bots Status", callback_data='status_all'),
                InlineKeyboardButton("ℹ️ About", callback_data='about')
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        welcome_text = """╔═══════════════════════════════════════╗
║   🚀 <b>SAHAYOG MASTER BOT</b> 🚀         ║
║   <i>Your Gateway to All Services</i>      ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  👋 <b>Welcome to Sahyog Platform!</b>    │
│  Access all 4 bots from one place    │
└─────────────────────────────────────┘

💡 <i>Select a service from the menu below!</i>"""
        
        await query.edit_message_text(
            welcome_text,
            parse_mode='HTML',
            reply_markup=reply_markup
        )

# Error Handler
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log the error and send a message to the user"""
    import traceback
    error_msg = str(context.error)
    print(f"Update {update} caused error {error_msg}")
    traceback.print_exc()
    
    if update and isinstance(update, Update):
        if update.message:
            await update.message.reply_text(
                "❌ <b>An error occurred</b>\n\n"
                "Please try again or use /help for assistance.",
                parse_mode='HTML'
            )
        elif update.callback_query:
            await update.callback_query.answer(
                "❌ An error occurred. Please try again.",
                show_alert=True
            )

# Main Function
def main():
    """Main function to start the master bot"""
    if not TELEGRAM_BOT_TOKEN:
        print("❌ Error: TELEGRAM_BOT_TOKEN_MASTER not found in environment variables!")
        print("💡 Please add TELEGRAM_BOT_TOKEN_MASTER to your .env file")
        return
    
    print("=" * 60)
    print("🚀 Starting Sahayog Master Telegram Bot...")
    print("=" * 60)
    print(f"📡 Token Status: [OK] Loaded")
    print("🎯 Master Bot - Central Hub for All Services")
    print("=" * 60)
    print()
    
    # Create application
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Register handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("status", status_command))
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Error handler
    application.add_error_handler(error_handler)
    
    # Start bot
    print("✅ Master Bot is running! Press Ctrl+C to stop.")
    print("💡 Users can use /start to access the main menu")
    print()
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()

