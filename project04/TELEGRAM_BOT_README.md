# 📱 Financial Ledger Telegram Bot

A comprehensive Telegram bot for managing your waste financial ledger with all features accessible via Telegram.

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Bot Token

Create a `.env` file in the `project04` directory:

```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
```

**Note:** This bot uses a different token than the route optimizer bot. Make sure to use a separate Telegram bot token.

### 3. Start the Bot

```bash
python start_telegram_bot.py
```

Or on Windows:
```bash
python start_telegram_bot.py
```

## 📋 Available Commands

### Company Management

- `/companies` - List all companies
- `/create_company` - Create a new company (interactive flow)
- `/company_info <company_id>` - Get detailed company information

**Example:**
```
/create_company
Company ID: C001
Company Name: Acme Corp
Location: Mumbai, India
Industry: Manufacturing (or 'skip')
```

### Transaction Management

- `/transaction` - Create a waste transaction (interactive flow)
- `/transactions <company_id> [start_date] [end_date]` - View transactions

**Example:**
```
/transaction
Company ID: C001
Material Type: Cardboard
Category: recyclable (or 1)
Quantity: 100
Collection Point: 1 (or 'skip')
Quality Score: 0.9 (or 'skip')
```

### Financial Reports

- `/report <company_id> [start_date] [end_date]` - Generate financial report
- `/pdf_report <company_id> [start_date] [end_date]` - Download PDF report
- `/dashboard <company_id>` - View dashboard analytics

**Example:**
```
/report C001
/report C001 2024-01-01 2024-01-31
/pdf_report C001
```

### Analytics

- `/trends <company_id> [days]` - View trends analysis (default: 30 days)
- `/forecast <company_id> [days]` - Get NWV forecast (default: 30 days)
- `/optimizations <company_id>` - Cost optimization recommendations

**Example:**
```
/trends C001
/trends C001 60
/forecast C001 90
/optimizations C001
```

### Revenue & Cost Entries

- `/revenue_entry` - Create revenue entry (interactive flow)
- `/revenue_analytics <company_id> [start_date] [end_date]` - Revenue analytics
- `/cost_entry` - Create cost entry (interactive flow)
- `/cost_analytics <company_id> [start_date] [end_date]` - Cost analytics

**Example:**
```
/revenue_entry
Transaction ID: 123
Actual Revenue: 5000

/cost_entry
Transaction ID: 123
Actual Cost: 2000
```

### Collection Points

- `/collection_points <company_id>` - List collection points
- `/create_collection_point <company_id>` - Create collection point (interactive)

**Example:**
```
/create_collection_point C001
Collection Point Name: Warehouse A
Location: Building 1, Floor 2
```

### General Commands

- `/start` - Show welcome message and command list
- `/help` - Show help message
- `/cancel` - Cancel current operation

## 💡 Usage Examples

### Complete Workflow Example

1. **Create a Company:**
   ```
   /create_company
   Company ID: C001
   Company Name: GreenTech Industries
   Location: Pune, Maharashtra
   Industry: Manufacturing
   ```

2. **Create Collection Point:**
   ```
   /create_collection_point C001
   Collection Point Name: Main Warehouse
   Location: Building A, Ground Floor
   ```

3. **Create Transaction:**
   ```
   /transaction
   Company ID: C001
   Material Type: Plastic
   Category: recyclable
   Quantity: 500
   Collection Point: 1
   Quality Score: 0.85
   ```

4. **Add Revenue Entry:**
   ```
   /revenue_entry
   Transaction ID: 1
   Actual Revenue: 12500
   ```

5. **Generate Report:**
   ```
   /report C001
   /pdf_report C001
   ```

6. **View Analytics:**
   ```
   /trends C001
   /forecast C001
   /optimizations C001
   ```

## 🔧 Features

### ✅ Complete Feature Set

- **Company Management**: Create, list, and view company details
- **Transaction Entry**: Create waste transactions with automatic price/cost calculation
- **Financial Reports**: Generate comprehensive reports with NWV calculations
- **PDF Reports**: Download detailed PDF reports via Telegram
- **Dashboard Analytics**: View real-time dashboard metrics
- **Trends Analysis**: Analyze NWV trends over time
- **Forecasting**: Predict future NWV using multiple methods
- **Cost Optimizations**: Get AI-powered optimization recommendations
- **Revenue Tracking**: Record actual revenue vs expected revenue
- **Cost Tracking**: Record actual costs with breakdown (disposal, transportation, processing, other)
- **Collection Points**: Manage collection points per company
- **Analytics**: Comprehensive revenue and cost analytics with variance analysis

### 🎯 Key Highlights

- **All Features**: Every feature from the web portal is available via Telegram
- **Dynamic Data**: All calculations use actual database data, nothing is hardcoded
- **Real-time**: Instant updates and calculations
- **PDF Support**: Generate and download PDF reports directly in Telegram
- **Interactive Flows**: Step-by-step guided flows for complex operations
- **Error Handling**: Comprehensive error handling with helpful messages

## 📊 Report Features

The financial reports include:

- **Executive Summary**: Total revenue, cost, and NWV
- **KPI Summary**: Diversion rate, revenue/kg, cost/kg, net value/kg
- **Material Breakdown**: Revenue by material type
- **Cost Breakdown**: Costs by category with detailed breakdown
- **Collection Point Analysis**: Performance by collection point
- **Trends**: Daily NWV trends
- **Transaction Register**: Detailed transaction list
- **Quality Metrics**: Average quality scores and contamination levels
- **Recommendations**: Data-driven operational recommendations
- **Risk Alerts**: Compliance and operational risk flags
- **Variance Analysis**: Actual vs expected revenue/cost analysis
- **Profitability Metrics**: Profit margins, ROI, efficiency ratios
- **Benchmark Comparison**: Performance vs industry/historical benchmarks

## 🔐 Security Notes

- Bot token is stored in `.env` file (not committed to git)
- Each operation validates company/transaction existence
- All database operations use proper session management
- Input validation on all user inputs

## 🐛 Troubleshooting

### Bot Not Responding

1. Check if bot is running:
   ```bash
   python start_telegram_bot.py
   ```

2. Verify token is set:
   ```bash
   # Check .env file exists and has TELEGRAM_BOT_TOKEN
   ```

3. Check database connection:
   - Ensure `waste_ledger.db` exists or database is accessible
   - Run `python setup.py` if needed

### Database Errors

- Ensure database is initialized: `python setup.py`
- Check database file permissions
- Verify SQLAlchemy models are imported correctly

### Import Errors

- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Check Python version (3.8+ required)
- Verify you're in the `project04` directory

## 📝 Notes

- **Date Format**: Use `YYYY-MM-DD` format for dates (e.g., `2024-01-15`)
- **Currency**: All amounts are in ₹ (Indian Rupees)
- **Quantities**: All quantities are in kg (kilograms)
- **Quality Scores**: Range from 0.0 to 1.0 (0% to 100%)
- **Conversation Flows**: Use `/cancel` to exit any interactive flow
- **PDF Reports**: Generated in `reports/` directory and sent via Telegram

## 🎉 Example Test Conversation

```
You: /start
Bot: Welcome! I help you manage your waste financial ledger...

You: /create_company
Bot: Please provide the company ID...
You: C001
Bot: Now provide the company name...
You: Test Company
Bot: Provide the company location...
You: Mumbai
Bot: Provide industry type (optional, or type 'skip')...
You: Manufacturing

Bot: ✅ Company Created Successfully!
     Name: Test Company
     ID: C001
     Location: Mumbai
     Industry: Manufacturing

You: /transaction
Bot: Enter the company ID...
You: C001
Bot: Enter material type...
You: Cardboard
Bot: Select material category...
You: recyclable
Bot: Enter quantity in kg...
You: 100
Bot: Select collection point (or type 'skip')...
You: skip
Bot: Enter quality score...
You: 0.9

Bot: ✅ Transaction Created!
     Transaction ID: 1
     Material: Cardboard
     Quantity: 100.00 kg
     Revenue: ₹1,200.00
     Cost: ₹0.00
     Net Value: ₹1,200.00

You: /report C001
Bot: 📊 Financial Report
     Company: Test Company
     Period: January 2024
     Total Revenue: ₹1,200.00
     Total Cost: ₹0.00
     Net Waste Value: ₹1,200.00
     ...
```

## 🔄 Switching Between Bots

If you have multiple bots (route optimizer and financial ledger):

1. **Only one bot can run at a time** if they share the same token
2. **Use different tokens** for each bot (recommended)
3. Stop one bot (Ctrl+C) before starting another

## 📚 Additional Resources

- See `README.md` for general project information
- See `backend/main.py` for API endpoint documentation
- See `backend/models.py` for database model structure

---

**Enjoy managing your financial ledger via Telegram! 🚀**

