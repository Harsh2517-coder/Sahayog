# Route Optimization Telegram Bot

This Telegram bot allows you to create optimized routes for waste collection via Telegram chat.

## Features

- 📍 Add locations by name, address, or coordinates
- 🗺️ Automatically optimize routes using Google OR-Tools
- 📊 Get detailed route information in chat
- 💾 Routes are saved to the database automatically

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Bot Token

The bot uses the same token as the auditing bot (project02_auditing). You can set it in one of these ways:

**Option A: Environment Variable**
```bash
export TELEGRAM_BOT_TOKEN='8235043034:AAHNuwSzoQvI24wNBWQLvbHZLMvU2SZFCeY'
```

**Option B: .env File**
Create a `.env` file in the project root (`project01_route_opt/`):
```
TELEGRAM_BOT_TOKEN=8235043034:AAHNuwSzoQvI24wNBWQLvbHZLMvU2SZFCeY
```

### 3. Start the Bot

**Windows:**
```bash
python start_telegram_bot.py
```

**Linux/Mac:**
```bash
python start_telegram_bot.py
```

## Usage

### Basic Commands

- `/start` - Show welcome message
- `/help` - Get help
- `/optimize` - Start creating a new route
- `/locations` - List available locations in database
- `/done` - Finish adding locations and optimize
- `/cancel` - Cancel current operation

### Creating a Route

1. Send `/optimize` to start
2. Send location names or addresses (one per message):
   - Location names from database: `"Central Market"`
   - Full addresses: `"123 Main Street, Mumbai"`
   - Coordinates: `"19.0760, 72.8777"`
3. Type `/done` when finished adding locations
4. Provide a route name when prompted
5. The bot will optimize and return route details

### Example Conversation

```
You: /optimize
Bot: 🗺️ Starting Route Optimization...
     Please send me locations (one per message)

You: Central Market
Bot: ✅ Found: Central Market
     📍 123 Market Street
     ✅ Location 1 added!

You: 19.0760, 72.8777
Bot: ✅ Created location from coordinates
     📍 19.0760, 72.8777
     ✅ Location 2 added!

You: /done
Bot: ✅ Great! You've added 2 locations.
     Please provide a name for this route:

You: Morning Collection Route
Bot: 🗺️ Route Optimization Complete
     [Detailed route information]
```

## Important Notes

### ⚠️ Bot Token Sharing

**Both bots (route optimization and waste auditing) use the same Telegram bot token.**

**IMPORTANT:** Only run ONE bot at a time. If you want to switch between bots:

1. Stop the currently running bot (Ctrl+C)
2. Start the other bot
3. Both bots cannot run simultaneously with the same token

### Location Input

The bot supports three types of location input:

1. **Database Locations**: If you send a location name that exists in the database, it will use that location
2. **Addresses**: Full addresses will be geocoded using Nominatim (OpenStreetMap)
3. **Coordinates**: Send coordinates in format `lat, lng` (e.g., `19.0760, 72.8777`)

### Route Optimization

- Requires at least 2 locations
- Automatically selects an available vehicle
- Uses Google OR-Tools for optimization
- Routes are saved to the database and can be viewed in the web portal

## Troubleshooting

### Bot not responding
- Check if bot token is set correctly
- Verify internet connection
- Check if another bot instance is running

### Location not found
- Try using full address instead of name
- Use `/locations` to see available locations
- Check coordinates format: `lat, lng`

### Route optimization fails
- Ensure at least 2 locations are added
- Check if vehicles are available in database
- Verify locations have valid coordinates

## Technical Details

- **Framework**: python-telegram-bot 20.7
- **Geocoding**: geopy with Nominatim
- **Optimization**: Google OR-Tools VRP solver
- **Database**: Django ORM with existing models

## Support

For issues or questions, check:
- Web portal for route management
- Database for location/vehicle management
- Bot logs for error messages

