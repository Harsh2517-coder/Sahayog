"""
Telegram Bot for Sahyog Marketplace
Complete marketplace functionality via Telegram
"""
import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from io import BytesIO
import html
import requests
from dotenv import load_dotenv

# Telegram Bot Imports
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters
)

# Load environment variables
load_dotenv()

# Configuration
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN_MARKETPLACE', '')
API_BASE_URL = os.getenv('MARKETPLACE_API_URL', 'http://localhost:8000/api/marketplace')
MEDIA_BASE_URL = os.getenv('MARKETPLACE_MEDIA_URL', 'http://localhost:8000')

# Conversation States
(
    WAITING_USERNAME,
    WAITING_PASSWORD,
    WAITING_REGISTER_USERNAME,
    WAITING_REGISTER_PASSWORD,
    WAITING_REGISTER_TYPE,
    WAITING_COMMODITY,
    WAITING_QUANTITY,
    WAITING_STARTING_PRICE,
    WAITING_AUCTION_DAYS,
    WAITING_IMAGE,
    WAITING_BID_AMOUNT,
) = range(11)

# Helper Functions
def format_currency(amount):
    """Format amount as currency"""
    if isinstance(amount, (int, float)):
        return f"₹{amount:,.2f}"
    return f"₹{amount}"

def format_quantity(quantity):
    """Format quantity"""
    if isinstance(quantity, (int, float)):
        return f"{quantity:,.2f} kg"
    return f"{quantity} kg"

def format_time_remaining(seconds):
    """Format time remaining"""
    if not seconds or seconds <= 0:
        return "Expired"
    days = seconds // 86400
    hours = (seconds % 86400) // 3600
    minutes = (seconds % 3600) // 60
    if days > 0:
        return f"{days}d {hours}h"
    elif hours > 0:
        return f"{hours}h {minutes}m"
    else:
        return f"{minutes}m"

def get_auth_headers(token):
    """Get authorization headers"""
    return {'Authorization': f'Token {token}'}

def get_user_token(username: str, password: str) -> Optional[str]:
    """Get user authentication token"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/auth/login/",
            json={'username': username, 'password': password},
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            return data.get('token')
        return None
    except Exception as e:
        print(f"Auth error: {e}")
        return None

def create_user(username: str, password: str, user_type: str) -> Optional[Dict]:
    """Create a new user"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/users/",
            json={'username': username, 'password': password, 'user_type': user_type},
            timeout=10
        )
        if response.status_code == 201:
            return response.json()
        return None
    except Exception as e:
        print(f"Create user error: {e}")
        return None

# Command handlers
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command handler"""
    token = context.user_data.get('auth_token')
    username = context.user_data.get('username')
    user_type = context.user_data.get('user_type')
    
    if token and username:
        # User is logged in - show personalized welcome
        role_emoji = "👤" if user_type == 'seller' else "🛒"
        role_text = "SELLER" if user_type == 'seller' else "BUYER"
        
        welcome_text = f"""╔═══════════════════════════════════════╗
║   🎯 <b>SAHYOG MARKETPLACE</b> 🎯   ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  ✅ <b>LOGGED IN</b>                    │
│  👤 <b>User:</b> <code>{html.escape(username)}</code>      │
│  {role_emoji} <b>Role:</b> <b>{role_text}</b>              │
└─────────────────────────────────────┘"""
        
        if user_type == 'seller':
            welcome_text += """
╔═══════════════════════════════════════╗
║   👤 <b>SELLER DASHBOARD</b> 👤          ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 📊 <b>Quick Actions</b>                 ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 🏠 /seller_dashboard               ┃
┃    View your seller dashboard      ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ ➕ /create_listing                 ┃
┃    Create a new listing           ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 📋 /my_listings                    ┃
┃    View all your listings          ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 💰 /view_bids &lt;id&gt;                ┃
┃    View bids on your listing      ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛"""
        else:
            welcome_text += """
╔═══════════════════════════════════════╗
║   🛒 <b>BUYER DASHBOARD</b> 🛒          ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 🛍️ <b>Quick Actions</b>                 ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 🏠 /buyer_dashboard                ┃
┃    View your buyer dashboard       ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 🔍 /browse                         ┃
┃    Browse all available listings   ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 📄 /listing &lt;id&gt;                  ┃
┃    View listing details            ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 💰 /bid &lt;id&gt;                      ┃
┃    Place a bid on listing          ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 📊 /my_bids                        ┃
┃    Track your bidding history     ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛"""
        
        welcome_text += """
╔═══════════════════════════════════════╗
║   📊 <b>MARKET INTELLIGENCE</b> 📊      ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 📦 /commodities                    ┃
┃    View all commodities            ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 🔔 /notifications                  ┃
┃    View your notifications         ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

╔═══════════════════════════════════════╗
║   🔐 <b>ACCOUNT MANAGEMENT</b> 🔐       ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 🚪 /logout                         ┃
┃    Logout and switch account       ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

💡 <i>Tip: Use /help for detailed command list</i>"""
    else:
        # User not logged in - show login options
        welcome_text = """╔═══════════════════════════════════════╗
║   🎯 <b>SAHYOG MARKETPLACE</b> 🎯   ║
║   <i>AI-Powered Circular Economy</i>    ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  👋 <b>Welcome!</b>                      │
│  Your gateway to sustainable trading │
└─────────────────────────────────────┘

╔═══════════════════════════════════════╗
║   🔐 <b>GET STARTED</b> 🔐              ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 🔑 /login                          ┃
┃    Login to your account           ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ ✨ /register                       ┃
┃    Create a new account            ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

╔═══════════════════════════════════════╗
║   👤 <b>SELLER FEATURES</b> 👤          ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 📸 Create listings with images     ┃
┃ 💰 Set competitive starting prices ┃
┃ 📊 View all bids on your listings  ┃
┃ 🏆 Track your sales performance    ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

╔═══════════════════════════════════════╗
║   🛒 <b>BUYER FEATURES</b> 🛒           ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 🔍 Browse available listings       ┃
┃ 💰 Place competitive bids          ┃
┃ 📈 Track your bidding history      ┃
┃ 🎯 Get AI-powered recommendations ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

💡 <i>Login or register to start trading!</i>"""
    
    await update.message.reply_text(welcome_text, parse_mode='HTML')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Help command"""
    await start_command(update, context)

async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel current operation"""
    context.user_data.clear()
    await update.message.reply_text(
        "❌ Operation cancelled.",
        parse_mode='HTML'
    )
    return ConversationHandler.END

# Authentication handlers
async def login_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start login flow"""
    if context.user_data.get('auth_token'):
        await update.message.reply_text(
            "✅ <b>Already Logged In</b>\n\n"
            f"You're logged in as: <code>{html.escape(context.user_data.get('username', 'Unknown'))}</code>\n\n"
            "Use /logout to switch accounts.",
            parse_mode='HTML'
        )
        return ConversationHandler.END
    
    await update.message.reply_text(
        "🔐 <b>LOGIN</b>\n\n"
        "Enter your username:",
        parse_mode='HTML'
    )
    return WAITING_USERNAME

async def handle_username(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle username input"""
    username = update.message.text.strip()
    context.user_data['login_username'] = username
    
    await update.message.reply_text(
        f"👤 Username: <code>{html.escape(username)}</code>\n\n"
        "🔑 Enter your password:",
        parse_mode='HTML'
    )
    return WAITING_PASSWORD

async def handle_password(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle password input"""
    password = update.message.text.strip()
    username = context.user_data.get('login_username')
    
    # Check Django server connection
    try:
        test_response = requests.get(f"{API_BASE_URL.replace('/api/marketplace', '')}/", timeout=5)
    except:
        await update.message.reply_text(
            "❌ <b>Connection Error</b>\n\n"
            "Cannot connect to Django server. Please make sure:\n"
            "1. Django server is running on port 8000\n"
            "2. Server URL is correct in .env file\n\n"
            "💡 Start Django server: <code>START_SERVER.bat</code>",
            parse_mode='HTML'
        )
        return WAITING_USERNAME
    
    await update.message.reply_text("⏳ Authenticating...", parse_mode='HTML')
    
    token = get_user_token(username, password)
    
    if token:
        # Get user profile to determine user type
        headers = get_auth_headers(token)
        user_type = None
        
        # Method 1: Check if user has seller listings (most reliable)
        try:
            listings_response = requests.get(f"{API_BASE_URL}/listings/?seller={username}", headers=headers, timeout=10)
            if listings_response.status_code == 200:
                listings = listings_response.json()
                if listings:
                    user_type = 'seller'
                    print(f"✅ Determined user_type as 'seller' (has {len(listings)} listings)")
        except Exception as e:
            print(f"⚠️  Error checking listings: {e}")
        
        # Method 2: Get profile from API (if not determined yet)
        if user_type is None:
            try:
                profile_response = requests.get(f"{API_BASE_URL}/me/profile/", headers=headers, timeout=10)
                if profile_response.status_code == 200:
                    profile = profile_response.json()
                    user_type = profile.get('user_type')
                    print(f"✅ Got user_type from profile: {user_type}")
                else:
                    print(f"⚠️  Profile endpoint returned {profile_response.status_code}")
            except Exception as e:
                print(f"⚠️  Error getting profile: {e}")
        
        # Method 3: Check if user can create listings (seller permission check)
        if user_type is None:
            try:
                # Try to access seller-only endpoint to determine type
                test_response = requests.get(f"{API_BASE_URL}/listings/create/", headers=headers, timeout=5)
                # If we get 403, they're buyer; if 405 (method not allowed) or other, might be seller
                # Actually, better to check by trying to create a listing
                # But simpler: check if username matches common seller patterns or check groups
                # For now, default to checking if they have any seller activity
                pass
            except:
                pass
        
        # Final fallback: default to buyer if still unknown
        if user_type is None:
            user_type = 'buyer'
            print(f"⚠️  Could not determine user_type, defaulting to 'buyer'")
        
        # Double-check: If user has listings, they MUST be a seller
        if user_type == 'buyer':
            try:
                listings_check = requests.get(f"{API_BASE_URL}/listings/?seller={username}", headers=headers, timeout=5)
                if listings_check.status_code == 200:
                    seller_listings = listings_check.json()
                    if seller_listings:
                        user_type = 'seller'
                        print(f"✅ Override: Changed to 'seller' (user has {len(seller_listings)} listings)")
            except:
                pass
        
        context.user_data['auth_token'] = token
        context.user_data['username'] = username
        context.user_data['user_type'] = user_type
        
        role_text = "SELLER" if user_type == 'seller' else "BUYER"
        role_emoji = "👤" if user_type == 'seller' else "🛒"
        
        await update.message.reply_text(
            f"""╔═══════════════════════════════════════╗
║   ✅ <b>LOGIN SUCCESSFUL!</b> ✅        ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  👤 <b>User:</b> <code>{html.escape(username)}</code>      │
│  {role_emoji} <b>Role:</b> <b>{role_text}</b>              │
└─────────────────────────────────────┘

💡 Use /start to see your dashboard!""",
            parse_mode='HTML'
        )
        
        context.user_data.pop('login_username', None)
        return ConversationHandler.END
    else:
        await update.message.reply_text(
            "❌ <b>Login Failed</b>\n\n"
            "Invalid username or password. Please try again.\n\n"
            "💡 Use /register to create a new account.",
            parse_mode='HTML'
        )
        return WAITING_USERNAME

async def logout_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Logout command"""
    username = context.user_data.get('username', 'User')
    context.user_data.clear()
    
    logout_msg = f"""╔═══════════════════════════════════════╗
║   👋 <b>LOGGED OUT</b> 👋              ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  👤 <b>Goodbye,</b> {html.escape(username)}!        │
│  Thanks for using Sahyog!           │
└─────────────────────────────────────┘

╔═══════════════════════════════════════╗
║   💡 <b>WHAT'S NEXT?</b> 💡            ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 🔑 /login                          ┃
┃    Login with different account    ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ ✨ /register                       ┃
┃    Create a new account            ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 🏠 /start                          ┃
┃    View welcome message            ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

💡 <i>Switch between seller and buyer accounts anytime!</i>"""
    
    await update.message.reply_text(logout_msg, parse_mode='HTML')

# Registration handlers
async def register_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start registration flow"""
    await update.message.reply_text(
        "📝 <b>REGISTRATION</b>\n\n"
        "Enter your desired username:",
        parse_mode='HTML'
    )
    return WAITING_REGISTER_USERNAME

async def handle_register_username(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle registration username"""
    username = update.message.text.strip()
    context.user_data['register_username'] = username
    
    await update.message.reply_text(
        f"👤 Username: <code>{html.escape(username)}</code>\n\n"
        "🔑 Enter your password:",
        parse_mode='HTML'
    )
    return WAITING_REGISTER_PASSWORD

async def handle_register_password(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle registration password"""
    password = update.message.text.strip()
    context.user_data['register_password'] = password
    
    keyboard = [
        [InlineKeyboardButton("👤 Seller", callback_data="register_seller")],
        [InlineKeyboardButton("🛒 Buyer", callback_data="register_buyer")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "🎭 <b>Select your role:</b>",
        reply_markup=reply_markup,
        parse_mode='HTML'
    )
    return WAITING_REGISTER_TYPE

async def handle_register_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle registration type selection"""
    query = update.callback_query
    await query.answer()
    
    user_type = 'seller' if query.data == 'register_seller' else 'buyer'
    username = context.user_data.get('register_username')
    password = context.user_data.get('register_password')
    
    await query.edit_message_text("⏳ Creating account...", parse_mode='HTML')
    
    user_data = create_user(username, password, user_type)
    
    if user_data:
        await query.edit_message_text(
            f"✅ <b>ACCOUNT CREATED!</b> ✅\n\n"
            f"👤 <b>Username:</b> <code>{html.escape(username)}</code>\n"
            f"🎭 <b>Role:</b> <b>{user_type.upper()}</b>\n\n"
            f"💡 Use /login to login now.",
            parse_mode='HTML'
        )
    else:
        await query.edit_message_text(
            "❌ <b>Registration Failed</b>\n\n"
            "Username might already exist. Please try again with /register",
            parse_mode='HTML'
        )
    
    context.user_data.pop('register_username', None)
    context.user_data.pop('register_password', None)
    return ConversationHandler.END

# Listing creation handlers
async def create_listing_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start listing creation"""
    token = context.user_data.get('auth_token')
    if not token:
        await update.message.reply_text(
            "❌ <b>Authentication Required</b>\n\n"
            "Please login first using /login",
            parse_mode='HTML'
        )
        return ConversationHandler.END
    
    user_type = context.user_data.get('user_type')
    if user_type != 'seller':
        await update.message.reply_text(
            f"❌ <b>Seller Access Required</b>\n\n"
            f"You're currently logged in as <b>{user_type or 'Unknown'}</b>.\n\n"
            f"💡 Use /logout to switch to a seller account.",
            parse_mode='HTML'
        )
        return ConversationHandler.END
    
    # Get commodities
    headers = get_auth_headers(token)
    try:
        response = requests.get(f"{API_BASE_URL}/commodities/", headers=headers, timeout=10)
        if response.status_code == 200:
            commodities = response.json()
            context.user_data['commodities'] = commodities
            
            commodities_text = "📦 <b>SELECT COMMODITY</b>\n\n"
            for idx, commodity in enumerate(commodities[:10], 1):
                commodities_text += f"{idx}. {html.escape(commodity.get('name', 'Unknown'))}\n"
            commodities_text += "\n💡 Enter commodity name or number:"
            
            await update.message.reply_text(commodities_text, parse_mode='HTML')
            return WAITING_COMMODITY
        else:
            await update.message.reply_text(
                "❌ Error fetching commodities. Please try again.",
                parse_mode='HTML'
            )
            return ConversationHandler.END
    except Exception as e:
        await update.message.reply_text(
            f"❌ Error: {str(e)}",
            parse_mode='HTML'
        )
        return ConversationHandler.END

async def handle_commodity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle commodity selection"""
    commodities = context.user_data.get('commodities', [])
    user_input = update.message.text.strip()
    
    selected_commodity = None
    
    # Try to match by number
    try:
        idx = int(user_input) - 1
        if 0 <= idx < len(commodities):
            selected_commodity = commodities[idx]
    except ValueError:
        # Try to match by name
        for commodity in commodities:
            if commodity.get('name', '').lower() == user_input.lower():
                selected_commodity = commodity
                break
    
    if not selected_commodity:
        await update.message.reply_text(
            "❌ Invalid commodity. Please enter a valid commodity name or number.",
            parse_mode='HTML'
        )
        return WAITING_COMMODITY
    
    context.user_data['selected_commodity_id'] = selected_commodity.get('id')
    context.user_data['selected_commodity_name'] = selected_commodity.get('name', 'Unknown')
    
    await update.message.reply_text(
        f"✅ Commodity: <b>{html.escape(selected_commodity.get('name', 'Unknown'))}</b>\n\n"
        "⚖️ Enter quantity in kg:\n"
        "💡 <i>Example: 100.5</i>",
        parse_mode='HTML'
    )
    return WAITING_QUANTITY

async def handle_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle quantity input"""
    try:
        quantity = float(update.message.text.strip())
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        context.user_data['listing_quantity'] = quantity
        
        await update.message.reply_text(
            f"✅ Quantity: <b>{format_quantity(quantity)}</b>\n\n"
            "💰 Enter starting price per kg:\n"
            "💡 <i>Example: 50.00</i>",
            parse_mode='HTML'
        )
        return WAITING_STARTING_PRICE
    except ValueError:
        await update.message.reply_text(
            "❌ Invalid quantity. Please enter a valid number.",
            parse_mode='HTML'
        )
        return WAITING_QUANTITY

async def handle_starting_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle starting price input"""
    try:
        price = float(update.message.text.strip())
        if price <= 0:
            raise ValueError("Price must be positive")
        context.user_data['listing_starting_price'] = price
        
        await update.message.reply_text(
            f"✅ Starting Price: <b>{format_currency(price)}</b>\n\n"
            "📅 Enter auction duration in days:\n"
            "💡 <i>Example: 7 (for 7 days)</i>",
            parse_mode='HTML'
        )
        return WAITING_AUCTION_DAYS
    except ValueError:
        await update.message.reply_text(
            "❌ Invalid price. Please enter a valid number.",
            parse_mode='HTML'
        )
        return WAITING_STARTING_PRICE

async def handle_auction_days(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle auction duration input"""
    try:
        days = int(update.message.text.strip())
        if days <= 0:
            raise ValueError("Days must be positive")
        context.user_data['auction_days'] = days
        
        await update.message.reply_text(
            f"✅ Auction Duration: <b>{days} days</b>\n\n"
            "📸 <b>Now upload an image for your listing:</b>\n"
            "💡 Send a photo of the commodity",
            parse_mode='HTML'
        )
        return WAITING_IMAGE
    except ValueError:
        await update.message.reply_text(
            "❌ Invalid number of days. Please enter a positive integer.",
            parse_mode='HTML'
        )
        return WAITING_AUCTION_DAYS

async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle image upload"""
    if not update.message.photo:
        await update.message.reply_text(
            "❌ Please send a photo. Upload an image for your listing.",
            parse_mode='HTML'
        )
        return WAITING_IMAGE
    
    # Get the largest photo
    photo = update.message.photo[-1]
    token = context.user_data.get('auth_token')
    
    await update.message.reply_text("⏳ Creating listing...", parse_mode='HTML')
    
    try:
        # Download photo
        file = await context.bot.get_file(photo.file_id)
        photo_bytes = BytesIO()
        await file.download_to_memory(photo_bytes)
        photo_bytes.seek(0)
        
        # Prepare listing data
        commodity_id = context.user_data.get('selected_commodity_id')
        quantity = context.user_data.get('listing_quantity')
        starting_price = context.user_data.get('listing_starting_price')
        auction_days = context.user_data.get('auction_days')
        
        # Calculate auction end date
        auction_ends_at = datetime.now() + timedelta(days=auction_days)
        
        # Create listing with image
        headers = get_auth_headers(token)
        files = {
            'image': ('listing.jpg', photo_bytes, 'image/jpeg')
        }
        data = {
            'commodity': commodity_id,
            'quantity_kg': quantity,
            'starting_price': starting_price,
            'auction_ends_at': auction_ends_at.isoformat(),
            'status': 'LIVE'
        }
        
        response = requests.post(
            f"{API_BASE_URL}/listings/create/",
            headers={'Authorization': headers['Authorization']},
            files=files,
            data=data,
            timeout=30
        )
        
        if response.status_code == 201:
            listing = response.json()
            listing_id = listing.get('id')
            
            success_msg = f"""╔═══════════════════════════════════════╗
║   ✅ <b>LISTING CREATED!</b> ✅          ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  📋 <b>Listing ID:</b> <code>{listing_id}</code>      │
│  📦 <b>Commodity:</b> {html.escape(context.user_data.get('selected_commodity_name', 'Unknown'))} │
│  ⚖️ <b>Quantity:</b> {format_quantity(quantity)}     │
│  💰 <b>Starting:</b> {format_currency(starting_price)} │
│  📅 <b>Ends:</b> {auction_ends_at.strftime('%Y-%m-%d %H:%M')} │
└─────────────────────────────────────┘

🎉 <b>Your listing is now LIVE!</b>
💡 Buyers can start bidding now."""
            
            await update.message.reply_text(success_msg, parse_mode='HTML')
            
            # Clear context
            context.user_data.pop('selected_commodity_id', None)
            context.user_data.pop('selected_commodity_name', None)
            context.user_data.pop('listing_quantity', None)
            context.user_data.pop('listing_starting_price', None)
            context.user_data.pop('auction_days', None)
            context.user_data.pop('commodities', None)
            
            return ConversationHandler.END
        else:
            error_msg = response.json().get('error', 'Unknown error')
            await update.message.reply_text(
                f"❌ <b>Error creating listing:</b>\n\n<code>{html.escape(str(error_msg))}</code>",
                parse_mode='HTML'
            )
            return WAITING_IMAGE
    except Exception as e:
        print(f"Listing creation error: {e}")
        await update.message.reply_text(
            f"❌ <b>Error creating listing:</b>\n\n<code>{html.escape(str(e))}</code>",
            parse_mode='HTML'
        )
        return WAITING_IMAGE

# Buyer commands
async def browse_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Browse all listings"""
    token = context.user_data.get('auth_token')
    if not token:
        await update.message.reply_text(
            "❌ <b>Authentication Required</b>\n\n"
            "Please login first using /login",
            parse_mode='HTML'
        )
        return
    
    user_type = context.user_data.get('user_type')
    if user_type == 'seller':
        await update.message.reply_text(
            "💡 <b>You're logged in as Seller</b>\n\n"
            "To browse listings as a buyer:\n"
            "1. Use /logout\n"
            "2. Login with a buyer account\n"
            "3. Then use /browse\n\n"
            "Or use /my_listings to see your seller listings.",
            parse_mode='HTML'
        )
        return
    
    try:
        headers = get_auth_headers(token)
        response = requests.get(f"{API_BASE_URL}/listings/", headers=headers, timeout=10)
        if response.status_code == 200:
            listings = response.json()
            if listings:
                msg = f"""🛒 <b>AVAILABLE LISTINGS</b> 🛒

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 <b>Total Available:</b> {len(listings)}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

"""
                
                for listing in listings[:10]:
                    listing_id = listing.get('id')
                    commodity_name = listing.get('commodity_name') or listing.get('commodity', {}).get('name', 'Unknown')
                    if isinstance(commodity_name, dict):
                        commodity_name = commodity_name.get('name', 'Unknown')
                    quantity = listing.get('quantity_kg', 0)
                    starting_price = listing.get('starting_price', 0)
                    status = listing.get('status', 'UNKNOWN')
                    time_remaining = listing.get('time_remaining_seconds', 0)
                    bid_count = len(listing.get('bids', []))
                    seller_username = listing.get('seller_username', 'Unknown')
                    
                    bids = listing.get('bids', [])
                    highest_bid = None
                    if bids:
                        highest_bid = max(bids, key=lambda x: float(x.get('amount', 0)))
                    
                    msg += f"📋 <b>Listing #{listing_id}</b>\n"
                    msg += f"📦 <b>{html.escape(str(commodity_name))}</b>\n"
                    msg += f"👤 Seller: {html.escape(seller_username)}\n"
                    msg += f"⚖️ Quantity: {format_quantity(quantity)}\n"
                    msg += f"💰 Starting: {format_currency(starting_price)}\n"
                    if highest_bid:
                        msg += f"🏆 Highest Bid: {format_currency(highest_bid.get('amount', 0))}\n"
                    msg += f"⏰ Time Left: {format_time_remaining(time_remaining)}\n"
                    msg += f"🔢 Bids: {bid_count}\n"
                    msg += f"📊 Status: <b>{status}</b>\n"
                    msg += f"💡 Use /listing {listing_id} for details\n"
                    msg += f"💰 Use /bid {listing_id} to place bid\n\n"
                    msg += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                
                if len(listings) > 10:
                    msg += f"<i>Showing 10 of {len(listings)} listings. Use /listing &lt;id&gt; to view more.</i>"
                
                await update.message.reply_text(msg, parse_mode='HTML')
            else:
                await update.message.reply_text(
                    "📭 <b>No Listings Available</b>\n\n"
                    "There are no active listings at the moment.\n\n"
                    "💡 Check back later or create listings as a seller!",
                    parse_mode='HTML'
                )
        else:
            await update.message.reply_text(
                "❌ Error fetching listings. Please try again.",
                parse_mode='HTML'
            )
    except Exception as e:
        print(f"Browse error: {e}")
        await update.message.reply_text(
            f"❌ <b>Error connecting to marketplace:</b>\n\n<code>{html.escape(str(e))}</code>",
            parse_mode='HTML'
        )

async def listing_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View listing details"""
    token = context.user_data.get('auth_token')
    if not token:
        await update.message.reply_text(
            "❌ <b>Authentication Required</b>\n\n"
            "Please login first using /login",
            parse_mode='HTML'
        )
        return
    
    if not context.args:
        await update.message.reply_text(
            "❌ <b>Usage:</b> /listing &lt;listing_id&gt;\n\n"
            "💡 <i>Example:</i> /listing 1",
            parse_mode='HTML'
        )
        return
    
    try:
        listing_id = int(context.args[0])
        headers = get_auth_headers(token)
        response = requests.get(f"{API_BASE_URL}/listings/{listing_id}/", headers=headers, timeout=10)
        
        if response.status_code == 200:
            listing = response.json()
            
            commodity_name = listing.get('commodity_name') or listing.get('commodity', {}).get('name', 'Unknown')
            if isinstance(commodity_name, dict):
                commodity_name = commodity_name.get('name', 'Unknown')
            
            msg = f"""📋 <b>LISTING DETAILS</b> 📋

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>Listing ID:</b> <code>{listing_id}</code>
📦 <b>Commodity:</b> <b>{html.escape(str(commodity_name))}</b>
👤 <b>Seller:</b> {html.escape(listing.get('seller_username', 'Unknown'))}
⚖️ <b>Quantity:</b> {format_quantity(listing.get('quantity_kg', 0))}
💰 <b>Starting Price:</b> {format_currency(listing.get('starting_price', 0))}
📊 <b>Status:</b> <b>{listing.get('status', 'UNKNOWN')}</b>
⏰ <b>Time Remaining:</b> {format_time_remaining(listing.get('time_remaining_seconds', 0))}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>💰 Bidding Information:</b>"""
            
            bids = listing.get('bids', [])
            if bids:
                sorted_bids = sorted(bids, key=lambda x: float(x.get('amount', 0)), reverse=True)
                highest_bid = sorted_bids[0]
                if highest_bid:
                    msg += f"\n🏆 <b>Highest Bid:</b> {format_currency(highest_bid.get('amount', 0))}"
                    msg += f"\n👤 <b>Bidder:</b> {html.escape(highest_bid.get('bidder_username', 'Unknown'))}"
                msg += f"\n🔢 <b>Total Bids:</b> {len(bids)}"
            else:
                msg += "\n📭 No bids yet. Be the first to bid!"
            
            image_url = listing.get('image_url')
            if image_url:
                try:
                    await update.message.reply_photo(
                        photo=image_url,
                        caption=msg,
                        parse_mode='HTML'
                    )
                except:
                    await update.message.reply_text(msg, parse_mode='HTML')
            else:
                await update.message.reply_text(msg, parse_mode='HTML')
            
            user_type = context.user_data.get('user_type')
            if user_type == 'buyer' and listing.get('status') == 'LIVE':
                keyboard = [[InlineKeyboardButton("💰 Place Bid", callback_data=f"bid_{listing_id}")]]
                reply_markup = InlineKeyboardMarkup(keyboard)
                await update.message.reply_text(
                    f"💡 <b>Want to bid?</b> Click the button below or use /bid {listing_id}",
                    reply_markup=reply_markup,
                    parse_mode='HTML'
                )
        else:
            await update.message.reply_text(
                "❌ Listing not found or you don't have access.",
                parse_mode='HTML'
            )
    except ValueError:
        await update.message.reply_text(
            "❌ Invalid listing ID. Please provide a valid number.",
            parse_mode='HTML'
        )
    except Exception as e:
        print(f"Listing detail error: {e}")
        await update.message.reply_text(
            "❌ Error fetching listing details. Please try again.",
            parse_mode='HTML'
        )

async def bid_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start bid placement flow"""
    # Get message object - handle both command and callback query
    message = update.message
    if not message and update.callback_query:
        message = update.callback_query.message
    
    if not message:
        return ConversationHandler.END
    
    token = context.user_data.get('auth_token')
    if not token:
        await message.reply_text(
            "❌ <b>Authentication Required</b>\n\n"
            "Please login first using /login",
            parse_mode='HTML'
        )
        return ConversationHandler.END
    
    user_type = context.user_data.get('user_type')
    username = context.user_data.get('username')
    
    if user_type != 'buyer':
        await message.reply_text(
            f"❌ <b>Buyer Access Required</b>\n\n"
            f"You're currently logged in as <b>{user_type or 'Unknown'}</b>.\n\n"
            f"💡 <b>To place bids:</b>\n"
            f"1. Use /logout\n"
            f"2. Login with a buyer account\n"
            f"3. Then use /bid &lt;listing_id&gt;\n\n"
            f"Or register a new buyer account: /register",
            parse_mode='HTML'
        )
        return ConversationHandler.END
    
    if not context.args:
        await message.reply_text(
            "❌ <b>Usage:</b> /bid &lt;listing_id&gt;\n\n"
            "💡 <i>Example:</i> /bid 1",
            parse_mode='HTML'
        )
        return ConversationHandler.END
    
    try:
        listing_id = int(context.args[0])
        headers = get_auth_headers(token)
        response = requests.get(f"{API_BASE_URL}/listings/{listing_id}/", headers=headers, timeout=10)
        
        if response.status_code == 200:
            listing = response.json()
            
            if listing.get('status') != 'LIVE':
                await message.reply_text(
                    "❌ This listing is not available for bidding.",
                    parse_mode='HTML'
                )
                return ConversationHandler.END
            
            bids = listing.get('bids', [])
            current_highest = listing.get('starting_price', 0)
            if bids:
                current_highest = max(bids, key=lambda x: float(x.get('amount', 0))).get('amount', current_highest)
            
            context.user_data['bid_listing_id'] = listing_id
            context.user_data['bid_current_highest'] = float(current_highest)
            
            commodity_name = listing.get('commodity_name') or listing.get('commodity', {}).get('name', 'Unknown')
            if isinstance(commodity_name, dict):
                commodity_name = commodity_name.get('name', 'Unknown')
            
            msg = f"""╔═══════════════════════════════════════╗
║   💰 <b>PLACE A BID</b> 💰              ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  📋 <b>Listing ID:</b> <code>{listing_id}</code>      │
│  📦 <b>Commodity:</b> {html.escape(str(commodity_name))} │
│  ⚖️ <b>Quantity:</b> {format_quantity(listing.get('quantity_kg', 0))} │
└─────────────────────────────────────┘

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 💰 <b>Current Highest:</b>          ┃
┃    {format_currency(current_highest)}            ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

💡 Enter your bid amount (must be higher):"""
            
            await message.reply_text(msg, parse_mode='HTML')
            return WAITING_BID_AMOUNT
        else:
            await message.reply_text(
                "❌ Listing not found.",
                parse_mode='HTML'
            )
            return ConversationHandler.END
    except ValueError:
        await message.reply_text(
            "❌ Invalid listing ID.",
            parse_mode='HTML'
        )
        return ConversationHandler.END
    except Exception as e:
        print(f"Bid start error: {e}")
        await message.reply_text(
            "❌ Error fetching listing. Please try again.",
            parse_mode='HTML'
        )
        return ConversationHandler.END

async def handle_bid_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle bid amount input"""
    try:
        # Get and validate input
        if not update.message or not update.message.text:
            await update.message.reply_text(
                "❌ <b>Invalid Input</b>\n\n"
                "Please enter a valid bid amount (number).",
                parse_mode='HTML'
            )
            return WAITING_BID_AMOUNT
        
        user_input = update.message.text.strip()
        
        # Try to parse as float
        try:
            bid_amount = float(user_input)
        except ValueError:
            await update.message.reply_text(
                f"❌ <b>Invalid Amount</b>\n\n"
                f"<code>{html.escape(user_input)}</code> is not a valid number.\n\n"
                f"💡 Please enter a number (e.g., 60, 60.50, 100.00):",
                parse_mode='HTML'
            )
            return WAITING_BID_AMOUNT
        
        # Validate positive amount
        if bid_amount <= 0:
            await update.message.reply_text(
                "❌ <b>Invalid Amount</b>\n\n"
                "Bid amount must be greater than 0.\n\n"
                "💡 Please enter a positive number:",
                parse_mode='HTML'
            )
            return WAITING_BID_AMOUNT
        
        listing_id = context.user_data.get('bid_listing_id')
        current_highest = context.user_data.get('bid_current_highest', 0)
        
        if not listing_id:
            await update.message.reply_text(
                "❌ <b>Error</b>\n\n"
                "Listing information not found. Please start over with /bid &lt;listing_id&gt;",
                parse_mode='HTML'
            )
            return ConversationHandler.END
        
        # Check if bid is higher than current highest
        if bid_amount <= current_highest:
            await update.message.reply_text(
                f"❌ <b>Bid Too Low</b>\n\n"
                f"Your bid of {format_currency(bid_amount)} must be higher than the current highest bid of {format_currency(current_highest)}.\n\n"
                f"💡 Enter a higher amount (minimum: {format_currency(current_highest + 0.01)}):",
                parse_mode='HTML'
            )
            return WAITING_BID_AMOUNT
        
        token = context.user_data.get('auth_token')
        if not token:
            await update.message.reply_text(
                "❌ <b>Authentication Required</b>\n\n"
                "Please login first using /login",
                parse_mode='HTML'
            )
            return ConversationHandler.END
        
        headers = get_auth_headers(token)
        
        await update.message.reply_text("⏳ Placing bid...", parse_mode='HTML')
        
        # Use correct API endpoint - /bids/ not /bids/create/
        response = requests.post(
            f"{API_BASE_URL}/bids/",
            headers=headers,
            json={'listing': listing_id, 'amount': str(bid_amount)},  # Send as string for DecimalField
            timeout=10
        )
        
        if response.status_code == 201:
            bid_data = response.json()
            await update.message.reply_text(
                f"""╔═══════════════════════════════════════╗
║   ✅ <b>BID PLACED!</b> ✅              ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  💰 <b>Amount:</b> {format_currency(bid_amount)}        │
│  📋 <b>Listing ID:</b> <code>{listing_id}</code>      │
└─────────────────────────────────────┘

💡 Use /my_bids to track or /listing {listing_id}""",
                parse_mode='HTML'
            )
            
            # Clear bid context
            context.user_data.pop('bid_listing_id', None)
            context.user_data.pop('bid_current_highest', None)
            return ConversationHandler.END
        else:
            # Handle API errors
            try:
                error_data = response.json()
                # Check for different error formats
                error_msg = (
                    error_data.get('amount', [''])[0] if isinstance(error_data.get('amount'), list)
                    else error_data.get('amount', '')
                    or error_data.get('error', '')
                    or error_data.get('detail', '')
                    or error_data.get('non_field_errors', [''])[0] if isinstance(error_data.get('non_field_errors'), list)
                    else error_data.get('non_field_errors', '')
                    or 'Unknown error'
                )
            except:
                error_msg = f"HTTP {response.status_code}: {response.text[:200]}"
            
            await update.message.reply_text(
                f"❌ <b>Bid Failed</b>\n\n"
                f"<code>{html.escape(str(error_msg))}</code>\n\n"
                f"💡 Please try again with a different amount:",
                parse_mode='HTML'
            )
            return WAITING_BID_AMOUNT
            
    except Exception as e:
        print(f"Bid amount error: {e}")
        import traceback
        traceback.print_exc()
        await update.message.reply_text(
            f"❌ <b>Error placing bid:</b>\n\n"
            f"<code>{html.escape(str(e))}</code>\n\n"
            f"💡 Please try again or use /cancel to start over.",
            parse_mode='HTML'
        )
        return WAITING_BID_AMOUNT

async def my_bids_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View buyer's bids"""
    token = context.user_data.get('auth_token')
    if not token:
        await update.message.reply_text(
            "❌ <b>Authentication Required</b>\n\n"
            "Please login first using /login",
            parse_mode='HTML'
        )
        return
    
    user_type = context.user_data.get('user_type')
    username = context.user_data.get('username')
    
    if user_type != 'buyer':
        await update.message.reply_text(
            f"❌ <b>Buyer Access Required</b>\n\n"
            f"You're currently logged in as <b>{user_type or 'Unknown'}</b>.\n\n"
            f"💡 Use /logout to switch to a buyer account.",
            parse_mode='HTML'
        )
        return
    
    try:
        headers = get_auth_headers(token)
        response = requests.get(f"{API_BASE_URL}/listings/", headers=headers, timeout=10)
        
        if response.status_code == 200:
            all_listings = response.json()
            my_bids = []
            
            for listing in all_listings:
                bids = listing.get('bids', [])
                for bid in bids:
                    if bid.get('bidder_username') == username:
                        commodity_name = listing.get('commodity_name') or listing.get('commodity', {}).get('name', 'Unknown')
                        if isinstance(commodity_name, dict):
                            commodity_name = commodity_name.get('name', 'Unknown')
                        my_bids.append({
                            'listing_id': listing.get('id'),
                            'commodity': commodity_name,
                            'amount': bid.get('amount', 0),
                            'is_winning': bid.get('is_winning_bid', False),
                            'status': listing.get('status', 'UNKNOWN')
                        })
            
            if my_bids:
                msg = f"""💰 <b>YOUR BIDS</b> 💰

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 <b>Total Bids:</b> {len(my_bids)}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

"""
                for bid_info in my_bids[:10]:
                    status_icon = "🏆" if bid_info['is_winning'] else "📊"
                    msg += f"{status_icon} <b>Listing #{bid_info['listing_id']}</b>\n"
                    msg += f"📦 {html.escape(str(bid_info['commodity']))}\n"
                    msg += f"💰 Bid: {format_currency(bid_info['amount'])}\n"
                    msg += f"📊 Status: <b>{bid_info['status']}</b>\n"
                    msg += f"💡 /listing {bid_info['listing_id']}\n\n"
                    msg += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                
                await update.message.reply_text(msg, parse_mode='HTML')
            else:
                await update.message.reply_text(
                    "📭 <b>No Bids Found</b>\n\n"
                    "You haven't placed any bids yet.\n\n"
                    "💡 Use /browse to see available listings!",
                    parse_mode='HTML'
                )
        else:
            await update.message.reply_text(
                "❌ Error fetching your bids. Please try again.",
                parse_mode='HTML'
            )
    except Exception as e:
        print(f"My bids error: {e}")
        await update.message.reply_text(
            f"❌ <b>Error:</b>\n\n<code>{html.escape(str(e))}</code>",
            parse_mode='HTML'
        )

# Seller commands
async def my_listings_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View seller's listings"""
    token = context.user_data.get('auth_token')
    if not token:
        await update.message.reply_text(
            "❌ <b>Authentication Required</b>\n\n"
            "Please login first using /login",
            parse_mode='HTML'
        )
        return
    
    user_type = context.user_data.get('user_type')
    username = context.user_data.get('username')
    
    if user_type != 'seller':
        await update.message.reply_text(
            f"❌ <b>Seller Access Required</b>\n\n"
            f"Only sellers can view their listings.\n"
            f"Your current role: <b>{user_type or 'Unknown'}</b>\n\n"
            f"💡 Use /logout to switch accounts",
            parse_mode='HTML'
        )
        return
    
    try:
        headers = get_auth_headers(token)
        response = requests.get(f"{API_BASE_URL}/listings/?seller={username}", headers=headers, timeout=10)
        
        if response.status_code == 200:
            listings = response.json()
            if listings:
                msg = f"""📋 <b>YOUR LISTINGS</b> 📋

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

👤 <b>Seller:</b> <code>{html.escape(username)}</code>
📊 <b>Total Listings:</b> {len(listings)}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

"""
                
                for listing in listings[:10]:
                    listing_id = listing.get('id')
                    commodity_name = listing.get('commodity_name') or listing.get('commodity', {}).get('name', 'Unknown')
                    if isinstance(commodity_name, dict):
                        commodity_name = commodity_name.get('name', 'Unknown')
                    quantity = listing.get('quantity_kg', 0)
                    starting_price = listing.get('starting_price', 0)
                    status = listing.get('status', 'UNKNOWN')
                    time_remaining = listing.get('time_remaining_seconds', 0)
                    bid_count = len(listing.get('bids', []))
                    
                    bids = listing.get('bids', [])
                    highest_bid = None
                    if bids:
                        highest_bid = max(bids, key=lambda x: float(x.get('amount', 0)))
                    
                    msg += f"┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓\n"
                    msg += f"┃ 📋 <b>Listing #{listing_id}</b>              ┃\n"
                    msg += f"┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫\n"
                    msg += f"┃ 📦 {html.escape(str(commodity_name))}        ┃\n"
                    msg += f"┃ ⚖️ {format_quantity(quantity)}              ┃\n"
                    msg += f"┃ 💰 Starting: {format_currency(starting_price)}    ┃\n"
                    if highest_bid:
                        msg += f"┃ 🏆 Highest: {format_currency(highest_bid.get('amount', 0))}      ┃\n"
                    msg += f"┃ ⏰ Time: {format_time_remaining(time_remaining)}          ┃\n"
                    msg += f"┃ 🔢 Bids: <b>{bid_count}</b>                  ┃\n"
                    msg += f"┃ 📊 Status: <b>{status}</b>              ┃\n"
                    msg += f"┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛\n"
                    msg += f"💡 /view_bids {listing_id}\n\n"
                
                if len(listings) > 10:
                    msg += f"<i>Showing 10 of {len(listings)} listings</i>"
                
                await update.message.reply_text(msg, parse_mode='HTML')
            else:
                await update.message.reply_text(
                    "📭 <b>No Listings Found</b>\n\n"
                    "You haven't created any listings yet.\n\n"
                    "💡 Use /create_listing to create your first listing!",
                    parse_mode='HTML'
                )
        else:
            error_msg = f"Error {response.status_code}"
            try:
                error_data = response.json()
                error_msg = error_data.get('error', error_msg)
            except:
                pass
            await update.message.reply_text(
                f"❌ <b>Error fetching listings:</b>\n\n<code>{html.escape(str(error_msg))}</code>",
                parse_mode='HTML'
            )
    except Exception as e:
        print(f"My listings error: {e}")
        await update.message.reply_text(
            f"❌ <b>Error fetching listings:</b>\n\n<code>{html.escape(str(e))}</code>",
            parse_mode='HTML'
        )

async def view_bids_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View bids on a listing"""
    token = context.user_data.get('auth_token')
    if not token:
        await update.message.reply_text(
            "❌ <b>Authentication Required</b>\n\n"
            "Please login first using /login",
            parse_mode='HTML'
        )
        return
    
    if not context.args:
        await update.message.reply_text(
            "❌ <b>Usage:</b> /view_bids &lt;listing_id&gt;\n\n"
            "💡 <i>Example:</i> /view_bids 1",
            parse_mode='HTML'
        )
        return
    
    try:
        listing_id = int(context.args[0])
        headers = get_auth_headers(token)
        response = requests.get(f"{API_BASE_URL}/listings/{listing_id}/", headers=headers, timeout=10)
        
        if response.status_code == 200:
            listing = response.json()
            bids = listing.get('bids', [])
            
            if bids:
                sorted_bids = sorted(bids, key=lambda x: float(x.get('amount', 0)), reverse=True)
                
                commodity_name = listing.get('commodity_name') or listing.get('commodity', {}).get('name', 'Unknown')
                if isinstance(commodity_name, dict):
                    commodity_name = commodity_name.get('name', 'Unknown')
                
                msg = f"""💰 <b>BIDS ON LISTING #{listing_id}</b> 💰

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📦 <b>Commodity:</b> {html.escape(str(commodity_name))}
🔢 <b>Total Bids:</b> {len(bids)}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

"""
                for idx, bid in enumerate(sorted_bids[:10], 1):
                    winner_icon = "🏆" if bid.get('is_winning_bid', False) else f"{idx}."
                    msg += f"{winner_icon} <b>{format_currency(bid.get('amount', 0))}</b>\n"
                    msg += f"   👤 {html.escape(bid.get('bidder_username', 'Unknown'))}\n"
                    msg += f"   📅 {bid.get('created_at', 'Unknown')[:10]}\n\n"
                
                if len(bids) > 10:
                    msg += f"<i>Showing top 10 of {len(bids)} bids</i>"
                
                await update.message.reply_text(msg, parse_mode='HTML')
            else:
                await update.message.reply_text(
                    f"📭 <b>No Bids Yet</b>\n\n"
                    f"Listing #{listing_id} has no bids yet.",
                    parse_mode='HTML'
                )
        else:
            await update.message.reply_text(
                "❌ Listing not found or you don't have access.",
                parse_mode='HTML'
            )
    except ValueError:
        await update.message.reply_text(
            "❌ Invalid listing ID.",
            parse_mode='HTML'
        )
    except Exception as e:
        print(f"View bids error: {e}")
        await update.message.reply_text(
            f"❌ <b>Error:</b>\n\n<code>{html.escape(str(e))}</code>",
            parse_mode='HTML'
        )

# Dashboard commands
async def buyer_dashboard_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Buyer dashboard"""
    token = context.user_data.get('auth_token')
    if not token:
        await update.message.reply_text(
            "❌ <b>Authentication Required</b>\n\n"
            "Please login first using /login",
            parse_mode='HTML'
        )
        return
    
    user_type = context.user_data.get('user_type')
    username = context.user_data.get('username')
    
    if user_type != 'buyer':
        await update.message.reply_text(
            f"❌ <b>Buyer Access Required</b>\n\n"
            f"You're currently logged in as <b>{user_type or 'Unknown'}</b>.\n\n"
            f"💡 Use /logout to switch to a buyer account.",
            parse_mode='HTML'
        )
        return
    
    try:
        headers = get_auth_headers(token)
        
        listings_response = requests.get(f"{API_BASE_URL}/listings/", headers=headers, timeout=10)
        my_bids_count = 0
        active_bids = []
        all_listings = []
        
        if listings_response.status_code == 200:
            all_listings = listings_response.json()
            for listing in all_listings:
                bids = listing.get('bids', [])
                for bid in bids:
                    if bid.get('bidder_username') == username:
                        my_bids_count += 1
                        if listing.get('status') == 'LIVE':
                            commodity_name = listing.get('commodity_name') or listing.get('commodity', {}).get('name', 'Unknown')
                            if isinstance(commodity_name, dict):
                                commodity_name = commodity_name.get('name', 'Unknown')
                            active_bids.append({
                                'listing_id': listing.get('id'),
                                'commodity': commodity_name,
                                'amount': bid.get('amount', 0),
                                'is_winning': bid.get('is_winning_bid', False)
                            })
        
        available_count = len([l for l in all_listings if l.get('status') == 'LIVE']) if listings_response.status_code == 200 else 0
        
        dashboard_msg = f"""🛒 <b>BUYER DASHBOARD</b> 🛒

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

👤 <b>Buyer:</b> <code>{html.escape(username)}</code>
📊 <b>Status:</b> ✅ Active

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📈 <b>Your Statistics:</b>
├─ 🛒 Available Listings: <b>{available_count}</b>
├─ 💰 Your Bids: <b>{my_bids_count}</b>
└─ 🏆 Active Bids: <b>{len(active_bids)}</b>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 <b>Quick Actions:</b>
├─ /browse - Browse all listings
├─ /my_bids - View your bids
├─ /commodities - View commodities
└─ /notifications - View notifications

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"""
        
        if active_bids:
            dashboard_msg += "\n\n<b>🏆 Your Active Bids:</b>\n\n"
            for bid_info in active_bids[:5]:
                status_icon = "🏆" if bid_info['is_winning'] else "📊"
                dashboard_msg += f"{status_icon} Listing #{bid_info['listing_id']}\n"
                dashboard_msg += f"   📦 {html.escape(str(bid_info['commodity']))}\n"
                dashboard_msg += f"   💰 {format_currency(bid_info['amount'])}\n"
                dashboard_msg += f"   💡 /listing {bid_info['listing_id']}\n\n"
        
        dashboard_msg += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        dashboard_msg += "💡 <b>Switch to Seller Mode:</b>\n"
        dashboard_msg += "└─ /logout then login as seller"
        
        await update.message.reply_text(dashboard_msg, parse_mode='HTML')
    except Exception as e:
        print(f"Buyer dashboard error: {e}")
        await update.message.reply_text(
            f"❌ <b>Error loading dashboard:</b>\n\n<code>{html.escape(str(e))}</code>",
            parse_mode='HTML'
        )

async def seller_dashboard_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Seller dashboard"""
    token = context.user_data.get('auth_token')
    if not token:
        await update.message.reply_text(
            "❌ <b>Authentication Required</b>\n\n"
            "Please login first using /login",
            parse_mode='HTML'
        )
        return
    
    user_type = context.user_data.get('user_type')
    username = context.user_data.get('username')
    
    if user_type != 'seller':
        await update.message.reply_text(
            f"❌ <b>Seller Access Required</b>\n\n"
            f"You're currently logged in as <b>{user_type or 'Unknown'}</b>.\n\n"
            f"💡 Use /logout to switch to a seller account.",
            parse_mode='HTML'
        )
        return
    
    try:
        headers = get_auth_headers(token)
        response = requests.get(f"{API_BASE_URL}/listings/?seller={username}", headers=headers, timeout=10)
        
        total_listings = 0
        live_listings = 0
        total_bids = 0
        recent_listings = []
        
        if response.status_code == 200:
            listings = response.json()
            total_listings = len(listings)
            for listing in listings:
                if listing.get('status') == 'LIVE':
                    live_listings += 1
                bid_count = len(listing.get('bids', []))
                total_bids += bid_count
                if listing.get('status') == 'LIVE':
                    commodity_name = listing.get('commodity_name') or listing.get('commodity', {}).get('name', 'Unknown')
                    if isinstance(commodity_name, dict):
                        commodity_name = commodity_name.get('name', 'Unknown')
                    recent_listings.append({
                        'id': listing.get('id'),
                        'commodity': commodity_name,
                        'bids': bid_count
                    })
        
        dashboard_msg = f"""╔═══════════════════════════════════════╗
║   👤 <b>SELLER DASHBOARD</b> 👤          ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  👤 <b>Seller:</b> <code>{html.escape(username)}</code>      │
│  📊 <b>Status:</b> ✅ Active          │
└─────────────────────────────────────┘

╔═══════════════════════════════════════╗
║   📈 <b>YOUR STATISTICS</b> 📈         ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 📋 Total Listings: <b>{total_listings}</b>        ┃
┃ 🟢 Live Listings: <b>{live_listings}</b>          ┃
┃ 💰 Total Bids: <b>{total_bids}</b>                ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

╔═══════════════════════════════════════╗
║   🎯 <b>QUICK ACTIONS</b> 🎯            ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ ➕ /create_listing                  ┃
┃    Create new listing               ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 📋 /my_listings                     ┃
┃    View your listings               ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 📦 /commodities                     ┃
┃    View commodities                 ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ 🔔 /notifications                   ┃
┃    View notifications               ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛"""
        
        if recent_listings:
            dashboard_msg += "\n\n<b>🟢 Your Live Listings:</b>\n\n"
            for listing_info in recent_listings[:5]:
                dashboard_msg += f"📋 Listing #{listing_info['id']}\n"
                dashboard_msg += f"   📦 {html.escape(str(listing_info['commodity']))}\n"
                dashboard_msg += f"   🔢 Bids: <b>{listing_info['bids']}</b>\n"
                dashboard_msg += f"   💡 /view_bids {listing_info['id']}\n\n"
        
        dashboard_msg += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        dashboard_msg += "💡 <b>Switch to Buyer Mode:</b>\n"
        dashboard_msg += "└─ /logout then login as buyer"
        
        await update.message.reply_text(dashboard_msg, parse_mode='HTML')
    except Exception as e:
        print(f"Seller dashboard error: {e}")
        await update.message.reply_text(
            f"❌ <b>Error loading dashboard:</b>\n\n<code>{html.escape(str(e))}</code>",
            parse_mode='HTML'
        )

# Other commands
async def commodities_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View all commodities"""
    token = context.user_data.get('auth_token')
    if not token:
        await update.message.reply_text(
            "❌ <b>Authentication Required</b>\n\n"
            "Please login first using /login",
            parse_mode='HTML'
        )
        return
    
    try:
        headers = get_auth_headers(token)
        response = requests.get(f"{API_BASE_URL}/commodities/", headers=headers, timeout=10)
        
        if response.status_code == 200:
            commodities = response.json()
            if commodities:
                msg = "📦 <b>AVAILABLE COMMODITIES</b> 📦\n\n"
                msg += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                
                for commodity in commodities:
                    name = commodity.get('name', 'Unknown')
                    price = commodity.get('market_price', 0)
                    msg += f"📦 <b>{html.escape(name)}</b>\n"
                    msg += f"💰 Market Price: {format_currency(price)}\n\n"
                
                await update.message.reply_text(msg, parse_mode='HTML')
            else:
                await update.message.reply_text(
                    "📭 No commodities available.",
                    parse_mode='HTML'
                )
        else:
            await update.message.reply_text(
                "❌ Error fetching commodities.",
                parse_mode='HTML'
            )
    except Exception as e:
        print(f"Commodities error: {e}")
        await update.message.reply_text(
            f"❌ <b>Error:</b>\n\n<code>{html.escape(str(e))}</code>",
            parse_mode='HTML'
        )

async def notifications_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View notifications"""
    token = context.user_data.get('auth_token')
    if not token:
        await update.message.reply_text(
            "❌ <b>Authentication Required</b>\n\n"
            "Please login first using /login",
            parse_mode='HTML'
        )
        return
    
    try:
        headers = get_auth_headers(token)
        response = requests.get(f"{API_BASE_URL}/notifications/", headers=headers, timeout=10)
        
        if response.status_code == 200:
            notifications = response.json()
            if notifications:
                msg = "📨 <b>NOTIFICATIONS</b> 📨\n\n"
                msg += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                for notification in notifications:
                    msg += f"📨 {notification.get('message', 'Unknown')}\n"
                    msg += f"📅 {notification.get('created_at', 'Unknown')[:10]}\n\n"
                await update.message.reply_text(msg, parse_mode='HTML')
            else:
                await update.message.reply_text(
                    "📭 No notifications found.",
                    parse_mode='HTML'
                )
        else:
            await update.message.reply_text(
                "❌ Error fetching notifications.",
                parse_mode='HTML'
            )
    except Exception as e:
        print(f"Notifications error: {e}")
        await update.message.reply_text(
            f"❌ <b>Error:</b>\n\n<code>{html.escape(str(e))}</code>",
            parse_mode='HTML'
        )

# Callback query handlers
async def bid_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle bid button callback"""
    query = update.callback_query
    await query.answer()
    
    listing_id = int(query.data.split('_')[1])
    context.args = [str(listing_id)]
    await bid_start(update, context)

# Error handler
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log the error and send a message to the user"""
    import traceback
    error_msg = str(context.error)
    print(f"Update {update} caused error {error_msg}")
    traceback.print_exc()
    
    # Handle specific errors
    if "Conflict" in error_msg:
        print("⚠️  Multiple bot instances detected. Stopping this instance.")
        return
    
    # Try to send error message to user if update exists
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "❌ <b>An error occurred</b>\n\n"
                "Please try again or use /cancel to start over.",
                parse_mode='HTML'
            )
        except:
            pass

# Conversation handlers
login_conv = ConversationHandler(
    entry_points=[CommandHandler("login", login_start)],
    states={
        WAITING_USERNAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_username)],
        WAITING_PASSWORD: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_password)],
    },
    fallbacks=[CommandHandler("cancel", cancel_command)],
    per_chat=True,
    per_user=True,
)

register_conv = ConversationHandler(
    entry_points=[CommandHandler("register", register_start)],
    states={
        WAITING_REGISTER_USERNAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_register_username)],
        WAITING_REGISTER_PASSWORD: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_register_password)],
        WAITING_REGISTER_TYPE: [CallbackQueryHandler(handle_register_type, pattern="^register_")],
    },
    fallbacks=[CommandHandler("cancel", cancel_command)],
    per_chat=True,
    per_user=True,
)

listing_conv = ConversationHandler(
    entry_points=[CommandHandler("create_listing", create_listing_start)],
    states={
        WAITING_COMMODITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_commodity)],
        WAITING_QUANTITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_quantity)],
        WAITING_STARTING_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_starting_price)],
        WAITING_AUCTION_DAYS: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_auction_days)],
        WAITING_IMAGE: [MessageHandler(filters.PHOTO, handle_image)],
    },
    fallbacks=[CommandHandler("cancel", cancel_command)],
    per_chat=True,
    per_user=True,
)

bid_conv = ConversationHandler(
    entry_points=[CommandHandler("bid", bid_start)],
    states={
        WAITING_BID_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_bid_amount)],
    },
    fallbacks=[CommandHandler("cancel", cancel_command)],
    per_chat=True,
    per_user=True,
)

# Main function
def main():
    """Main function to start the bot"""
    if not TELEGRAM_BOT_TOKEN:
        print("❌ ERROR: TELEGRAM_BOT_TOKEN_MARKETPLACE not found in .env file!")
        print("💡 Please add your bot token to the .env file:")
        print("   TELEGRAM_BOT_TOKEN_MARKETPLACE=your_bot_token_here")
        return
    
    print("=" * 60)
    print("🤖 Starting Sahyog Marketplace Telegram Bot...")
    print("=" * 60)
    print()
    print(f"📡 API Base URL: {API_BASE_URL}")
    print()
    
    # Create application
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Add error handler
    application.add_error_handler(error_handler)
    
    # Register conversation handlers FIRST (before simple command handlers)
    application.add_handler(login_conv)
    application.add_handler(register_conv)
    application.add_handler(listing_conv)
    application.add_handler(bid_conv)
    
    # Register simple command handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("cancel", cancel_command))
    application.add_handler(CommandHandler("logout", logout_command))
    
    # Buyer commands
    application.add_handler(CommandHandler("browse", browse_command))
    application.add_handler(CommandHandler("listing", listing_command))
    application.add_handler(CommandHandler("my_bids", my_bids_command))
    application.add_handler(CommandHandler("buyer_dashboard", buyer_dashboard_command))
    
    # Seller commands
    application.add_handler(CommandHandler("my_listings", my_listings_command))
    application.add_handler(CommandHandler("view_bids", view_bids_command))
    application.add_handler(CommandHandler("seller_dashboard", seller_dashboard_command))
    
    # Market intelligence
    application.add_handler(CommandHandler("commodities", commodities_command))
    application.add_handler(CommandHandler("notifications", notifications_command))
    
    # Callback query handlers
    application.add_handler(CallbackQueryHandler(bid_callback, pattern="^bid_"))
    
    print("=" * 60)
    print("✅ Starting bot...")
    print("📱 Bot will be ready to receive commands!")
    print("💡 Try /start, /login, or /register in Telegram")
    print("=" * 60)
    print()
    
    # Start the bot
    try:
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True,  # Clear any pending updates on restart
            close_loop=False
        )
    except KeyboardInterrupt:
        print("\n👋 Bot stopped by user")
    except Exception as e:
        print(f"\n❌ Bot error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
                