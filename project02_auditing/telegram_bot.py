"""
Sahyog Auditing Platform - Telegram Bot
AI-Powered Waste Auditing via Telegram
No Login Required - Direct Image Upload & Analysis
"""
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional
from io import BytesIO
import html
import requests
from dotenv import load_dotenv

# Telegram Bot Imports
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters
)

# Load environment variables
load_dotenv()

# Configuration
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN_AUDIT', '')
API_BASE_URL = os.getenv('AUDIT_API_URL', 'http://localhost:5000/api/telegram')

# Conversation States
WAITING_IMAGE = 0

# Helper Functions
def format_score(score):
    """Format audit score"""
    return f"{score}/100"

def format_currency(value):
    """Format monetary value"""
    if isinstance(value, str):
        return value
    return f"₹{value}"

def format_percentage(value):
    """Format percentage"""
    if isinstance(value, (int, float)):
        return f"{value:.1f}%"
    return str(value)

# Command Handlers
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command handler"""
    welcome_text = """╔═══════════════════════════════════════╗
║   🔍 <b>SAHAYOG AUDITING BOT</b> 🔍      ║
║   <i>AI-Powered Waste Analysis</i>        ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  👋 <b>Welcome!</b>                      │
│  Professional waste auditing        │
│  with AI-powered analysis            │
└─────────────────────────────────────┘

╔═══════════════════════════════════════╗
║   ✨ <b>FEATURES</b> ✨                 ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 📸 Upload images directly          ┃
┃ 🧠 AI-powered waste classification ┃
┃ 📊 Detailed audit reports          ┃
┃ 💰 Value & environmental impact    ┃
┃ 🌱 Recycling recommendations       ┃
┃ 🔍 Multi-waste type detection      ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

╔═══════════════════════════════════════╗
║   🎯 <b>QUICK START</b> 🎯              ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 🔍 /audit                          ┃
┃    Start a new waste audit         ┃
┃    Just upload your image!         ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

💡 <i>Use /audit to start analyzing waste materials!</i>"""
    
    await update.message.reply_text(welcome_text, parse_mode='HTML')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Help command"""
    help_text = """╔═══════════════════════════════════════╗
║   🆘 <b>HELP & COMMANDS</b> 🆘           ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 🔍 <b>Auditing</b>                      ┃
┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
┃ /audit - Start new audit           ┃
┃    Upload image directly           ┃
┃    Get comprehensive analysis      ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

╔═══════════════════════════════════════╗
║   📋 <b>SUPPORTED WASTE TYPES</b> 📋     ║
╚═══════════════════════════════════════╝

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 🍃 Organic Waste                   ┃
┃ 🥤 Plastic Waste                   ┃
┃ 📄 Paper Waste                    ┃
┃ 🔩 Metal Waste                    ┃
┃ 🍾 Glass Waste                    ┃
┃ 💻 Electronic Waste               ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

💡 <i>Just use /audit and upload your image!</i>"""
    
    await update.message.reply_text(help_text, parse_mode='HTML')

# Audit Flow
async def audit_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start audit conversation"""
    await update.message.reply_text(
        """╔═══════════════════════════════════════╗
║   🔍 <b>START AUDIT</b> 🔍              ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  📋 <b>Step 1: Upload Image</b>      │
└─────────────────────────────────────┘

📸 Please upload a photo of the waste material:
💡 <i>Send the image directly to this chat</i>

╔═══════════════════════════════════════╗
║   📦 <b>SUPPORTED TYPES</b> 📦          ║
╚═══════════════════════════════════════╝

🍃 Organic  •  🥤 Plastic  •  📄 Paper
🔩 Metal  •  🍾 Glass  •  💻 Electronic

💡 <i>Our AI will detect ALL waste types in your image!</i>""",
        parse_mode='HTML'
    )
    
    return WAITING_IMAGE

async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle image upload and analysis"""
    if not update.message.photo:
        await update.message.reply_text(
            "❌ <b>No Image Detected</b>\n\n"
            "Please send a photo of the waste material.\n\n"
            "💡 Use /audit to start again.",
            parse_mode='HTML'
        )
        return WAITING_IMAGE
    
    await update.message.reply_text(
        "⏳ <b>Processing Image...</b>\n\n"
        "🧠 Running AI analysis...\n"
        "🔍 Detecting waste types...\n"
        "📊 Generating comprehensive report...",
        parse_mode='HTML'
    )
    
    # Get the largest photo
    photo = update.message.photo[-1]
    print(f"DEBUG: Photo file_id: {photo.file_id}, size: {photo.file_size}")
    
    try:
        file = await context.bot.get_file(photo.file_id)
        print(f"DEBUG: File object retrieved: {file.file_path}")
    except Exception as e:
        print(f"DEBUG: Error getting file: {e}")
        await update.message.reply_text(
            f"❌ <b>Error downloading image</b>\n\n"
            f"<code>{html.escape(str(e))}</code>\n\n"
            "💡 Please try again with /audit",
            parse_mode='HTML'
        )
        return WAITING_IMAGE
    
    # Download image
    image_data = BytesIO()
    try:
        await file.download_to_memory(image_data)
        image_data.seek(0)
        image_size = len(image_data.getvalue())
        print(f"DEBUG: Image downloaded, size: {image_size} bytes")
    except Exception as e:
        print(f"DEBUG: Error downloading image data: {e}")
        await update.message.reply_text(
            f"❌ <b>Error downloading image</b>\n\n"
            f"<code>{html.escape(str(e))}</code>\n\n"
            "💡 Please try again with /audit",
            parse_mode='HTML'
        )
        return WAITING_IMAGE
    
    try:
        # Reset file pointer
        image_data.seek(0)
        
        # Send image to Flask API
        print(f"DEBUG: Sending image to {API_BASE_URL}/analyze")
        files = {'file': ('waste_audit.jpg', image_data, 'image/jpeg')}
        headers = {'X-Auditor-Name': 'Telegram User'}
        response = requests.post(
            f"{API_BASE_URL}/analyze",
            files=files,
            headers=headers,
            timeout=60
        )
        
        print(f"DEBUG: Response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                analysis = data.get('analysis', {})
                
                # Get primary classification
                primary_type = analysis.get('primary_type', 'UNKNOWN_WASTE')
                confidence = analysis.get('confidence', 0) * 100
                audit_score = analysis.get('audit_score', 0)
                sub_category = analysis.get('sub_category', 'Unknown')
                recyclability = analysis.get('recyclability', 'UNKNOWN')
                monetary_value = analysis.get('monetary_value', 'Unknown')
                environmental_impact = analysis.get('environmental_impact', 'UNKNOWN')
                contamination_level = analysis.get('contamination_level', 'UNKNOWN')
                segregation_quality = analysis.get('segregation_quality', 'UNKNOWN')
                
                # Get composition (all detected waste types)
                composition = analysis.get('composition', {})
                
                # Create comprehensive results message
                results_msg = f"""╔═══════════════════════════════════════╗
║   ✅ <b>AUDIT COMPLETE!</b> ✅           ║
╚═══════════════════════════════════════╝

┌─────────────────────────────────────┐
│  📦 <b>PRIMARY WASTE TYPE</b>          │
│  {html.escape(primary_type.replace('_', ' ').title())} │
│  🎯 Confidence: <b>{confidence:.1f}%</b>          │
│  📊 Audit Score: <b>{format_score(audit_score)}</b>        │
└─────────────────────────────────────┘"""
                
                # Add ALL detected waste types from composition
                if composition and len(composition) > 0:
                    results_msg += "\n\n╔═══════════════════════════════════════╗"
                    results_msg += "\n║   🔍 <b>ALL DETECTED WASTE TYPES</b> 🔍   ║"
                    results_msg += "\n╚═══════════════════════════════════════╝\n"
                    
                    # Map waste type names to emojis
                    waste_emojis = {
                        'organic': '🍃',
                        'plastic': '🥤',
                        'paper': '📄',
                        'metal': '🔩',
                        'glass': '🍾',
                        'electronic': '💻',
                        'mixed_materials': '🔄'
                    }
                    
                    # Sort by percentage (descending)
                    sorted_composition = sorted(
                        composition.items(),
                        key=lambda x: x[1] if isinstance(x[1], (int, float)) else 0,
                        reverse=True
                    )
                    
                    for waste_type, percentage in sorted_composition:
                        if percentage > 0:  # Only show detected types
                            emoji = waste_emojis.get(waste_type.lower().replace('_', ''), '📦')
                            waste_name = waste_type.replace('_', ' ').title()
                            pct = format_percentage(percentage)
                            
                            # Create visual bar
                            bar_length = int(percentage / 5) if isinstance(percentage, (int, float)) else 0
                            bar = "█" * min(bar_length, 20)
                            
                            results_msg += f"\n┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓\n"
                            results_msg += f"┃ {emoji} <b>{waste_name}</b>\n"
                            results_msg += f"┃    {pct} {bar}\n"
                            results_msg += f"┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛"
                
                # Add classification details
                results_msg += "\n\n╔═══════════════════════════════════════╗"
                results_msg += "\n║   📋 <b>CLASSIFICATION DETAILS</b> 📋    ║"
                results_msg += "\n╚═══════════════════════════════════════╝\n"
                results_msg += "\n┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓\n"
                results_msg += f"┃ 📦 Category: <b>{html.escape(sub_category)}</b>\n"
                results_msg += f"┃ ♻️ Recyclability: <b>{recyclability}</b>\n"
                results_msg += f"┃ 🌍 Impact: <b>{environmental_impact}</b>\n"
                results_msg += f"┃ ⚠️ Contamination: <b>{contamination_level}</b>\n"
                results_msg += f"┃ ✅ Quality: <b>{segregation_quality}</b>\n"
                results_msg += "┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛"
                
                # Add value & impact
                results_msg += "\n\n╔═══════════════════════════════════════╗"
                results_msg += "\n║   💰 <b>VALUE & IMPACT</b> 💰           ║"
                results_msg += "\n╚═══════════════════════════════════════╝\n"
                results_msg += "\n┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓\n"
                results_msg += f"┃ 💵 <b>Monetary Value:</b>\n"
                results_msg += f"┃    {format_currency(monetary_value)}\n"
                results_msg += f"┃ 🌱 <b>Carbon Footprint:</b>\n"
                results_msg += f"┃    {analysis.get('carbon_footprint', 'Unknown')}\n"
                results_msg += f"┃ ⏱️ <b>Processing Time:</b>\n"
                results_msg += f"┃    {analysis.get('processing_time', 'Unknown')}\n"
                results_msg += "┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛"
                
                # Add recommendations
                recommendations = analysis.get('recommendations', [])
                if recommendations:
                    results_msg += "\n\n╔═══════════════════════════════════════╗"
                    results_msg += "\n║   💡 <b>RECOMMENDATIONS</b> 💡           ║"
                    results_msg += "\n╚═══════════════════════════════════════╝\n"
                    for i, rec in enumerate(recommendations[:6], 1):
                        results_msg += f"\n{i}. {html.escape(rec)}"
                
                # Add environmental benefits
                benefits = analysis.get('environmental_benefits', [])
                if benefits:
                    results_msg += "\n\n╔═══════════════════════════════════════╗"
                    results_msg += "\n║   🌱 <b>ENVIRONMENTAL BENEFITS</b> 🌱    ║"
                    results_msg += "\n╚═══════════════════════════════════════╝\n"
                    for i, benefit in enumerate(benefits[:4], 1):
                        results_msg += f"\n{i}. {html.escape(benefit)}"
                
                # Add processing facilities
                facilities = analysis.get('processing_facilities', [])
                if facilities:
                    results_msg += "\n\n╔═══════════════════════════════════════╗"
                    results_msg += "\n║   🏭 <b>PROCESSING FACILITIES</b> 🏭     ║"
                    results_msg += "\n╚═══════════════════════════════════════╝\n"
                    for i, facility in enumerate(facilities[:4], 1):
                        results_msg += f"\n{i}. {html.escape(facility)}"
                
                # Add timestamp
                timestamp = analysis.get('analysis_timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                results_msg += f"\n\n┌─────────────────────────────────────┐\n"
                results_msg += f"│  📅 Analyzed: {timestamp}        │\n"
                results_msg += f"└─────────────────────────────────────┘"
                
                results_msg += "\n\n💡 <i>Use /audit to analyze another image!</i>"
                
                await update.message.reply_text(results_msg, parse_mode='HTML')
                
                return ConversationHandler.END
            else:
                error_msg = data.get('error', 'Analysis failed')
                raise Exception(error_msg)
        else:
            try:
                error_data = response.json()
                error_msg = error_data.get('error', f'HTTP {response.status_code}: Analysis failed')
            except:
                error_msg = f'HTTP {response.status_code}: {response.text[:200] if hasattr(response, "text") else "Unknown error"}'
            raise Exception(error_msg)
            
    except requests.exceptions.ConnectionError as e:
        error_msg = str(e)
        print(f"DEBUG: Connection error during audit: {error_msg}")
        await update.message.reply_text(
            f"❌ <b>Connection Error</b>\n\n"
            f"Flask server connection was reset.\n\n"
            f"💡 <b>Please check:</b>\n"
            f"1. Flask server is running\n"
            f"2. Server didn't crash (check Flask console)\n"
            f"3. Try again with /audit\n\n"
            f"<code>{html.escape(error_msg[:150])}</code>",
            parse_mode='HTML'
        )
        return WAITING_IMAGE
    except requests.exceptions.Timeout as e:
        print(f"DEBUG: Timeout during audit: {e}")
        await update.message.reply_text(
            f"❌ <b>Request Timeout</b>\n\n"
            f"Image processing took too long. Please try again with a smaller image.",
            parse_mode='HTML'
        )
        return WAITING_IMAGE
    except requests.exceptions.RequestException as e:
        error_msg = str(e)
        print(f"DEBUG: Request exception during audit: {error_msg}")
        await update.message.reply_text(
            f"❌ <b>Request Error</b>\n\n"
            f"<code>{html.escape(error_msg[:200])}</code>\n\n"
            f"💡 Please check Flask server status and try again",
            parse_mode='HTML'
        )
        return WAITING_IMAGE
    except Exception as e:
        error_msg = str(e)
        print(f"DEBUG: Audit error: {error_msg}")
        import traceback
        traceback.print_exc()
        await update.message.reply_text(
            f"❌ <b>Error</b>\n\n"
            f"<code>{html.escape(error_msg[:200])}</code>\n\n"
            "💡 Please try again with /audit",
            parse_mode='HTML'
        )
        return WAITING_IMAGE

# Error Handler
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log the error and send a message to the user"""
    import traceback
    error_msg = str(context.error)
    print(f"Update {update} caused error {error_msg}")
    traceback.print_exc()
    
    if update and isinstance(update, Update) and update.message:
        await update.message.reply_text(
            "❌ <b>An error occurred</b>\n\n"
            "Please try again or use /help for assistance.",
            parse_mode='HTML'
        )

# Main Function
def main():
    """Main function to start the bot"""
    if not TELEGRAM_BOT_TOKEN:
        print("❌ Error: TELEGRAM_BOT_TOKEN_AUDIT not found in environment variables!")
        print("💡 Please add TELEGRAM_BOT_TOKEN_AUDIT to your .env file")
        return
    
    print("🤖 Starting Sahyog Auditing Telegram Bot...")
    print("📡 No login required - Direct image upload!")
    print(f"📡 API Base URL: {API_BASE_URL}")
    
    # Create application
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Audit conversation handler
    audit_conv = ConversationHandler(
        entry_points=[CommandHandler("audit", audit_start)],
        states={
            WAITING_IMAGE: [MessageHandler(filters.PHOTO, handle_image)],
        },
        fallbacks=[CommandHandler("cancel", lambda u, c: ConversationHandler.END)]
    )
    
    # Register handlers
    application.add_handler(audit_conv)
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    
    # Error handler
    application.add_error_handler(error_handler)
    
    # Start bot
    print("✅ Bot is running! Press Ctrl+C to stop.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
