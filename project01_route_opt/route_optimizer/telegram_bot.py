"""
Telegram Bot Integration for Route Optimization
Allows users to create optimized routes via Telegram by providing locations
"""

import os
import sys
import logging
import django
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# Setup Django environment
BASE_DIR = Path(__file__).resolve().parent.parent  # project01_route_opt directory
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sahayog.settings')
django.setup()

# Import sync_to_async for Django ORM calls in async context
from asgiref.sync import sync_to_async

# Import sync_to_async for Django ORM calls in async context
from asgiref.sync import sync_to_async

try:
    from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
    from telegram.ext import (
        Application, CommandHandler, MessageHandler, 
        filters, ContextTypes, ConversationHandler
    )
    from telegram.constants import ParseMode
except ImportError:
    print("python-telegram-bot not installed. Installing...")
    os.system("pip install python-telegram-bot")
    from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
    from telegram.ext import (
        Application, CommandHandler, MessageHandler, 
        filters, ContextTypes, ConversationHandler
    )
    from telegram.constants import ParseMode

from geopy.geocoders import Nominatim
from geopy.distance import geodesic

from .models import Location, Vehicle
from .optimization_engine import RouteOptimizationService

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Configuration - Load .env file
env_path = BASE_DIR / '.env'
if env_path.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(env_path, encoding='utf-8')
    except ImportError:
        # Fallback: read .env file manually
        try:
            with open(env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        os.environ[key.strip()] = value.strip()
        except Exception as e:
            logger.warning(f"Could not read .env file: {e}")
    except Exception as e:
        logger.warning(f"Could not load .env file: {e}")

TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')

# Conversation states
WAITING_FOR_LOCATIONS, WAITING_FOR_ROUTE_NAME = range(2)

# User session data (in production, use Redis or database)
user_sessions = {}


def escape_markdown(text: str) -> str:
    """Escape special characters for Markdown parsing"""
    if not text:
        return ""
    # Escape markdown special characters
    special_chars = ['*', '_', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    for char in special_chars:
        text = text.replace(char, f'\\{char}')
    return text

def format_route_for_telegram(route_data: Dict, route_id: int) -> str:
    """Format route optimization results for Telegram message with enhanced credibility"""
    route_name = escape_markdown(str(route_data.get('route_name', 'Unnamed Route')))
    report = f"🗺️ *Route Optimization Complete*\n\n"
    
    report += f"📋 *Route Name:* {route_name}\n"
    report += f"🆔 *Route ID:* {route_id}\n"
    
    # Vehicle information
    vehicle_name = route_data.get('vehicle_name', 'Unknown Vehicle')
    vehicle_type = route_data.get('vehicle_type', 'unknown')
    fuel_efficiency = route_data.get('fuel_efficiency', 0)
    if vehicle_name != 'Unknown Vehicle':
        vehicle_name = escape_markdown(str(vehicle_name))
        report += f"🚛 *Vehicle:* {vehicle_name}"
        if fuel_efficiency > 0:
            report += f" ({fuel_efficiency:.1f} km/L)"
        report += "\n"
    report += "\n"
    
    # Key Metrics
    total_distance = route_data.get('total_distance', 0)
    total_time = route_data.get('total_time', 0)
    total_waste = route_data.get('total_waste_volume', 0)
    fuel = route_data.get('estimated_fuel_consumption', 0)
    
    report += f"📊 *Key Metrics:*\n"
    report += f"📏 Total Distance: *{total_distance:.2f} km*\n"
    report += f"⏱️ Total Time: *{total_time:.0f} min* ({total_time/60:.1f} hours)\n"
    report += f"⛽ Fuel Consumption: *{fuel:.2f} L*\n"
    if total_waste > 0:
        report += f"🗑️ Waste Volume: *{total_waste:.1f} L*\n"
    if total_distance > 0 and total_time > 0:
        avg_speed = (total_distance / total_time) * 60
        report += f"🚗 Avg Speed: *{avg_speed:.1f} km/h*\n"
    report += "\n"
    
    # Route locations - show ALL stops including start
    route_locations = route_data.get('route_locations', [])
    route_segments = route_data.get('route_segments', [])
    
    if route_segments:
        # Show complete route including start point
        report += f"📍 *Optimized Route Sequence:*\n"
        
        # Get start location from first segment
        if route_segments:
            start_name = escape_markdown(str(route_segments[0].get('from_name', 'Start')))
            report += f"🚩 *Start:* {start_name}\n\n"
        
        # Show all stops
        for i, loc_data in enumerate(route_locations, 1):
            location = loc_data.get('location')
            if location:
                name = location.name if hasattr(location, 'name') else str(location)
                name = escape_markdown(str(name))  # Escape special characters
                distance = loc_data.get('distance_from_previous', 0)
                time_seg = loc_data.get('travel_time_from_previous', 0)
                
                report += f"{i}. *{name}*\n"
                if distance > 0:
                    report += f"   └─ {distance/1000:.2f} km, {time_seg:.0f} min"
                    if total_waste > 0:
                        waste_vol = loc_data.get('estimated_waste_collected', 0)
                        report += f", {waste_vol:.1f}L waste"
                    report += "\n"
        report += "\n"
    
    # Route segments detail
    if route_segments:
        report += f"🛣️ *Route Breakdown:*\n"
        for i, segment in enumerate(route_segments[:8], 1):  # Show first 8 segments
            from_name = escape_markdown(str(segment.get('from_name', 'Unknown')))
            to_name = escape_markdown(str(segment.get('to_name', 'Unknown')))
            distance = segment.get('distance_m', 0)
            time_seg = segment.get('time_min', 0)
            report += f"{i}. {from_name} → {to_name}\n"
            report += f"   └─ {distance/1000:.2f} km, {time_seg:.0f} min\n"
        if len(route_segments) > 8:
            report += f"\n... and {len(route_segments) - 8} more segments\n"
        report += "\n"
    
    # Optimization score with detailed breakdown
    score = route_data.get('optimization_score', 0)
    score_emoji = "🟢" if score >= 80 else "🟡" if score >= 60 else "🔴"
    score_label = "Excellent" if score >= 80 else "Good" if score >= 60 else "Fair"
    
    report += f"{score_emoji} *Optimization Quality:* {score:.1f}/100 ({score_label})\n"
    
    # Efficiency indicators
    if total_distance > 0:
        locations_count = len(route_locations)
        efficiency = locations_count / total_distance if total_distance > 0 else 0
        report += f"📈 Efficiency: *{efficiency:.2f} stops/km*\n"
    
    if fuel > 0 and total_distance > 0:
        fuel_per_km = fuel / total_distance
        report += f"⛽ Fuel Economy: *{fuel_per_km:.3f} L/km*\n"
    
    # Algorithm info
    exec_time = route_data.get('execution_time', 0)
    if exec_time > 0:
        report += f"\n⚙️ *Algorithm:* Google OR-Tools VRP\n"
        report += f"⏱️ Solve Time: {exec_time:.2f}s\n"
    
    return report


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    welcome_message = """
🗺️ *Welcome to Route Optimization Bot!*

I can help you create optimized routes for waste collection.

*How to use:*
1. Use /optimize to start creating a route
2. Send me location names or addresses (one per message)
3. Type /done when you're finished adding locations
4. I'll create an optimized route and send you the details

*Commands:*
/start - Show this message
/help - Get help
/optimize - Start creating a new route
/done - Finish adding locations and optimize
/cancel - Cancel current operation
/locations - List available locations

*Location Input:*
You can provide:
• Location names from the database
• Full addresses (I'll geocode them)
• Coordinates (lat, lng)

Let's optimize your routes! 🚛
    """
    await update.message.reply_text(welcome_message, parse_mode=ParseMode.MARKDOWN)
    return ConversationHandler.END


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    help_message = """
📖 *Help - Route Optimization Bot*

*What I do:*
I create optimized routes for waste collection vehicles using advanced algorithms.

*How to create a route:*
1. Use /optimize to start
2. Send location names or addresses (one per message)
3. Type /done when finished
4. I'll optimize the route and show you the results

*Location Input Examples:*
• "Central Market"
• "123 Main Street, City"
• "19.0760, 72.8777" (coordinates)

*Tips:*
• Add at least 2 locations for a route
• Use /locations to see available locations
• Routes are automatically saved to the database

*Need help?* Contact support or use the web portal.
    """
    await update.message.reply_text(help_message, parse_mode=ParseMode.MARKDOWN)
    return ConversationHandler.END


async def list_locations_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List available locations"""
    try:
        locations = await sync_to_async(list)(Location.objects.filter(is_active=True)[:20])
        
        if not locations:
            await update.message.reply_text(
                "📭 No locations found in the database.\n\n"
                "You can still create routes by providing addresses or coordinates."
            )
            return
        
        message = "📍 *Available Locations:*\n\n"
        for i, loc in enumerate(locations, 1):
            message += f"{i}. *{loc.name}*\n"
            message += f"   └─ {loc.address[:50]}...\n"
            message += f"   └─ Type: {loc.get_location_type_display()}\n\n"
        
        total_count = await sync_to_async(Location.objects.filter(is_active=True).count)()
        if total_count > 20:
            message += f"\n... and {total_count - 20} more locations"
        
        await update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN)
    except Exception as e:
        logger.error(f"Error listing locations: {e}", exc_info=True)
        await update.message.reply_text(f"❌ Error: {str(e)}")


async def optimize_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start route optimization conversation"""
    user_id = update.effective_user.id
    
    # Initialize user session
    user_sessions[user_id] = {
        'locations': [],
        'location_names': []
    }
    
    await update.message.reply_text(
        "🗺️ *Starting Route Optimization*\n\n"
        "Please send me locations (one per message):\n"
        "• Location names from database\n"
        "• Full addresses\n"
        "• Coordinates (lat, lng)\n\n"
        "Type /done when you're finished adding locations.\n"
        "Type /cancel to cancel.",
        parse_mode=ParseMode.MARKDOWN
    )
    
    return WAITING_FOR_LOCATIONS


def find_nearest_locations(lat: float, lng: float, max_distance_km: float = 5.0) -> List[tuple]:
    """Find nearest locations to given coordinates (sync function)"""
    try:
        all_locations = list(Location.objects.filter(is_active=True))
        nearest = []
        
        for loc in all_locations:
            try:
                loc_lat = float(loc.latitude)
                loc_lng = float(loc.longitude)
                distance = geodesic((lat, lng), (loc_lat, loc_lng)).kilometers
                
                if distance <= max_distance_km:
                    nearest.append((loc, distance))
            except (ValueError, TypeError):
                continue
        
        # Sort by distance
        nearest.sort(key=lambda x: x[1])
        return nearest[:5]  # Return top 5 nearest
    except Exception as e:
        logger.error(f"Error finding nearest locations: {e}", exc_info=True)
        return []


async def geocode_address(address: str) -> Optional[Location]:
    """Geocode an address and create a Location"""
    try:
        geolocator = Nominatim(user_agent="route_optimizer_bot")
        location_data = geolocator.geocode(address, timeout=10)
        
        if location_data:
            # Check if location already exists
            existing = await sync_to_async(Location.objects.filter(
                latitude__gte=float(location_data.latitude) - 0.0001,
                latitude__lte=float(location_data.latitude) + 0.0001,
                longitude__gte=float(location_data.longitude) - 0.0001,
                longitude__lte=float(location_data.longitude) + 0.0001
            ).first)()
            
            if existing:
                return existing
            
            # Create new location
            location = await sync_to_async(Location.objects.create)(
                name=address,
                address=location_data.address or address,
                latitude=location_data.latitude,
                longitude=location_data.longitude,
                location_type='collection_point',
                priority='medium',
                is_active=True
            )
            return location
        return None
    except Exception as e:
        logger.error(f"Geocoding error: {e}", exc_info=True)
        return None


async def handle_location_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle location input from user"""
    user_id = update.effective_user.id
    text = update.message.text.strip()
    
    if user_id not in user_sessions:
        await update.message.reply_text(
            "❌ No active session. Use /optimize to start."
        )
        return ConversationHandler.END
    
    # Check if it's a command
    if text.lower() in ['/done', '/cancel']:
        return await handle_done(update, context)
    
    try:
        # Try to find location in database first
        location = None
        locations_found_list = await sync_to_async(list)(Location.objects.filter(
            name__icontains=text, is_active=True
        )[:5])
        
        if len(locations_found_list) == 1:
            location = locations_found_list[0]
            await update.message.reply_text(
                f"✅ Found: {location.name}\n"
                f"📍 {location.address}"
            )
        elif len(locations_found_list) > 1:
            # Multiple matches - ask user to be more specific
            message = f"🔍 Found {len(locations_found_list)} locations matching '{text}':\n\n"
            for i, loc in enumerate(locations_found_list, 1):
                message += f"{i}. {loc.name} - {loc.address[:40]}...\n"
            message += "\nPlease be more specific or use the full address."
            await update.message.reply_text(message)
            return WAITING_FOR_LOCATIONS
        else:
            # Not found in database - try to find nearest locations or geocode
            await update.message.reply_text(f"🔍 Searching for '{text}'...")
            
            # Check if it's coordinates
            if ',' in text:
                try:
                    parts = text.split(',')
                    lat = float(parts[0].strip())
                    lng = float(parts[1].strip())
                    location = Location(
                        name=text,
                        address=f"Coordinates: {lat}, {lng}",
                        latitude=lat,
                        longitude=lng,
                        location_type='collection_point',
                        priority='medium',
                        is_active=True
                    )
                    await sync_to_async(location.save)()
                    await update.message.reply_text(
                        f"✅ Created location from coordinates\n"
                        f"📍 {lat}, {lng}"
                    )
                except ValueError:
                    # Not coordinates, try geocoding as address
                    location = await geocode_address(text)
                    if location:
                        await update.message.reply_text(
                            f"✅ Geocoded: {location.name}\n"
                            f"📍 {location.address}"
                        )
            else:
                # Try geocoding as address first
                geocoded_location = await geocode_address(text)
                if geocoded_location:
                    # Find nearest existing locations
                    nearest = await sync_to_async(find_nearest_locations)(
                        float(geocoded_location.latitude),
                        float(geocoded_location.longitude),
                        max_distance_km=5.0
                    )
                    
                    if nearest:
                        # Use the nearest location if it's very close (within 100m)
                        nearest_loc = nearest[0]
                        distance_km = nearest[1]
                        if distance_km < 0.1:  # Within 100 meters
                            location = nearest_loc
                            await update.message.reply_text(
                                f"✅ Found nearest location: {location.name}\n"
                                f"📍 {location.address}\n"
                                f"📏 {distance_km*1000:.0f}m away"
                            )
                        else:
                            # Use the geocoded location but inform about nearby locations
                            location = geocoded_location
                            await update.message.reply_text(
                                f"✅ Geocoded: {location.name}\n"
                                f"📍 {location.address}\n"
                                f"💡 Nearest existing location: {nearest_loc.name} ({distance_km*1000:.0f}m away)"
                            )
                    else:
                        # No nearby locations, use geocoded one
                        location = geocoded_location
                        await update.message.reply_text(
                            f"✅ Geocoded: {location.name}\n"
                            f"📍 {location.address}"
                        )
        
        if location:
            user_sessions[user_id]['locations'].append(location.id)
            user_sessions[user_id]['location_names'].append(
                location.name if hasattr(location, 'name') else text
            )
            
            count = len(user_sessions[user_id]['locations'])
            await update.message.reply_text(
                f"✅ Location {count} added!\n"
                f"Total locations: {count}\n\n"
                "Send another location or type /done to optimize."
            )
        else:
            await update.message.reply_text(
                f"❌ Could not find or geocode '{text}'.\n"
                "Please try:\n"
                "• A location name from the database\n"
                "• A full address\n"
                "• Coordinates (lat, lng)\n\n"
                "Use /locations to see available locations."
            )
        
        return WAITING_FOR_LOCATIONS
        
    except Exception as e:
        logger.error(f"Error handling location input: {e}", exc_info=True)
        await update.message.reply_text(
            f"❌ Error processing location: {str(e)}\n"
            "Please try again or use /cancel to start over."
        )
        return WAITING_FOR_LOCATIONS


async def handle_done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /done command - optimize the route"""
    user_id = update.effective_user.id
    
    if user_id not in user_sessions:
        await update.message.reply_text("❌ No active session. Use /optimize to start.")
        return ConversationHandler.END
    
    locations = user_sessions[user_id]['locations']
    
    if len(locations) < 2:
        await update.message.reply_text(
            "❌ You need at least 2 locations to create a route.\n"
            "Please add more locations or use /cancel to start over."
        )
        return WAITING_FOR_LOCATIONS
    
    # Ask for route name
    await update.message.reply_text(
        "✅ Great! You've added {} locations.\n\n"
        "Please provide a name for this route:".format(len(locations)),
        parse_mode=ParseMode.MARKDOWN
    )
    
    return WAITING_FOR_ROUTE_NAME


async def handle_route_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle route name input and create the route"""
    user_id = update.effective_user.id
    route_name = update.message.text.strip()
    
    if user_id not in user_sessions:
        await update.message.reply_text("❌ Session expired. Use /optimize to start.")
        return ConversationHandler.END
    
    if not route_name:
        await update.message.reply_text("❌ Please provide a valid route name.")
        return WAITING_FOR_ROUTE_NAME
    
    location_ids = user_sessions[user_id]['locations']
    
    try:
        # Send processing message
        processing_msg = await update.message.reply_text(
            "🔄 Optimizing route... This may take a moment."
        )
        
        # Get an available vehicle
        vehicle = await sync_to_async(Vehicle.objects.filter(is_available=True).first)()
        if not vehicle:
            await processing_msg.edit_text(
                "❌ *Error*\n\n"
                "No available vehicles found in the system.\n"
                "Please add a vehicle first.",
                parse_mode=ParseMode.MARKDOWN
            )
            # Clean up session
            del user_sessions[user_id]
            return ConversationHandler.END
        
        # Create optimized route (sync call wrapped in async)
        optimization_service = RouteOptimizationService()
        result = await sync_to_async(optimization_service.create_optimized_route)(
            location_ids=location_ids,
            vehicle_id=vehicle.id,
            route_name=route_name,
            depot_location_id=location_ids[0] if location_ids else None
        )
        
        if result['success']:
            # Format and send route details
            route_report = format_route_for_telegram(result, result['route_id'])
            await processing_msg.edit_text(route_report, parse_mode=ParseMode.MARKDOWN)
            
            # Additional info
            await update.message.reply_text(
                f"✅ Route saved to database!\n"
                f"🆔 Route ID: {result['route_id']}\n\n"
                f"You can view it in the web portal."
            )
        else:
            await processing_msg.edit_text(
                f"❌ *Optimization Failed*\n\n"
                f"Error: {result.get('error', 'Unknown error')}",
                parse_mode=ParseMode.MARKDOWN
            )
        
        # Clean up session
        del user_sessions[user_id]
        
    except Exception as e:
        logger.error(f"Error creating route: {e}", exc_info=True)
        await update.message.reply_text(
            f"❌ *Error*\n\n"
            f"Failed to create route:\n"
            f"`{str(e)}`",
            parse_mode=ParseMode.MARKDOWN
        )
        # Clean up session
        if user_id in user_sessions:
            del user_sessions[user_id]
    
    return ConversationHandler.END


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel current operation"""
    user_id = update.effective_user.id
    
    if user_id in user_sessions:
        del user_sessions[user_id]
    
    await update.message.reply_text(
        "❌ Operation cancelled.",
        reply_markup=ReplyKeyboardRemove()
    )
    return ConversationHandler.END


def main():
    """Start the Telegram bot"""
    if not TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN environment variable not set!")
        logger.info("To set it up:")
        logger.info("1. Create a bot with @BotFather on Telegram")
        logger.info("2. Get your bot token")
        logger.info("3. Set environment variable: export TELEGRAM_BOT_TOKEN='your_token_here'")
        logger.info("4. Or create a .env file with: TELEGRAM_BOT_TOKEN=your_token_here")
        return
    
    # Create application
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Create conversation handler for route optimization
    optimize_handler = ConversationHandler(
        entry_points=[CommandHandler('optimize', optimize_command)],
        states={
            WAITING_FOR_LOCATIONS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_location_input),
                CommandHandler('done', handle_done),
                CommandHandler('cancel', cancel_command),
            ],
            WAITING_FOR_ROUTE_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_route_name),
                CommandHandler('cancel', cancel_command),
            ],
        },
        fallbacks=[CommandHandler('cancel', cancel_command)],
    )
    
    # Add handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("locations", list_locations_command))
    application.add_handler(optimize_handler)
    application.add_handler(CommandHandler("cancel", cancel_command))
    
    # Start the bot
    logger.info("Starting Route Optimization Telegram bot...")
    logger.info(f"Bot token loaded: {'Yes' if TELEGRAM_BOT_TOKEN else 'No'}")
    
    try:
        print("\n" + "=" * 60)
        print("Route Optimization Telegram Bot Starting...")
        print("=" * 60)
        print(f"Token Status: {'[OK] Loaded' if TELEGRAM_BOT_TOKEN else '[ERROR] Missing'}")
        print("Waiting for messages...")
        print("Send /start to your bot on Telegram to test!")
        print("Press Ctrl+C to stop")
        print("=" * 60 + "\n")
        
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True
        )
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
        print("\nBot stopped.")
    except Exception as e:
        logger.error(f"Error running bot: {e}", exc_info=True)
        print(f"\nERROR: {e}")
        raise


if __name__ == '__main__':
    main()

