"""
Telegram Bot for Financial Ledger - Complete Feature Implementation
Handles all financial ledger operations via Telegram
"""
import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import asyncio
from io import BytesIO
import html

# Setup Django-like environment for FastAPI
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

# Telegram Bot Imports
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, Document
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters
)
from asgiref.sync import sync_to_async

# Database and Models
from backend.database import SessionLocal, engine, Base, DB_FILE
from backend.models import (
    Company, WasteTransaction, CollectionPoint, MaterialPrice, DisposalCost,
    RevenueEntry, CostEntry, WasteCategory
)
from backend.waste_entry import WasteEntryService
from backend.waste_valuation import WasteValuationModule
from backend.analytics import AnalyticsEngine
from backend.pdf_generator import generate_pdf_report

# Load environment variables
from dotenv import load_dotenv
load_dotenv(BASE_DIR / '.env')

# Conversation States
(
    WAITING_COMPANY_ID,
    WAITING_COMPANY_NAME,
    WAITING_COMPANY_LOCATION,
    WAITING_COMPANY_INDUSTRY,
    WAITING_TRANSACTION_MATERIAL,
    WAITING_TRANSACTION_CATEGORY,
    WAITING_TRANSACTION_QUANTITY,
    WAITING_TRANSACTION_COLLECTION_POINT,
    WAITING_TRANSACTION_QUALITY,
    WAITING_REVENUE_TRANSACTION_ID,
    WAITING_REVENUE_AMOUNT,
    WAITING_COST_TRANSACTION_ID,
    WAITING_COST_AMOUNT,
    WAITING_COST_BREAKDOWN,
    WAITING_COLLECTION_POINT_NAME,
    WAITING_COLLECTION_POINT_LOCATION,
    WAITING_REPORT_COMPANY,
    WAITING_REPORT_START_DATE,
    WAITING_REPORT_END_DATE,
    WAITING_BULK_COMPANY,
    WAITING_BULK_TRANSACTIONS,
) = range(21)

# Helper function to format report exactly like portal
async def format_report_for_telegram(report: dict, company_name: str, start_date: datetime, end_date: datetime) -> List[str]:
    """Format report to match portal format exactly - returns list of messages (Telegram 4096 char limit)"""
    messages = []
    
    # Format period like portal
    period = report.get('report_period')
    if not period:
        start_str = start_date.strftime("%B %d, %Y")
        end_str = end_date.strftime("%B %d, %Y")
        period = f"{start_str} - {end_str}"
    
    # EXACTLY match portal logic for revenue display
    total_actual_revenue = report.get('total_actual_revenue', 0)
    total_expected_revenue = report.get('total_expected_revenue', 0)
    # Portal uses: total_actual_revenue if > 0, else total_revenue
    display_revenue = total_actual_revenue if (total_actual_revenue is not None and total_actual_revenue > 0) else report.get('total_revenue', 0)
    
    # EXACTLY match portal logic for cost display  
    total_actual_cost = report.get('total_actual_cost', 0)
    total_expected_cost = report.get('total_expected_cost', 0)
    # Portal always uses total_cost (which is display_cost from backend)
    display_cost = report.get('total_cost', 0)
    
    nwv = report.get('net_waste_value', 0)
    
    # Message 1: Header and Summary Metrics (matching portal's 3 metric cards)
    msg1 = f"📊 *Financial Report*\n\n"
    msg1 += f"*Company:* {report.get('company_name', company_name)}\n"
    msg1 += f"*Period:* {period}\n\n"
    msg1 += "*Summary Metrics:*\n\n"
    
    # Revenue Card (matching portal EXACTLY - from frontend/index.html line 797-811)
    msg1 += "💰 *Total Revenue from Recyclables*\n"
    msg1 += f"{format_currency(display_revenue)}\n"
    # Portal shows expected revenue breakdown ONLY if actual revenue exists AND is > 0
    if total_actual_revenue is not None and total_actual_revenue > 0 and total_expected_revenue is not None:
        variance = total_actual_revenue - total_expected_revenue
        variance_pct = (variance / total_expected_revenue * 100) if total_expected_revenue > 0 else 0
        variance_sign = "+" if variance >= 0 else ""
        msg1 += f"Expected: {format_currency(total_expected_revenue)} ({variance_sign}{variance_pct:.1f}%)\n"
    msg1 += "\n"
    
    # Cost Card (matching portal EXACTLY - portal always shows cost, with breakdown)
    msg1 += "💸 *Total Disposal Costs*\n"
    msg1 += f"{format_currency(display_cost)}\n"
    # Always show breakdown if we have actual or expected cost data
    if total_actual_cost is not None and total_actual_cost > 0:
        msg1 += f"Actual: {format_currency(total_actual_cost)}\n"
    if total_expected_cost is not None and total_expected_cost > 0:
        msg1 += f"Expected: {format_currency(total_expected_cost)}\n"
        # Show variance if we have both actual and expected
        if total_actual_cost is not None and total_actual_cost > 0:
            variance = total_actual_cost - total_expected_cost
            if abs(variance) > 0.01:
                variance_pct = (variance / total_expected_cost * 100) if total_expected_cost > 0 else 0
                variance_sign = "+" if variance >= 0 else ""
                msg1 += f"Variance: {variance_sign}{format_currency(variance)} ({variance_sign}{variance_pct:.1f}%)\n"
    msg1 += "Actual vs Expected Cost Tracking\n\n"
    
    # NWV Card (matching portal)
    msg1 += "📈 *Net Waste Value (NWV)*\n"
    msg1 += f"{format_currency(nwv)}\n"
    if report.get('historical_comparison'):
        change = report['historical_comparison'].get('nwv_change', 0)
        change_pct = report['historical_comparison'].get('nwv_change_percent', 0)
        change_symbol = "↑" if change >= 0 else "↓"
        msg1 += f"({change_symbol} {abs(change_pct):.1f}% vs previous period)\n"
    msg1 += f"\n*Total Transactions:* {report.get('total_transactions', 0)}\n"
    
    messages.append(msg1)
    
    # Message 2: Material-Wise Summary (matching portal table EXACTLY - from frontend/index.html line 1280-1326)
    material_summary = report.get('material_summary', [])
    if material_summary:
        msg2 = "📊 *Material-Wise Summary*\n\n"
        msg2 += "| Material Type | Total Quantity (kg) | Total Revenue (₹) | Total Cost (₹) | Net Value (₹) | Transactions |\n"
        msg2 += "|---------------|---------------------|-------------------|----------------|---------------|-------------|\n"
        for mat in material_summary:  # Show ALL materials (portal shows all, no limit)
            # Portal uses material_summary[].total_revenue which includes actual revenue from entries
            msg2 += f"| {mat['material_type']} | {mat['total_quantity_kg']:.2f} | {format_currency(mat['total_revenue'])} | {format_currency(mat['total_cost'])} | {format_currency(mat['net_value'])} | {mat['transaction_count']} |\n"
        messages.append(msg2)
    
    # Message 3: Category-Wise Summary (matching portal table EXACTLY - from frontend/index.html line 1328-1374)
    category_summary = report.get('category_summary', [])
    if category_summary:
        msg3 = "🗂️ *Category-Wise Summary*\n\n"
        msg3 += "| Category | Total Quantity (kg) | Total Revenue (₹) | Total Cost (₹) | Net Value (₹) | Transactions |\n"
        msg3 += "|----------|---------------------|-------------------|----------------|---------------|-------------|\n"
        for cat in category_summary:  # Show ALL categories (portal shows all)
            msg3 += f"| {cat['category']} | {cat['total_quantity_kg']:.2f} | {format_currency(cat['total_revenue'])} | {format_currency(cat['total_cost'])} | {format_currency(cat['net_value'])} | {cat['transaction_count']} |\n"
        messages.append(msg3)
    
    # Message 4: KPIs and Data Quality (matching portal)
    kpi = report.get('kpi_summary', {})
    data_quality = report.get('data_quality', {})
    
    msg4 = "📈 *Key Performance Indicators*\n\n"
    if kpi:
        msg4 += f"Diversion Rate: {kpi.get('diversion_rate_percent', 0):.1f}%\n"
        msg4 += f"Revenue/kg: {format_currency(kpi.get('revenue_per_kg', 0))}\n"
        msg4 += f"Cost/kg: {format_currency(kpi.get('cost_per_kg', 0))}\n"
        msg4 += f"Net Value/kg: {format_currency(kpi.get('net_value_per_kg', 0))}\n\n"
    
    if data_quality:
        completeness = data_quality.get('data_completeness_percent', 0)
        msg4 += "*Data Quality & Completeness*\n"
        msg4 += f"Data Completeness: {completeness:.1f}%\n"
        msg4 += f"Revenue Entries: {data_quality.get('revenue_entries_count', 0)}\n"
        msg4 += f"Cost Entries: {data_quality.get('cost_entries_count', 0)}\n"
        if completeness < 50:
            msg4 += "\n💡 Tip: Add more revenue and cost entries to improve data accuracy.\n"
    
    messages.append(msg4)
    
    # Message 5: Advanced Analytics - Variance Analysis (matching portal - ALWAYS include)
    variance_analysis = report.get('variance_analysis', {})
    profitability = report.get('profitability_metrics', {})
    
    msg5 = "📊 *Advanced Analytical Insights*\n\n"
    has_content = False
    
    if variance_analysis:
        msg5 += "*Variance Analysis*\n"
        msg5 += f"Revenue Variance: {format_currency(variance_analysis.get('revenue_variance', 0))} ({variance_analysis.get('revenue_variance_percent', 0):.2f}%)\n"
        msg5 += f"Cost Variance: {format_currency(variance_analysis.get('cost_variance', 0))} ({variance_analysis.get('cost_variance_percent', 0):.2f}%)\n"
        msg5 += f"Net Variance Impact: {format_currency(variance_analysis.get('net_variance_impact', 0))}\n\n"
        has_content = True
    
    if profitability:
        msg5 += "*Profitability Metrics*\n"
        msg5 += f"Profit Margin: {profitability.get('profit_margin_percent', 0):.2f}%\n"
        msg5 += f"Cost Efficiency Ratio: {profitability.get('cost_efficiency_ratio', 0):.2f}x\n"
        msg5 += f"ROI: {profitability.get('roi_percentage', 0):.2f}%\n"
        msg5 += f"Revenue Efficiency: {format_currency(profitability.get('revenue_efficiency_per_kg', 0))}/kg\n\n"
        has_content = True
    
    if not has_content:
        msg5 += "No advanced analytics available.\n"
    
    messages.append(msg5)
    
    # Message 6: Performance Metrics and Benchmark (matching portal - ALWAYS include)
    performance = report.get('performance_metrics', {})
    benchmark = report.get('benchmark_comparison', {})
    
    msg6 = "⚡ *Performance Metrics*\n\n"
    has_content = False
    
    if performance:
        msg6 += f"Avg Transaction Value: {format_currency(performance.get('avg_transaction_value', 0))}\n"
        msg6 += f"Avg Transaction NWV: {format_currency(performance.get('avg_transaction_nwv', 0))}\n"
        msg6 += f"Recyclable Efficiency: {performance.get('recyclable_efficiency_percent', 0):.2f}%\n"
        trend = performance.get('performance_trend', 'stable')
        trend_symbol = "↗" if trend == 'improving' else "↘" if trend == 'declining' else "→"
        msg6 += f"Performance Trend: {trend_symbol} {trend.title()}\n\n"
        has_content = True
    
    if benchmark:
        msg6 += "*Benchmark Comparison*\n"
        msg6 += f"Performance Rating: {benchmark.get('performance_rating', 'N/A').replace('_', ' ').title()}\n"
        msg6 += f"Revenue/kg vs Industry: {format_currency(benchmark.get('revenue_per_kg_vs_industry', 0))}\n"
        msg6 += f"Profit Margin vs Industry: {benchmark.get('profit_margin_vs_industry', 0):.2f}%\n"
        if benchmark.get('is_calculated'):
            msg6 += f"(Based on {benchmark.get('historical_transactions_count', 0)} historical transactions)\n"
        has_content = True
    
    if not has_content:
        msg6 += "No performance metrics available.\n"
    
    messages.append(msg6)
    
    # Message 7: Material Profitability and Cost Breakdown (matching portal - ALWAYS include)
    material_profitability = report.get('material_profitability', {})
    cost_breakdown = report.get('cost_breakdown_analysis', {})
    
    msg7 = "📦 *Material Profitability Analysis*\n\n"
    has_content = False
    
    if material_profitability and len(material_profitability) > 0:
        sorted_materials = sorted(
            material_profitability.items(),
            key=lambda x: x[1].get('profitability_score', 0),
            reverse=True
        )[:5]  # Top 5
        
        for mat_type, metrics in sorted_materials:
            msg7 += f"*{mat_type}*\n"
            msg7 += f"Profit Margin: {metrics.get('profit_margin_percent', 0):.2f}%\n"
            msg7 += f"Revenue/kg: {format_currency(metrics.get('revenue_per_kg', 0))}\n"
            msg7 += f"Cost/kg: {format_currency(metrics.get('cost_per_kg', 0))}\n"
            msg7 += f"Net Value/kg: {format_currency(metrics.get('net_value_per_kg', 0))}\n"
            msg7 += f"Profitability Score: {metrics.get('profitability_score', 0):.1f}\n\n"
        has_content = True
    
    if cost_breakdown:
        msg7 += "*Cost Breakdown Analysis*\n"
        if cost_breakdown.get('has_breakdown_data'):
            msg7 += f"Disposal: {format_currency(cost_breakdown.get('disposal_amount', 0))} ({cost_breakdown.get('disposal_percentage', 0):.1f}%)\n"
            msg7 += f"Transportation: {format_currency(cost_breakdown.get('transportation_amount', 0))} ({cost_breakdown.get('transportation_percentage', 0):.1f}%)\n"
            msg7 += f"Processing: {format_currency(cost_breakdown.get('processing_amount', 0))} ({cost_breakdown.get('processing_percentage', 0):.1f}%)\n"
            msg7 += f"Other: {format_currency(cost_breakdown.get('other_amount', 0))} ({cost_breakdown.get('other_percentage', 0):.1f}%)\n"
            has_content = True
        else:
            msg7 += "Cost breakdown data not available.\n"
            has_content = True
    
    if not has_content:
        msg7 += "No material profitability or cost breakdown data available.\n"
    
    messages.append(msg7)
    
    # Message 8: Recommendations (matching portal - ALWAYS include)
    recommendations = report.get('recommendations', [])
    msg8 = "💡 *Strategic Recommendations*\n\n"
    if recommendations:
        for rec in recommendations:
            msg8 += f"• {rec}\n"
    else:
        msg8 += "No recommendations available at this time.\n"
    messages.append(msg8)
    
    return messages

# Helper function to get database session
def get_db():
    db = SessionLocal()
    try:
        return db
    finally:
        pass  # Don't close here, let caller handle

async def get_db_async():
    """Get database session in async context"""
    return await sync_to_async(get_db)()

def format_currency(value: float) -> str:
    """Format currency value"""
    return f"₹{value:,.2f}"

def format_quantity(value: float) -> str:
    """Format quantity"""
    return f"{value:,.2f} kg"

def escape_markdown(text: str) -> str:
    """Escape special Markdown characters"""
    if not text:
        return ""
    # Escape Markdown special characters
    special_chars = ['*', '_', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    escaped = str(text)
    for char in special_chars:
        escaped = escaped.replace(char, f'\\{char}')
    return escaped

async def handle_plain_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle plain text messages that might be report parameters"""
    text = update.message.text.strip()
    
    # Check if it looks like report parameters (company_id and dates)
    parts = text.split()
    if len(parts) >= 1 and len(parts) <= 3:
        # Check if first part looks like a company ID (starts with C or is alphanumeric)
        if parts[0].upper().startswith('C') or parts[0].isalnum():
            await update.message.reply_text(
                "💡 <b>Tip:</b> To generate a report, use the command:\n\n"
                f"<code>/report {text}</code>\n\n"
                "Or use <code>/report</code> for step-by-step guidance.",
                parse_mode='HTML'
            )
            return
    
    # Default response for unrecognized messages
    await update.message.reply_text(
        "I didn't understand that. Use /help to see available commands."
    )

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command handler"""
    welcome_text = """✨ <b>🎯 FINANCIAL LEDGER BOT</b> ✨

<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>

👋 <b>Welcome to Your Financial Command Center!</b>

Manage your waste financial ledger with style and efficiency! 🚀

<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>

<b>📁 COMPANY MANAGEMENT</b>
┌─────────────────────────────────────┐
│ 🏢 /companies                       │
│    → List all companies             │
│                                     │
│ ➕ /create_company                  │
│    → Create a new company           │
│                                     │
│ 📋 /company_info &lt;company_id&gt;      │
│    → Get company details            │
└─────────────────────────────────────┘

<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>

<b>💼 TRANSACTIONS</b>
┌─────────────────────────────────────┐
│ ✏️ /transaction                     │
│    → Create a waste transaction     │
│                                     │
│ 📜 /transactions &lt;company_id&gt;      │
│    → View all transactions          │
│                                     │
│ 📦 /bulk_transaction                │
│    → Bulk import transactions       │
└─────────────────────────────────────┘

<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>

<b>📊 FINANCIAL REPORTS</b>
┌─────────────────────────────────────┐
│ 📈 /report &lt;company_id&gt;             │
│    → Generate financial report     │
│                                     │
│ 📄 /pdf_report &lt;company_id&gt;         │
│    → Download PDF report            │
│                                     │
│ 🔍 /analysis &lt;company_id&gt;         │
│    → Detailed financial analysis   │
│                                     │
│ 📊 /dashboard &lt;company_id&gt;         │
│    → View dashboard analytics       │
└─────────────────────────────────────┘

<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>

<b>📈 ANALYTICS & INSIGHTS</b>
┌─────────────────────────────────────┐
│ 📉 /trends &lt;company_id&gt;             │
│    → View trends analysis           │
│                                     │
│ 🔮 /forecast &lt;company_id&gt;          │
│    → Get NWV forecast               │
│                                     │
│ ⚡ /optimizations &lt;company_id&gt;      │
│    → Cost optimization tips         │
└─────────────────────────────────────┘

<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>

<b>💰 REVENUE & COSTS</b>
┌─────────────────────────────────────┐
│ 💵 /revenue_entry                    │
│    → Create revenue entry            │
│                                     │
│ 📊 /revenue_analytics &lt;company_id&gt;   │
│    → Revenue analytics               │
│                                     │
│ 💸 /cost_entry                       │
│    → Create cost entry               │
│                                     │
│ 📉 /cost_analytics &lt;company_id&gt;     │
│    → Cost analytics                 │
└─────────────────────────────────────┘

<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>

<b>📍 COLLECTION POINTS</b>
┌─────────────────────────────────────┐
│ 📍 /collection_points &lt;company_id&gt; │
│    → List collection points         │
│                                     │
│ ➕ /create_collection_point &lt;id&gt;     │
│    → Create collection point        │
└─────────────────────────────────────┘

<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>

<b>ℹ️ HELP & SUPPORT</b>
┌─────────────────────────────────────┐
│ ❓ /help                             │
│    → Show this help message         │
│                                     │
│ ❌ /cancel                           │
│    → Cancel current operation       │
└─────────────────────────────────────┘

<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>

💡 <i>Pro Tip:</i> Use commands with company ID for instant results!
Example: <code>/report C1234</code>

🎨 <i>Ready to manage your finances like a pro!</i> 🎨"""
    await update.message.reply_text(welcome_text, parse_mode='HTML')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Help command handler"""
    await start_command(update, context)

async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel current operation"""
    context.user_data.clear()
    await update.message.reply_text("✅ Operation cancelled. You can start a new command.")
    return ConversationHandler.END

# ==================== COMPANY MANAGEMENT ====================

async def list_companies_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List all companies"""
    db = SessionLocal()
    try:
        companies = await sync_to_async(list)(db.query(Company).all())
        
        if not companies:
            await update.message.reply_text("No companies found. Use /create_company to create one.")
            return
        
        text = "📋 *Companies List:*\n\n"
        for company in companies:
            text += f"*{company.name}*\n"
            text += f"ID: `{company.id}`\n"
            text += f"Location: {company.location}\n"
            if company.industry_type:
                text += f"Industry: {company.industry_type}\n"
            text += "\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    finally:
        db.close()

async def create_company_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start company creation flow"""
    await update.message.reply_text(
        "🏢 *Create New Company*\n\n"
        "Please provide the company ID (unique identifier):",
        parse_mode='Markdown'
    )
    return WAITING_COMPANY_ID

async def handle_company_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle company ID input"""
    company_id = update.message.text.strip()
    
    # Check if company already exists
    db = SessionLocal()
    try:
        existing = await sync_to_async(db.query(Company).filter(Company.id == company_id).first)()
        if existing:
            await update.message.reply_text(
                f"❌ Company with ID `{company_id}` already exists. Please use a different ID.",
                parse_mode='Markdown'
            )
            db.close()
            return WAITING_COMPANY_ID
    finally:
        db.close()
    
    context.user_data['company_id'] = company_id
    await update.message.reply_text("Now provide the company name:")
    return WAITING_COMPANY_NAME

async def handle_company_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle company name input"""
    context.user_data['company_name'] = update.message.text.strip()
    await update.message.reply_text("Provide the company location:")
    return WAITING_COMPANY_LOCATION

async def handle_company_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle company location input"""
    context.user_data['company_location'] = update.message.text.strip()
    await update.message.reply_text(
        "Provide industry type (optional, or type 'skip' to skip):"
    )
    return WAITING_COMPANY_INDUSTRY

async def handle_company_industry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle company industry input and create company"""
    industry = update.message.text.strip()
    if industry.lower() == 'skip':
        industry = None
    
    db = SessionLocal()
    try:
        company = Company(
            id=context.user_data['company_id'],
            name=context.user_data['company_name'],
            location=context.user_data['company_location'],
            industry_type=industry
        )
        await sync_to_async(db.add)(company)
        await sync_to_async(db.commit)()
        await sync_to_async(db.refresh)(company)
        
        await update.message.reply_text(
            f"✅ *Company Created Successfully!*\n\n"
            f"*Name:* {company.name}\n"
            f"*ID:* `{company.id}`\n"
            f"*Location:* {company.location}\n"
            f"*Industry:* {company.industry_type or 'Not specified'}",
            parse_mode='Markdown'
        )
        context.user_data.clear()
    except Exception as e:
        await update.message.reply_text(f"❌ Error creating company: {str(e)}")
        db.rollback()
    finally:
        db.close()
    
    return ConversationHandler.END

async def company_info_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get company information"""
    if not context.args:
        await update.message.reply_text("Usage: /company_info <company_id>")
        return
    
    company_id = context.args[0]
    db = SessionLocal()
    try:
        company = await sync_to_async(db.query(Company).filter(Company.id == company_id).first)()
        
        if not company:
            await update.message.reply_text(f"❌ Company `{company_id}` not found.", parse_mode='Markdown')
            return
        
        # Get transaction count
        txn_count = await sync_to_async(db.query(WasteTransaction).filter(
            WasteTransaction.company_id == company_id
        ).count)()
        
        # Get collection points count
        cp_count = await sync_to_async(db.query(CollectionPoint).filter(
            CollectionPoint.company_id == company_id,
            CollectionPoint.is_active == True
        ).count)()
        
        text = f"🏢 *Company Information*\n\n"
        text += f"*Name:* {company.name}\n"
        text += f"*ID:* `{company.id}`\n"
        text += f"*Location:* {company.location}\n"
        text += f"*Industry:* {company.industry_type or 'Not specified'}\n"
        text += f"*Created:* {company.created_at.strftime('%Y-%m-%d')}\n"
        text += f"*Transactions:* {txn_count}\n"
        text += f"*Collection Points:* {cp_count}\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    finally:
        db.close()

# ==================== TRANSACTION MANAGEMENT ====================

async def transaction_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start transaction creation flow"""
    await update.message.reply_text(
        "✨ <b>CREATE WASTE TRANSACTION</b> ✨\n\n"
        "<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        "📝 <b>Step 1 of 5:</b> Enter the company ID\n\n"
        "💡 <i>Example:</i> <code>C1234</code>",
        parse_mode='HTML'
    )
    return WAITING_TRANSACTION_MATERIAL

async def handle_transaction_company(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle company ID for transaction"""
    company_id = update.message.text.strip()
    db = SessionLocal()
    try:
        company = await sync_to_async(db.query(Company).filter(Company.id == company_id).first)()
        if not company:
            await update.message.reply_text(f"❌ Company `{company_id}` not found.", parse_mode='Markdown')
            db.close()
            return WAITING_TRANSACTION_MATERIAL
    finally:
        db.close()
    
    context.user_data['txn_company_id'] = company_id
    await update.message.reply_text(
        "✨ <b>Step 2 of 5:</b> Enter material type\n\n"
        "💡 <i>Examples:</i> Cardboard, Plastic, Aluminum, Glass, Paper",
        parse_mode='HTML'
    )
    return WAITING_TRANSACTION_CATEGORY

async def handle_transaction_material(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle material type input"""
    context.user_data['txn_material_type'] = update.message.text.strip()
    
    categories_text = "✨ <b>Step 3 of 5:</b> Select material category\n\n"
    categories_text += "📋 <b>Available Categories:</b>\n"
    categories_text += "1️⃣ recyclable\n"
    categories_text += "2️⃣ non_recyclable\n"
    categories_text += "3️⃣ hazardous\n"
    categories_text += "4️⃣ organic\n"
    categories_text += "5️⃣ electronic\n\n"
    categories_text += "💡 Enter category name or number:"
    
    await update.message.reply_text(categories_text, parse_mode='HTML')
    return WAITING_TRANSACTION_QUANTITY

async def handle_transaction_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle category input"""
    category_input = update.message.text.strip().lower()
    
    category_map = {
        '1': 'recyclable',
        '2': 'non_recyclable',
        '3': 'hazardous',
        '4': 'organic',
        '5': 'electronic',
    }
    
    category = category_map.get(category_input, category_input)
    
    try:
        WasteCategory(category)
    except ValueError:
        await update.message.reply_text(
            f"❌ Invalid category. Please use: recyclable, non_recyclable, hazardous, organic, or electronic"
        )
        return WAITING_TRANSACTION_QUANTITY
    
    context.user_data['txn_category'] = category
    await update.message.reply_text(
        "✨ <b>Step 4 of 5:</b> Enter quantity\n\n"
        "⚖️ Enter quantity in kg:\n"
        "💡 <i>Example:</i> 100",
        parse_mode='HTML'
    )
    return WAITING_TRANSACTION_COLLECTION_POINT

async def handle_transaction_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle quantity input"""
    try:
        quantity = float(update.message.text.strip())
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
    except ValueError:
        await update.message.reply_text("❌ Invalid quantity. Please enter a positive number.")
        return WAITING_TRANSACTION_COLLECTION_POINT
    
    context.user_data['txn_quantity'] = quantity
    
    # Get collection points for company
    db = SessionLocal()
    try:
        collection_points = await sync_to_async(list)(db.query(CollectionPoint).filter(
            CollectionPoint.company_id == context.user_data['txn_company_id'],
            CollectionPoint.is_active == True
        ).all())
        
        if collection_points:
            cp_text = "✨ <b>Step 5 of 5:</b> Select collection point\n\n"
            cp_text += "📍 <b>Available Collection Points:</b>\n"
            for cp in collection_points:
                cp_text += f"• {html.escape(cp.name)} (ID: <code>{cp.id}</code>)\n"
            cp_text += "\n💡 Enter collection point ID or type 'skip' to continue:"
            await update.message.reply_text(cp_text, parse_mode='HTML')
        else:
            await update.message.reply_text(
                "✨ <b>Step 5 of 5:</b> Collection Point\n\n"
                "📍 No collection points found. Type 'skip' to continue:",
                parse_mode='HTML'
            )
    finally:
        db.close()
    
    return WAITING_TRANSACTION_QUALITY

async def handle_transaction_collection_point(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle collection point input, then ask for quality"""
    cp_input = update.message.text.strip()
    
    if cp_input.lower() != 'skip':
        try:
            cp_id = int(cp_input)
            db = SessionLocal()
            try:
                cp = await sync_to_async(db.query(CollectionPoint).filter(
                    CollectionPoint.id == cp_id,
                    CollectionPoint.company_id == context.user_data['txn_company_id']
                ).first)()
                if not cp:
                    await update.message.reply_text("❌ Collection point not found. Type 'skip' to continue:")
                    db.close()
                    return WAITING_TRANSACTION_QUALITY
                context.user_data['txn_collection_point_id'] = cp_id
            finally:
                db.close()
        except ValueError:
            await update.message.reply_text("❌ Invalid collection point ID. Type 'skip' to continue:")
            return WAITING_TRANSACTION_QUALITY
    
    # Now ask for quality
    await update.message.reply_text(
        "✨ <b>Step 5 of 5:</b> Enter quality score\n\n"
        "📊 Quality score (0.0 to 1.0)\n"
        "💡 Type 'skip' for default 1.0",
        parse_mode='HTML'
    )
    return WAITING_TRANSACTION_QUALITY

async def handle_transaction_quality(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle quality input and create transaction"""
    quality_input = update.message.text.strip()
    quality_score = None
    
    if quality_input.lower() != 'skip':
        try:
            quality_score = float(quality_input)
            if not (0.0 <= quality_score <= 1.0):
                raise ValueError("Quality score must be between 0.0 and 1.0")
        except ValueError:
            await update.message.reply_text("❌ Invalid quality score. Using default 1.0.")
            quality_score = None
    
    # Create transaction
    db = SessionLocal()
    try:
        service = WasteEntryService(db)
        
        result = await sync_to_async(service.create_waste_transaction)(
            company_id=context.user_data['txn_company_id'],
            material_type=context.user_data['txn_material_type'],
            material_category=context.user_data['txn_category'],
            quantity_kg=context.user_data['txn_quantity'],
            collection_point_id=context.user_data.get('txn_collection_point_id'),
            quality_score=quality_score
        )
        
        text = "✅ <b>TRANSACTION CREATED SUCCESSFULLY!</b> ✅\n\n"
        text += "<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        text += f"<b>📋 Transaction ID:</b> <code>{result['transaction_id']}</code>\n"
        text += f"<b>📦 Material:</b> {html.escape(result['material_type'])}\n"
        text += f"<b>⚖️ Quantity:</b> {format_quantity(result['quantity_kg'])}\n\n"
        text += "<b>💰 Financial Summary:</b>\n"
        text += f"├─ Revenue: <b>{format_currency(result['total_revenue'])}</b>\n"
        text += f"├─ Cost: <b>{format_currency(result['disposal_cost'])}</b>\n"
        text += f"└─ Net Value: <b>{format_currency(result['net_value'])}</b> 💵\n\n"
        text += "<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        text += "🎉 <i>Transaction recorded successfully!</i>"
        
        await update.message.reply_text(text, parse_mode='HTML')
        context.user_data.clear()
    except Exception as e:
        import traceback
        error_msg = f"❌ <b>Error creating transaction:</b>\n\n<code>{html.escape(str(e))}</code>"
        await update.message.reply_text(error_msg, parse_mode='HTML')
        print(f"Transaction creation error: {str(e)}")
        traceback.print_exc()
    finally:
        db.close()
    
    return ConversationHandler.END

async def bulk_transaction_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start bulk transaction import flow"""
    await update.message.reply_text(
        "📦 <b>Bulk Transaction Import</b>\n\n"
        "Enter the company ID for bulk transactions:",
        parse_mode='HTML'
    )
    return WAITING_BULK_COMPANY

async def handle_bulk_company(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle company ID for bulk transactions"""
    company_id = update.message.text.strip()
    db = SessionLocal()
    try:
        company = await sync_to_async(db.query(Company).filter(Company.id == company_id).first)()
        if not company:
            await update.message.reply_text(
                f"❌ Company <code>{html.escape(company_id)}</code> not found.\n\n"
                "Please enter a valid company ID or /cancel to exit:",
                parse_mode='HTML'
            )
            db.close()
            return WAITING_BULK_COMPANY
    finally:
        db.close()
    
    context.user_data['bulk_company_id'] = company_id
    await update.message.reply_text(
        f"✅ <b>Company Selected:</b> {html.escape(company.name)}\n\n"
        "<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        "📝 <b>Step 2:</b> Enter transactions (one per line)\n\n"
        "<b>📋 Format:</b>\n"
        "<code>material_type, category, quantity_kg, [collection_point_id], [quality_score]</code>\n\n"
        "<b>✨ Examples:</b>\n"
        "┌─────────────────────────────────────┐\n"
        "│ <code>Cardboard, recyclable, 100, 1, 0.9</code> │\n"
        "│ <code>Plastic, recyclable, 50</code>            │\n"
        "│ <code>Aluminum, recyclable, 75, 2</code>         │\n"
        "└─────────────────────────────────────┘\n\n"
        "<b>📚 Categories:</b> recyclable, non_recyclable, hazardous, organic, electronic\n"
        "<b>⭐ Quality:</b> 0.0 to 1.0 (optional, default: 1.0)\n\n"
        "<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        "💡 Send <code>/done</code> when finished, or <code>/cancel</code> to exit.",
        parse_mode='HTML'
    )
    context.user_data['bulk_transactions'] = []
    return WAITING_BULK_TRANSACTIONS

async def handle_bulk_transactions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle bulk transaction entries"""
    text = update.message.text.strip()
    
    if text.lower() == '/done':
        # Process all transactions
        transactions = context.user_data.get('bulk_transactions', [])
        if not transactions:
            await update.message.reply_text(
                "❌ No transactions to process. Use /cancel to exit.",
                parse_mode='HTML'
            )
            return WAITING_BULK_TRANSACTIONS
        
        company_id = context.user_data['bulk_company_id']
        db = SessionLocal()
        success_count = 0
        error_count = 0
        errors = []
        
        try:
            service = WasteEntryService(db)
            
            for idx, txn_data in enumerate(transactions, 1):
                try:
                    result = await sync_to_async(service.create_waste_transaction)(
                        company_id=company_id,
                        material_type=txn_data['material_type'],
                        material_category=txn_data['category'],
                        quantity_kg=txn_data['quantity'],
                        collection_point_id=txn_data.get('collection_point_id'),
                        quality_score=txn_data.get('quality_score')
                    )
                    success_count += 1
                except Exception as e:
                    error_count += 1
                    errors.append(f"Transaction {idx}: {str(e)}")
            
            # Send summary
            summary = f"✅ <b>Bulk Import Complete!</b>\n\n"
            summary += f"📊 <b>Summary:</b>\n"
            summary += f"├─ Successful: {success_count}\n"
            summary += f"└─ Failed: {error_count}\n"
            
            if errors:
                summary += f"\n❌ <b>Errors:</b>\n"
                for error in errors[:5]:  # Show first 5 errors
                    summary += f"• {html.escape(error)}\n"
                if len(errors) > 5:
                    summary += f"• ... and {len(errors) - 5} more errors\n"
            
            await update.message.reply_text(summary, parse_mode='HTML')
            context.user_data.clear()
            return ConversationHandler.END
            
        except Exception as e:
            await update.message.reply_text(
                f"❌ Error processing bulk transactions: {html.escape(str(e))}",
                parse_mode='HTML'
            )
        finally:
            db.close()
        
        return ConversationHandler.END
    
    # Parse transaction line
    parts = [p.strip() for p in text.split(',')]
    
    if len(parts) < 3:
        await update.message.reply_text(
            "❌ Invalid format. Need at least: material_type, category, quantity_kg\n\n"
            "Example: <code>Cardboard, recyclable, 100</code>",
            parse_mode='HTML'
        )
        return WAITING_BULK_TRANSACTIONS
    
    try:
        material_type = parts[0]
        category = parts[1].lower()
        quantity = float(parts[2])
        
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        
        # Validate category
        try:
            WasteCategory(category)
        except ValueError:
            await update.message.reply_text(
                f"❌ Invalid category: {html.escape(category)}\n"
                "Valid categories: recyclable, non_recyclable, hazardous, organic, electronic",
                parse_mode='HTML'
            )
            return WAITING_BULK_TRANSACTIONS
        
        txn_data = {
            'material_type': material_type,
            'category': category,
            'quantity': quantity
        }
        
        # Optional collection point ID
        if len(parts) >= 4 and parts[3]:
            try:
                txn_data['collection_point_id'] = int(parts[3])
            except ValueError:
                pass  # Ignore if not a number
        
        # Optional quality score
        if len(parts) >= 5 and parts[4]:
            try:
                quality = float(parts[4])
                if 0.0 <= quality <= 1.0:
                    txn_data['quality_score'] = quality
            except ValueError:
                pass  # Ignore if not a valid number
        
        context.user_data['bulk_transactions'].append(txn_data)
        
        count = len(context.user_data['bulk_transactions'])
        await update.message.reply_text(
            f"✅ Transaction {count} added!\n"
            f"Material: <b>{html.escape(material_type)}</b>\n"
            f"Category: {category}\n"
            f"Quantity: {quantity} kg\n\n"
            "Send another transaction or <code>/done</code> to process all.",
            parse_mode='HTML'
        )
        
    except ValueError as e:
        await update.message.reply_text(
            f"❌ Invalid input: {html.escape(str(e))}\n\n"
            "Please check the format and try again.",
            parse_mode='HTML'
        )
    
    return WAITING_BULK_TRANSACTIONS

async def transactions_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List transactions for a company"""
    if not context.args:
        await update.message.reply_text("Usage: /transactions <company_id> [start_date] [end_date]")
        return
    
    company_id = context.args[0]
    start_date = None
    end_date = None
    
    if len(context.args) >= 2:
        try:
            start_date = datetime.strptime(context.args[1], "%Y-%m-%d")
        except ValueError:
            await update.message.reply_text("Invalid start date format. Use YYYY-MM-DD")
            return
    
    if len(context.args) >= 3:
        try:
            end_date = datetime.strptime(context.args[2], "%Y-%m-%d")
            end_date = end_date.replace(hour=23, minute=59, second=59)
        except ValueError:
            await update.message.reply_text("Invalid end date format. Use YYYY-MM-DD")
            return
    
    db = SessionLocal()
    try:
        service = WasteEntryService(db)
        transactions = await sync_to_async(service.get_transactions)(
            company_id=company_id,
            start_date=start_date,
            end_date=end_date
        )
        
        if not transactions:
            await update.message.reply_text(f"No transactions found for company `{company_id}`.", parse_mode='Markdown')
            return
        
        text = f"📋 *Transactions for {company_id}*\n\n"
        for txn in transactions[:10]:  # Show first 10
            text += f"*ID:* {txn['id']}\n"
            text += f"*Date:* {txn['transaction_date']}\n"
            text += f"*Material:* {txn['material_type']} ({txn['material_category']})\n"
            text += f"*Quantity:* {format_quantity(txn['quantity_kg'])}\n"
            text += f"*Revenue:* {format_currency(txn['total_revenue'])}\n"
            text += f"*Cost:* {format_currency(txn['disposal_cost'])}\n"
            text += f"*Net:* {format_currency(txn['net_value'])}\n\n"
        
        if len(transactions) > 10:
            text += f"... and {len(transactions) - 10} more transactions"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    finally:
        db.close()

# ==================== FINANCIAL REPORTS ====================

async def report_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start report generation - handles step-by-step flow (no args)"""
    # If args provided, delegate to report_command for direct processing
    if context.args and len(context.args) >= 1:
        await report_command(update, context)
        return ConversationHandler.END
    else:
        # Start conversation
        await update.message.reply_text(
            "📊 <b>Financial Report Generator</b>\n\n"
            "I'll help you generate a financial report step by step.\n\n"
            "Please send the <b>Company ID</b>:\n"
            "(Use /companies to see available companies)\n\n"
            "Or send everything in one message:\n"
            "<code>/report C1234 2025-01-01 2025-12-31</code>",
            parse_mode='HTML'
        )
        return WAITING_REPORT_COMPANY

async def handle_report_company(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle company ID input for report"""
    company_id = update.message.text.strip()
    context.user_data['report_company_id'] = company_id
    
    await update.message.reply_text(
        f"✅ Company ID: <b>{company_id}</b>\n\n"
        "Now send the <b>Start Date</b> (or send 'skip' for current month):\n"
        "Format: YYYY-MM-DD, DD/MM/YYYY, or DD-MM-YYYY",
        parse_mode='HTML'
    )
    return WAITING_REPORT_START_DATE

async def handle_report_start_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle start date input for report"""
    date_str = update.message.text.strip().lower()
    
    if date_str == 'skip':
        context.user_data['report_start_date'] = None
    else:
        context.user_data['report_start_date'] = date_str
    
    await update.message.reply_text(
        f"✅ Start Date: <b>{date_str if date_str != 'skip' else 'Current Month'}</b>\n\n"
        "Now send the <b>End Date</b> (or send 'skip' for today):\n"
        "Format: YYYY-MM-DD, DD/MM/YYYY, or DD-MM-YYYY",
        parse_mode='HTML'
    )
    return WAITING_REPORT_END_DATE

async def handle_report_end_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle end date input and generate report"""
    date_str = update.message.text.strip().lower()
    
    if date_str == 'skip':
        context.user_data['report_end_date'] = None
    else:
        context.user_data['report_end_date'] = date_str
    
    return await generate_report_from_context(update, context)

async def generate_report_from_context(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Generate report from context user_data"""
    company_id = context.user_data.get('report_company_id')
    if not company_id:
        await update.message.reply_text("❌ Company ID is required. Please start over with /report")
        context.user_data.clear()
        return ConversationHandler.END
    
    start_date_str = context.user_data.get('report_start_date')
    end_date_str = context.user_data.get('report_end_date')
    
    start_date = None
    end_date = None
    
    # Try multiple date formats
    date_formats = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"]
    
    if start_date_str:
        parsed = False
        for fmt in date_formats:
            try:
                start_date = datetime.strptime(start_date_str, fmt)
                parsed = True
                break
            except ValueError:
                continue
        if not parsed:
            await update.message.reply_text(
                "❌ Invalid start date format.\n\n"
                "Accepted formats:\n"
                "• YYYY-MM-DD (e.g., 2025-11-04)\n"
                "• DD/MM/YYYY (e.g., 04/11/2025)\n"
                "• DD-MM-YYYY (e.g., 04-11-2025)"
            )
            return WAITING_REPORT_START_DATE
    
    if end_date_str:
        parsed = False
        for fmt in date_formats:
            try:
                end_date = datetime.strptime(end_date_str, fmt)
                end_date = end_date.replace(hour=23, minute=59, second=59)
                parsed = True
                break
            except ValueError:
                continue
        if not parsed:
            await update.message.reply_text(
                "❌ Invalid end date format.\n\n"
                "Accepted formats:\n"
                "• YYYY-MM-DD (e.g., 2025-12-05)\n"
                "• DD/MM/YYYY (e.g., 05/12/2025)\n"
                "• DD-MM-YYYY (e.g., 05-12-2025)"
            )
            return WAITING_REPORT_END_DATE
    
    # Set default dates if not provided
    if not start_date:
        end_date = datetime.now()
        start_date = datetime(end_date.year, end_date.month, 1)
    if not end_date:
        end_date = datetime.now()
    
    # Clear context after extracting all needed data
    context.user_data.clear()
    
    # Generate report (reuse existing logic)
    db = SessionLocal()
    try:
        # First, check if company exists
        company = await sync_to_async(db.query(Company).filter(Company.id == company_id).first)()
        if not company:
            await update.message.reply_text(
                f"❌ Company `{company_id}` not found.\n\n"
                "Use /companies to see available companies.",
                parse_mode='Markdown'
            )
            return ConversationHandler.END
        
        valuation_module = WasteValuationModule(db)
        
        # Show processing message
        processing_msg = await update.message.reply_text("⏳ Generating report... Please wait.")
        
        # Ensure dates are set correctly - start of day for start_date, end of day for end_date (EXACTLY like portal)
        start_date = start_date.replace(hour=0, minute=0, second=0)
        end_date = end_date.replace(hour=23, minute=59, second=59)
        
        report = await sync_to_async(valuation_module.generate_report)(
            company_id, start_date, end_date, compare_historical=True
        )
        
        # Delete processing message
        try:
            await processing_msg.delete()
        except:
            pass
        
        # Format report exactly like portal - returns list of messages
        report_messages = await format_report_for_telegram(report, company.name, start_date, end_date)
        
        # Send all messages - ensure ALL sections are sent
        print(f"DEBUG: Generated {len(report_messages)} report messages")
        for i, msg in enumerate(report_messages):
            try:
                await update.message.reply_text(msg, parse_mode='Markdown')
                print(f"DEBUG: Sent message {i+1}/{len(report_messages)}")
            except Exception as e:
                print(f"ERROR sending message {i+1}: {str(e)}")
                # Try sending without parse_mode if Markdown fails
                try:
                    await update.message.reply_text(msg)
                except Exception as e2:
                    print(f"ERROR sending message {i+1} without parse_mode: {str(e2)}")
        
        return ConversationHandler.END
    except Exception as e:
        import traceback
        error_details = str(e)
        print(f"Report generation error: {error_details}")
        traceback.print_exc()
        
        # Provide helpful error message
        if "no such table" in error_details.lower():
            await update.message.reply_text(
                "❌ Database error: Tables not initialized.\n\n"
                "Please restart the bot to initialize the database."
            )
        elif "not found" in error_details.lower():
            await update.message.reply_text(
                f"❌ Error: {error_details}\n\n"
                "Make sure the company ID is correct. Use /companies to see available companies."
            )
        else:
            await update.message.reply_text(
                f"❌ Error generating report: {error_details}\n\n"
                "Please try again or contact support if the issue persists."
            )
        return ConversationHandler.END
    finally:
        db.close()

async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Generate financial report - handles direct command with arguments"""
    # Only handle if arguments are provided
    if not context.args or len(context.args) == 0:
        # No args - let conversation handler take over
        return
    
    # Process report directly when args provided
    company_id = context.args[0]
    start_date_str = context.args[1] if len(context.args) >= 2 else None
    end_date_str = context.args[2] if len(context.args) >= 3 else None
    
    # Parse dates immediately
    start_date = None
    end_date = None
    date_formats = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"]
    
    if start_date_str:
        parsed = False
        for fmt in date_formats:
            try:
                start_date = datetime.strptime(start_date_str, fmt)
                # CRITICAL: Match portal exactly - start of day
                start_date = start_date.replace(hour=0, minute=0, second=0)
                parsed = True
                break
            except ValueError:
                continue
        if not parsed:
            await update.message.reply_text(
                "❌ Invalid start date format.\n\n"
                "Accepted formats:\n"
                "• YYYY-MM-DD (e.g., 2025-11-04)\n"
                "• DD/MM/YYYY (e.g., 04/11/2025)\n"
                "• DD-MM-YYYY (e.g., 04-11-2025)"
            )
            return
    
    if end_date_str:
        parsed = False
        for fmt in date_formats:
            try:
                end_date = datetime.strptime(end_date_str, fmt)
                # CRITICAL: Match portal exactly - end of day
                end_date = end_date.replace(hour=23, minute=59, second=59)
                parsed = True
                break
            except ValueError:
                continue
        if not parsed:
            await update.message.reply_text(
                "❌ Invalid end date format.\n\n"
                "Accepted formats:\n"
                "• YYYY-MM-DD (e.g., 2025-12-05)\n"
                "• DD/MM/YYYY (e.g., 05/12/2025)\n"
                "• DD-MM-YYYY (e.g., 05-12-2025)"
            )
            return
    
    # Set defaults if not provided (matching portal logic)
    if not start_date:
        end_date = datetime.now()
        start_date = datetime(end_date.year, end_date.month, 1)
    if not end_date:
        end_date = datetime.now()
    
    # CRITICAL: Ensure dates match portal EXACTLY (no microseconds - portal doesn't set them)
    # Portal uses: start_dt.replace(hour=0, minute=0, second=0) and end_dt.replace(hour=23, minute=59, second=59)
    start_date = start_date.replace(hour=0, minute=0, second=0)
    end_date = end_date.replace(hour=23, minute=59, second=59)
    
    # Generate report directly
    db = SessionLocal()
    try:
        company = await sync_to_async(db.query(Company).filter(Company.id == company_id).first)()
        if not company:
            await update.message.reply_text(
                f"❌ Company `{company_id}` not found.\n\n"
                "Use /companies to see available companies.",
                parse_mode='Markdown'
            )
            return
        
        valuation_module = WasteValuationModule(db)
        
        processing_msg = await update.message.reply_text("⏳ Generating report... Please wait.")
        
        # DEBUG: Log query parameters to ensure they match portal
        print(f"\n{'='*60}")
        print(f"DEBUG REPORT QUERY:")
        print(f"  Company ID: {company_id}")
        print(f"  Start Date: {start_date} ({start_date.isoformat()})")
        print(f"  End Date: {end_date} ({end_date.isoformat()})")
        print(f"  Database Path: {engine.url}")
        print(f"  Database File: {DB_FILE}")
        print(f"  Database Exists: {DB_FILE.exists()}")
        
        # Check what transactions exist in database
        from backend.models import WasteTransaction
        all_txns = await sync_to_async(list)(db.query(WasteTransaction).filter(
            WasteTransaction.company_id == company_id
        ).all())
        print(f"  Total transactions for company in DB: {len(all_txns)}")
        if all_txns:
            print(f"  Date range in DB: {min(t.transaction_date for t in all_txns)} to {max(t.transaction_date for t in all_txns)}")
            date_range_txns = [t for t in all_txns if start_date <= t.transaction_date <= end_date]
            print(f"  Transactions in date range: {len(date_range_txns)}")
            if date_range_txns:
                print(f"  Materials in range: {set(t.material_type for t in date_range_txns)}")
        print(f"{'='*60}\n")
        
        report = await sync_to_async(valuation_module.generate_report)(
            company_id, start_date, end_date, compare_historical=True
        )
        
        # DEBUG: Log report summary
        print(f"\n{'='*60}")
        print(f"DEBUG REPORT RESULT:")
        print(f"  Company: {report.get('company_name', 'N/A')}")
        print(f"  Total Revenue: {report.get('total_revenue', 0)}")
        print(f"  Total Expected Revenue: {report.get('total_expected_revenue', 0)}")
        print(f"  Total Actual Revenue: {report.get('total_actual_revenue', 0)}")
        print(f"  Total Cost: {report.get('total_cost', 0)}")
        print(f"  Total Expected Cost: {report.get('total_expected_cost', 0)}")
        print(f"  Total Actual Cost: {report.get('total_actual_cost', 0)}")
        print(f"  Transactions: {report.get('total_transactions', 0)}")
        print(f"  Materials: {len(report.get('material_summary', []))}")
        if report.get('material_summary'):
            print(f"  Material Types: {[m['material_type'] for m in report.get('material_summary', [])]}")
        print(f"{'='*60}\n")
        
        try:
            await processing_msg.delete()
        except:
            pass
        
        # Format report exactly like portal - returns list of messages
        report_messages = await format_report_for_telegram(report, company.name, start_date, end_date)
        
        # Send all messages - ensure ALL sections are sent
        print(f"DEBUG: Generated {len(report_messages)} report messages")
        for i, msg in enumerate(report_messages):
            try:
                await update.message.reply_text(msg, parse_mode='Markdown')
                print(f"DEBUG: Sent message {i+1}/{len(report_messages)}")
            except Exception as e:
                print(f"ERROR sending message {i+1}: {str(e)}")
                # Try sending without parse_mode if Markdown fails
                try:
                    await update.message.reply_text(msg)
                except Exception as e2:
                    print(f"ERROR sending message {i+1} without parse_mode: {str(e2)}")
    except Exception as e:
        import traceback
        error_details = str(e)
        print(f"Report generation error: {error_details}")
        traceback.print_exc()
        
        # Provide helpful error message
        if "no such table" in error_details.lower():
            await update.message.reply_text(
                "❌ Database error: Tables not initialized.\n\n"
                "Please restart the bot to initialize the database."
            )
        elif "not found" in error_details.lower():
            await update.message.reply_text(
                f"❌ Error: {error_details}\n\n"
                "Make sure the company ID is correct. Use /companies to see available companies."
            )
        else:
            await update.message.reply_text(
                f"❌ Error generating report: {error_details}\n\n"
                "Please try again or contact support if the issue persists."
            )
    finally:
        db.close()

async def pdf_report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Generate and send PDF report"""
    if not context.args:
        help_text = """📄 <b>PDF Report Command</b>

<b>Usage:</b>
/pdf_report &lt;company_id&gt; [start_date] [end_date]

<b>Examples:</b>
/pdf_report C1234
/pdf_report C1234 2025-01-01 2025-12-31
/pdf_report C1234 2025-11-04 2025-12-05

<b>Date Format:</b> YYYY-MM-DD, DD/MM/YYYY, or DD-MM-YYYY

<b>Note:</b> If dates are not provided, report will be for current month.

<b>To see available companies:</b>
/companies"""
        await update.message.reply_text(help_text, parse_mode='HTML')
        return
    
    company_id = context.args[0]
    start_date = None
    end_date = None
    
    # Try multiple date formats
    date_formats = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"]
    
    if len(context.args) >= 2:
        date_str = context.args[1]
        parsed = False
        for fmt in date_formats:
            try:
                start_date = datetime.strptime(date_str, fmt)
                parsed = True
                break
            except ValueError:
                continue
        if not parsed:
            await update.message.reply_text(
                "❌ Invalid start date format.\n\n"
                "Accepted formats:\n"
                "• YYYY-MM-DD (e.g., 2025-11-04)\n"
                "• DD/MM/YYYY (e.g., 04/11/2025)\n"
                "• DD-MM-YYYY (e.g., 04-11-2025)"
            )
            return
    
    if len(context.args) >= 3:
        date_str = context.args[2]
        parsed = False
        for fmt in date_formats:
            try:
                end_date = datetime.strptime(date_str, fmt)
                end_date = end_date.replace(hour=23, minute=59, second=59)
                parsed = True
                break
            except ValueError:
                continue
        if not parsed:
            await update.message.reply_text(
                "❌ Invalid end date format.\n\n"
                "Accepted formats:\n"
                "• YYYY-MM-DD (e.g., 2025-12-05)\n"
                "• DD/MM/YYYY (e.g., 05/12/2025)\n"
                "• DD-MM-YYYY (e.g., 05-12-2025)"
            )
            return
    
    db = SessionLocal()
    try:
        # Validate company exists first
        company = await sync_to_async(db.query(Company).filter(Company.id == company_id).first)()
        if not company:
            await update.message.reply_text(
                f"❌ Company `{company_id}` not found.\n\n"
                "Use /companies to see available companies.",
                parse_mode='Markdown'
            )
            return
        
        valuation_module = WasteValuationModule(db)
        
        if not start_date:
            end_date = datetime.now()
            start_date = datetime(end_date.year, end_date.month, 1)
        if not end_date:
            end_date = datetime.now()
        
        # CRITICAL: Ensure dates match portal exactly (start of day, end of day)
        start_date = start_date.replace(hour=0, minute=0, second=0)
        end_date = end_date.replace(hour=23, minute=59, second=59)
        
        # Generate report
        processing_msg = await update.message.reply_text("⏳ Generating report data... Please wait.")
        
        report = await sync_to_async(valuation_module.generate_report)(
            company_id, start_date, end_date
        )
        
        try:
            await processing_msg.delete()
        except:
            pass
        
        # Generate PDF
        processing_pdf_msg = await update.message.reply_text("⏳ Generating PDF report... Please wait.")
        
        try:
            pdf_path = await sync_to_async(generate_pdf_report)(report, company_id)
            
            # Verify PDF file exists
            if not os.path.exists(pdf_path):
                raise FileNotFoundError(f"PDF file was not created at {pdf_path}")
            
            # Check file size
            file_size = os.path.getsize(pdf_path)
            if file_size == 0:
                raise ValueError("PDF file is empty")
            
            # Send PDF
            with open(pdf_path, 'rb') as pdf_file:
                await update.message.reply_document(
                    document=pdf_file,
                    filename=os.path.basename(pdf_path),
                    caption=f"📄 Financial Report for {report['company_name']}\nPeriod: {report['report_period']}"
                )
            
            # Delete processing message
            try:
                await processing_pdf_msg.delete()
            except:
                pass
            
            # Clean up PDF file after sending (optional - you can keep it for reference)
            # os.remove(pdf_path)
            
        except Exception as pdf_error:
            import traceback
            error_details = str(pdf_error)
            print(f"PDF generation error: {error_details}")
            traceback.print_exc()
            
            # Delete processing message
            try:
                await processing_pdf_msg.delete()
            except:
                pass
            
            # Provide helpful error message
            if "No such file or directory" in error_details or "reports" in error_details.lower():
                await update.message.reply_text(
                    "❌ Error: Could not create PDF file.\n\n"
                    "The reports directory could not be created. Please check file permissions."
                )
            elif "Permission" in error_details or "permission" in error_details.lower():
                await update.message.reply_text(
                    "❌ Error: Permission denied when creating PDF file.\n\n"
                    "Please check file permissions for the reports directory."
                )
            else:
                await update.message.reply_text(
                    f"❌ Error generating PDF: {error_details}\n\n"
                    "Please try again or contact support if the issue persists."
                )
    except Exception as e:
        import traceback
        error_details = str(e)
        print(f"Report generation error: {error_details}")
        traceback.print_exc()
        
        # Provide helpful error message
        if "no such table" in error_details.lower():
            await update.message.reply_text(
                "❌ Database error: Tables not initialized.\n\n"
                "Please restart the bot to initialize the database."
            )
        elif "not found" in error_details.lower():
            await update.message.reply_text(
                f"❌ Error: {error_details}\n\n"
                "Make sure the company ID is correct. Use /companies to see available companies."
            )
        else:
            await update.message.reply_text(
                f"❌ Error generating report: {error_details}\n\n"
                "Please try again or contact support if the issue persists."
            )
    finally:
        db.close()

async def analysis_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get detailed financial analysis - separate from report generation"""
    if not context.args:
        help_text = """📈 <b>Financial Analysis Command</b>

<b>Usage:</b>
/analysis &lt;company_id&gt; [start_date] [end_date]

<b>Examples:</b>
/analysis C1234
/analysis C1234 2025-01-01 2025-12-31

<b>Date Format:</b> YYYY-MM-DD, DD/MM/YYYY, or DD-MM-YYYY

<b>Note:</b> This provides detailed analysis separate from report generation.

<b>To see available companies:</b>
/companies"""
        await update.message.reply_text(help_text, parse_mode='HTML')
        return
    
    company_id = context.args[0]
    start_date = None
    end_date = None
    
    # Try multiple date formats
    date_formats = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"]
    
    if len(context.args) >= 2:
        date_str = context.args[1]
        parsed = False
        for fmt in date_formats:
            try:
                start_date = datetime.strptime(date_str, fmt)
                # CRITICAL: Match portal exactly - start of day
                start_date = start_date.replace(hour=0, minute=0, second=0)
                parsed = True
                break
            except ValueError:
                continue
        if not parsed:
            await update.message.reply_text("❌ Invalid start date format. Use YYYY-MM-DD, DD/MM/YYYY, or DD-MM-YYYY")
            return
    
    if len(context.args) >= 3:
        date_str = context.args[2]
        parsed = False
        for fmt in date_formats:
            try:
                end_date = datetime.strptime(date_str, fmt)
                # CRITICAL: Match portal exactly - end of day
                end_date = end_date.replace(hour=23, minute=59, second=59)
                parsed = True
                break
            except ValueError:
                continue
        if not parsed:
            await update.message.reply_text("❌ Invalid end date format. Use YYYY-MM-DD, DD/MM/YYYY, or DD-MM-YYYY")
            return
    
    db = SessionLocal()
    try:
        company = await sync_to_async(db.query(Company).filter(Company.id == company_id).first)()
        if not company:
            await update.message.reply_text(f"❌ Company `{company_id}` not found.", parse_mode='Markdown')
            return
        
        valuation_module = WasteValuationModule(db)
        
        if not start_date:
            end_date = datetime.now()
            start_date = datetime(end_date.year, end_date.month, 1)
        if not end_date:
            end_date = datetime.now()
        
        processing_msg = await update.message.reply_text("⏳ Analyzing data... Please wait.")
        
        # Ensure dates are set correctly - start of day for start_date, end of day for end_date (EXACTLY like portal)
        start_date = start_date.replace(hour=0, minute=0, second=0)
        end_date = end_date.replace(hour=23, minute=59, second=59)
        
        report = await sync_to_async(valuation_module.generate_report)(
            company_id, start_date, end_date, compare_historical=True
        )
        
        try:
            await processing_msg.delete()
        except:
            pass
        
        # Detailed Analysis Section - ALL FROM DATABASE, NO HARDCODED DATA
        # Use HTML parse mode to avoid Markdown parsing issues
        company_name = html.escape(str(report.get('company_name', company.name)))
        
        text = f"📈 <b>Financial Analysis</b>\n\n"
        text += f"<b>Company:</b> {company_name}\n"
        
        period = report.get('report_period')
        if not period:
            start_str = start_date.strftime("%Y-%m-%d")
            end_str = end_date.strftime("%Y-%m-%d")
            period = f"{start_str} to {end_str}"
        period_escaped = html.escape(str(period))
        text += f"<b>Period:</b> {period_escaped}\n\n"
        
        # Variance Analysis
        variance_analysis = report.get('variance_analysis', {})
        if variance_analysis:
            text += "<b>Variance Analysis:</b>\n"
            text += f"Revenue Variance: {format_currency(variance_analysis.get('revenue_variance', 0))}\n"
            text += f"  ({variance_analysis.get('revenue_variance_percent', 0):.1f}%)\n"
            text += f"Cost Variance: {format_currency(variance_analysis.get('cost_variance', 0))}\n"
            text += f"  ({variance_analysis.get('cost_variance_percent', 0):.1f}%)\n"
            text += f"Net Impact: {format_currency(variance_analysis.get('net_variance_impact', 0))}\n\n"
        
        # Profitability Metrics
        profitability = report.get('profitability_metrics', {})
        if profitability:
            text += "<b>Profitability Metrics:</b>\n"
            text += f"Profit Margin: {profitability.get('profit_margin_percent', 0):.1f}%\n"
            text += f"Cost Efficiency Ratio: {profitability.get('cost_efficiency_ratio', 0):.2f}\n"
            text += f"ROI: {profitability.get('roi_percentage', 0):.1f}%\n\n"
        
        # Performance Metrics
        performance = report.get('performance_metrics', {})
        if performance:
            text += "<b>Performance Metrics:</b>\n"
            text += f"Avg Transaction Value: {format_currency(performance.get('avg_transaction_value', 0))}\n"
            text += f"Avg Transaction NWV: {format_currency(performance.get('avg_transaction_nwv', 0))}\n"
            text += f"Recyclable Efficiency: {performance.get('recyclable_efficiency_percent', 0):.1f}%\n"
            perf_trend = html.escape(str(performance.get('performance_trend', 'N/A')))
            text += f"Performance Trend: {perf_trend}\n\n"
        
        # Material Profitability
        material_profitability = report.get('material_profitability', {})
        if material_profitability:
            text += "<b>Top 3 Materials by Profitability:</b>\n"
            sorted_materials = sorted(
                material_profitability.items(),
                key=lambda x: x[1].get('profitability_score', 0),
                reverse=True
            )[:3]
            for mat_type, metrics in sorted_materials:
                mat_type_escaped = html.escape(str(mat_type))
                text += f"• {mat_type_escaped}:\n"
                text += f"  Profit Margin: {metrics.get('profit_margin_percent', 0):.1f}%\n"
                text += f"  Revenue/kg: {format_currency(metrics.get('revenue_per_kg', 0))}\n"
                text += f"  Net Value/kg: {format_currency(metrics.get('net_value_per_kg', 0))}\n"
            text += "\n"
        
        # Benchmark Comparison
        benchmark = report.get('benchmark_comparison', {})
        if benchmark:
            text += "<b>Benchmark Comparison:</b>\n"
            text += f"Revenue/kg vs Benchmark: {format_currency(benchmark.get('revenue_per_kg_vs_industry', 0))}\n"
            text += f"Profit Margin vs Benchmark: {benchmark.get('profit_margin_vs_industry', 0):.1f}%\n"
            perf_rating = html.escape(str(benchmark.get('performance_rating', 'N/A')).replace('_', ' '))
            text += f"Performance Rating: {perf_rating}\n"
            if benchmark.get('is_calculated'):
                text += f"  (Based on {benchmark.get('historical_transactions_count', 0)} historical transactions)\n"
            text += "\n"
        
        # Cost Breakdown Analysis
        cost_breakdown = report.get('cost_breakdown_analysis', {})
        if cost_breakdown and cost_breakdown.get('has_breakdown_data'):
            text += "<b>Cost Breakdown:</b>\n"
            text += f"Disposal: {format_currency(cost_breakdown.get('disposal_amount', 0))} ({cost_breakdown.get('disposal_percentage', 0):.1f}%)\n"
            text += f"Transportation: {format_currency(cost_breakdown.get('transportation_amount', 0))} ({cost_breakdown.get('transportation_percentage', 0):.1f}%)\n"
            text += f"Processing: {format_currency(cost_breakdown.get('processing_amount', 0))} ({cost_breakdown.get('processing_percentage', 0):.1f}%)\n"
            text += f"Other: {format_currency(cost_breakdown.get('other_amount', 0))} ({cost_breakdown.get('other_percentage', 0):.1f}%)\n\n"
        
        # Split long messages if needed (Telegram 4096 char limit)
        if len(text) > 4000:
            # Split into multiple messages
            parts = []
            current_part = ""
            for line in text.split('\n'):
                if len(current_part) + len(line) + 1 > 4000:
                    parts.append(current_part)
                    current_part = line + '\n'
                else:
                    current_part += line + '\n'
            if current_part:
                parts.append(current_part)
            
            for part in parts:
                await update.message.reply_text(part, parse_mode='HTML')
        else:
            await update.message.reply_text(text, parse_mode='HTML')
    except Exception as e:
        import traceback
        error_details = str(e)
        print(f"Analysis error: {error_details}")
        traceback.print_exc()
        
        # Provide helpful error message
        if "no such table" in error_details.lower():
            await update.message.reply_text(
                "❌ Database error: Tables not initialized.\n\n"
                "Please restart the bot to initialize the database."
            )
        elif "not found" in error_details.lower():
            await update.message.reply_text(
                f"❌ Error: {error_details}\n\n"
                "Make sure the company ID is correct. Use /companies to see available companies."
            )
        else:
            await update.message.reply_text(
                f"❌ Error generating analysis: {error_details}\n\n"
                "Please try again or contact support if the issue persists."
            )
    finally:
        db.close()

async def dashboard_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View dashboard analytics"""
    if not context.args:
        await update.message.reply_text("Usage: /dashboard <company_id>")
        return
    
    company_id = context.args[0]
    db = SessionLocal()
    try:
        valuation_module = WasteValuationModule(db)
        end_date = datetime.now()
        start_date = datetime(end_date.year, end_date.month, 1)
        
        # CRITICAL: Ensure dates match portal exactly (start of day, end of day)
        start_date = start_date.replace(hour=0, minute=0, second=0)
        end_date = end_date.replace(hour=23, minute=59, second=59)
        
        report = await sync_to_async(valuation_module.generate_report)(
            company_id, start_date, end_date
        )
        
        text = f"📈 *Dashboard Analytics*\n\n"
        text += f"*Company:* {report['company_name']}\n"
        text += f"*Period:* {report['report_period']}\n\n"
        
        # Summary
        text += "*Summary:*\n"
        text += f"Revenue: {format_currency(report['total_revenue'])}\n"
        text += f"Cost: {format_currency(report['total_cost'])}\n"
        text += f"NWV: {format_currency(report['net_waste_value'])}\n\n"
        
        # Material Summary (top 5)
        if report.get('material_summary'):
            text += "*Top Materials:*\n"
            for mat in report['material_summary'][:5]:
                text += f"• {mat['material_type']}: {format_currency(mat['net_value'])}\n"
            text += "\n"
        
        # Performance Metrics
        perf = report.get('performance_metrics', {})
        if perf:
            text += "*Performance:*\n"
            text += f"Avg Transaction Value: {format_currency(perf.get('avg_transaction_value', 0))}\n"
            text += f"Trend: {perf.get('performance_trend', 'stable').title()}\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")
    finally:
        db.close()

# ==================== ANALYTICS ====================

async def trends_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View trends analysis"""
    if not context.args:
        await update.message.reply_text("Usage: /trends <company_id> [days]")
        return
    
    company_id = context.args[0]
    days = 30
    if len(context.args) >= 2:
        try:
            days = int(context.args[1])
        except ValueError:
            pass
    
    db = SessionLocal()
    try:
        engine = AnalyticsEngine(db)
        trends = await sync_to_async(engine.calculate_trends)(company_id, days)
        
        text = f"📈 *Trends Analysis*\n\n"
        text += f"*Period:* Last {days} days\n\n"
        
        if trends.get('error'):
            text += f"⚠️ {trends['error']}\n"
        else:
            text += f"*Trend:* {trends.get('trend_direction', 'stable').title()}\n"
            text += f"*Change:* {trends.get('trend_percentage', 0):.1f}%\n"
            text += f"*Average NWV:* {format_currency(trends.get('average_nwv', 0))}\n"
            text += f"*Peak NWV:* {format_currency(trends.get('peak_nwv', 0))}\n"
            text += f"*Lowest NWV:* {format_currency(trends.get('lowest_nwv', 0))}\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")
    finally:
        db.close()

async def forecast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get NWV forecast"""
    if not context.args:
        await update.message.reply_text("Usage: /forecast <company_id> [days]")
        return
    
    company_id = context.args[0]
    days = 30
    if len(context.args) >= 2:
        try:
            days = int(context.args[1])
        except ValueError:
            pass
    
    db = SessionLocal()
    try:
        engine = AnalyticsEngine(db)
        forecast = await sync_to_async(engine.forecast_nwv)(company_id, days)
        
        text = f"🔮 *NWV Forecast*\n\n"
        
        if forecast.get('error'):
            text += f"⚠️ {forecast['error']}\n"
        else:
            text += f"*Forecast Period:* {days} days\n"
            text += f"*Predicted Revenue:* {format_currency(forecast.get('predicted_revenue', 0))}\n"
            text += f"*Predicted Cost:* {format_currency(forecast.get('predicted_cost', 0))}\n"
            text += f"*Predicted NWV:* {format_currency(forecast.get('predicted_nwv', 0))}\n"
            text += f"*Confidence:* {forecast.get('confidence_level', 0):.1%}\n"
            text += f"*Method:* {forecast.get('method', 'N/A')}\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")
    finally:
        db.close()

async def optimizations_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get cost optimization recommendations"""
    if not context.args:
        await update.message.reply_text("Usage: /optimizations <company_id>")
        return
    
    company_id = context.args[0]
    db = SessionLocal()
    try:
        engine = AnalyticsEngine(db)
        optimizations = await sync_to_async(engine.generate_cost_optimizations)(company_id)
        
        text = f"💡 *Cost Optimizations*\n\n"
        
        if not optimizations:
            text += "No optimization recommendations available.\n"
        else:
            for idx, opt in enumerate(optimizations, 1):
                text += f"*{idx}. {opt.get('type', 'N/A').title()}*\n"
                text += f"Potential Savings: {format_currency(opt.get('potential_savings', 0))}\n"
                text += f"{opt.get('recommendation', 'N/A')}\n\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")
    finally:
        db.close()

# ==================== REVENUE & COST ENTRIES ====================

async def revenue_entry_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start revenue entry creation"""
    await update.message.reply_text(
        "💰 *Create Revenue Entry*\n\n"
        "Enter transaction ID:",
        parse_mode='Markdown'
    )
    return WAITING_REVENUE_TRANSACTION_ID

async def handle_revenue_transaction_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle transaction ID for revenue entry"""
    try:
        transaction_id = int(update.message.text.strip())
    except ValueError:
        await update.message.reply_text("❌ Invalid transaction ID. Please enter a number.")
        return WAITING_REVENUE_TRANSACTION_ID
    
    db = SessionLocal()
    try:
        transaction = await sync_to_async(db.query(WasteTransaction).filter(
            WasteTransaction.id == transaction_id
        ).first)()
        
        if not transaction:
            await update.message.reply_text(f"❌ Transaction {transaction_id} not found.")
            db.close()
            return WAITING_REVENUE_TRANSACTION_ID
        
        context.user_data['revenue_transaction_id'] = transaction_id
        await update.message.reply_text(
            f"Transaction found:\n"
            f"Material: {transaction.material_type}\n"
            f"Quantity: {format_quantity(transaction.quantity_kg)}\n"
            f"Expected Revenue: {format_currency(transaction.total_revenue or 0)}\n\n"
            "Enter actual revenue amount:"
        )
    finally:
        db.close()
    
    return WAITING_REVENUE_AMOUNT

async def handle_revenue_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle revenue amount and create entry"""
    try:
        actual_revenue = float(update.message.text.strip())
        if actual_revenue < 0:
            raise ValueError("Revenue cannot be negative")
    except ValueError:
        await update.message.reply_text("❌ Invalid amount. Please enter a positive number.")
        return WAITING_REVENUE_AMOUNT
    
    db = SessionLocal()
    try:
        transaction = await sync_to_async(db.query(WasteTransaction).filter(
            WasteTransaction.id == context.user_data['revenue_transaction_id']
        ).first)()
        
        expected_revenue = transaction.total_revenue or 0.0
        revenue_variance = actual_revenue - expected_revenue
        
        revenue_entry = RevenueEntry(
            transaction_id=context.user_data['revenue_transaction_id'],
            company_id=transaction.company_id,
            actual_revenue=actual_revenue,
            expected_revenue=expected_revenue,
            revenue_variance=revenue_variance,
            recorded_by=f"telegram_{update.effective_user.id}"
        )
        
        await sync_to_async(db.add)(revenue_entry)
        await sync_to_async(db.commit)()
        await sync_to_async(db.refresh)(revenue_entry)
        
        text = f"✅ *Revenue Entry Created!*\n\n"
        text += f"*Entry ID:* {revenue_entry.id}\n"
        text += f"*Transaction ID:* {revenue_entry.transaction_id}\n"
        text += f"*Actual Revenue:* {format_currency(actual_revenue)}\n"
        text += f"*Expected Revenue:* {format_currency(expected_revenue)}\n"
        text += f"*Variance:* {format_currency(revenue_variance)} ({revenue_variance/expected_revenue*100:.1f}%)" if expected_revenue > 0 else f"*Variance:* {format_currency(revenue_variance)}"
        
        await update.message.reply_text(text, parse_mode='Markdown')
        context.user_data.clear()
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")
        db.rollback()
    finally:
        db.close()
    
    return ConversationHandler.END

async def revenue_analytics_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get revenue analytics"""
    if not context.args:
        await update.message.reply_text("Usage: /revenue_analytics <company_id> [start_date] [end_date]")
        return
    
    company_id = context.args[0]
    start_date = None
    end_date = None
    
    if len(context.args) >= 2:
        try:
            start_date = datetime.strptime(context.args[1], "%Y-%m-%d")
        except ValueError:
            pass
    
    if len(context.args) >= 3:
        try:
            end_date = datetime.strptime(context.args[2], "%Y-%m-%d")
            end_date = end_date.replace(hour=23, minute=59, second=59)
        except ValueError:
            pass
    
    # Calculate analytics directly
    db = SessionLocal()
    try:
        from sqlalchemy import and_, or_
        
        # Parse dates
        if not end_date:
            end_date = datetime.now()
        if not start_date:
            start_date = end_date - timedelta(days=30)
        
        # Get transactions
        transactions = await sync_to_async(list)(db.query(WasteTransaction).filter(
            and_(
                WasteTransaction.company_id == company_id,
                WasteTransaction.transaction_date >= start_date,
                WasteTransaction.transaction_date <= end_date
            )
        ).all())
        
        transaction_ids = [t.id for t in transactions]
        
        # Get revenue entries
        revenue_query = db.query(RevenueEntry).filter(
            RevenueEntry.company_id == company_id
        )
        
        conditions = []
        conditions.append(
            and_(
                RevenueEntry.revenue_date >= start_date,
                RevenueEntry.revenue_date <= end_date
            )
        )
        if transaction_ids:
            conditions.append(RevenueEntry.transaction_id.in_(transaction_ids))
        
        if conditions:
            if len(conditions) > 1:
                revenue_query = revenue_query.filter(or_(*conditions))
            else:
                revenue_query = revenue_query.filter(conditions[0])
        
        revenue_entries = await sync_to_async(list)(revenue_query.all())
        
        # Calculate metrics
        total_expected_revenue = sum(t.total_revenue or 0.0 for t in transactions)
        total_actual_revenue = sum(e.actual_revenue for e in revenue_entries)
        total_variance = total_actual_revenue - total_expected_revenue
        
        analytics = {
            "summary": {
                "total_expected_revenue": round(total_expected_revenue, 2),
                "total_actual_revenue": round(total_actual_revenue, 2),
                "total_variance": round(total_variance, 2),
                "variance_percentage": round((total_variance / total_expected_revenue * 100) if total_expected_revenue > 0 else 0, 2),
            },
            "material_analysis": {}
        }
        
        # Material analysis
        material_analysis = {}
        for entry in revenue_entries:
            mat_type = entry.transaction.material_type if entry.transaction else "Unknown"
            if mat_type not in material_analysis:
                material_analysis[mat_type] = {"actual_revenue": 0.0}
            material_analysis[mat_type]["actual_revenue"] += entry.actual_revenue
        
        analytics["material_analysis"] = material_analysis
        
        text = f"💰 *Revenue Analytics*\n\n"
        summary = analytics.get('summary', {})
        text += f"*Total Expected:* {format_currency(summary.get('total_expected_revenue', 0))}\n"
        text += f"*Total Actual:* {format_currency(summary.get('total_actual_revenue', 0))}\n"
        text += f"*Variance:* {format_currency(summary.get('total_variance', 0))}\n"
        text += f"*Variance %:* {summary.get('variance_percentage', 0):.1f}%\n\n"
        
        # Material analysis
        mat_analysis = analytics.get('material_analysis', {})
        if mat_analysis:
            text += "*Material Analysis:*\n"
            for mat, data in list(mat_analysis.items())[:5]:
                text += f"• {mat}: {format_currency(data.get('actual_revenue', 0))}\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")
    finally:
        db.close()

# Similar handlers for cost entries...
async def cost_entry_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start cost entry creation"""
    await update.message.reply_text(
        "💸 *Create Cost Entry*\n\n"
        "Enter transaction ID:",
        parse_mode='Markdown'
    )
    return WAITING_COST_TRANSACTION_ID

async def handle_cost_transaction_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle transaction ID for cost entry"""
    try:
        transaction_id = int(update.message.text.strip())
    except ValueError:
        await update.message.reply_text("❌ Invalid transaction ID.")
        return WAITING_COST_TRANSACTION_ID
    
    db = SessionLocal()
    try:
        transaction = await sync_to_async(db.query(WasteTransaction).filter(
            WasteTransaction.id == transaction_id
        ).first)()
        
        if not transaction:
            await update.message.reply_text(f"❌ Transaction {transaction_id} not found.")
            db.close()
            return WAITING_COST_TRANSACTION_ID
        
        context.user_data['cost_transaction_id'] = transaction_id
        await update.message.reply_text(
            f"Transaction found:\n"
            f"Material: {transaction.material_type}\n"
            f"Expected Cost: {format_currency(transaction.disposal_cost or 0)}\n\n"
            "Enter actual cost amount:"
        )
    finally:
        db.close()
    
    return WAITING_COST_AMOUNT

async def handle_cost_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle cost amount and create entry"""
    try:
        actual_cost = float(update.message.text.strip())
        if actual_cost < 0:
            raise ValueError("Cost cannot be negative")
    except ValueError:
        await update.message.reply_text("❌ Invalid amount.")
        return WAITING_COST_AMOUNT
    
    db = SessionLocal()
    try:
        transaction = await sync_to_async(db.query(WasteTransaction).filter(
            WasteTransaction.id == context.user_data['cost_transaction_id']
        ).first)()
        
        expected_cost = transaction.disposal_cost or 0.0
        cost_variance = actual_cost - expected_cost
        
        cost_entry = CostEntry(
            transaction_id=context.user_data['cost_transaction_id'],
            company_id=transaction.company_id,
            actual_cost=actual_cost,
            expected_cost=expected_cost,
            cost_variance=cost_variance,
            recorded_by=f"telegram_{update.effective_user.id}"
        )
        
        await sync_to_async(db.add)(cost_entry)
        await sync_to_async(db.commit)()
        await sync_to_async(db.refresh)(cost_entry)
        
        text = f"✅ *Cost Entry Created!*\n\n"
        text += f"*Entry ID:* {cost_entry.id}\n"
        text += f"*Actual Cost:* {format_currency(actual_cost)}\n"
        text += f"*Expected Cost:* {format_currency(expected_cost)}\n"
        text += f"*Variance:* {format_currency(cost_variance)}\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
        context.user_data.clear()
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")
        db.rollback()
    finally:
        db.close()
    
    return ConversationHandler.END

async def cost_analytics_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get cost analytics"""
    if not context.args:
        await update.message.reply_text("Usage: /cost_analytics <company_id> [start_date] [end_date]")
        return
    
    company_id = context.args[0]
    start_date = None
    end_date = None
    
    if len(context.args) >= 2:
        try:
            start_date = datetime.strptime(context.args[1], "%Y-%m-%d")
        except ValueError:
            pass
    
    if len(context.args) >= 3:
        try:
            end_date = datetime.strptime(context.args[2], "%Y-%m-%d")
            end_date = end_date.replace(hour=23, minute=59, second=59)
        except ValueError:
            pass
    
    db = SessionLocal()
    try:
        from sqlalchemy import and_
        
        # Parse dates
        if not end_date:
            end_date = datetime.now()
        if not start_date:
            start_date = end_date - timedelta(days=30)
        
        # Get transactions
        transactions = await sync_to_async(list)(db.query(WasteTransaction).filter(
            and_(
                WasteTransaction.company_id == company_id,
                WasteTransaction.transaction_date >= start_date,
                WasteTransaction.transaction_date <= end_date
            )
        ).all())
        
        # Get cost entries
        cost_entries = await sync_to_async(list)(db.query(CostEntry).filter(
            and_(
                CostEntry.company_id == company_id,
                CostEntry.cost_date >= start_date,
                CostEntry.cost_date <= end_date
            )
        ).all())
        
        # Calculate metrics
        total_expected_cost = sum(t.disposal_cost or 0.0 for t in transactions)
        total_actual_cost = sum(e.actual_cost for e in cost_entries)
        total_variance = total_actual_cost - total_expected_cost
        
        # Cost breakdown
        disposal_total = sum(e.disposal_cost or 0.0 for e in cost_entries)
        transport_total = sum(e.transportation_cost or 0.0 for e in cost_entries)
        processing_total = sum(e.processing_cost or 0.0 for e in cost_entries)
        other_total = sum(e.other_costs or 0.0 for e in cost_entries)
        
        analytics = {
            "summary": {
                "total_expected_cost": round(total_expected_cost, 2),
                "total_actual_cost": round(total_actual_cost, 2),
                "total_variance": round(total_variance, 2),
            },
            "cost_breakdown": {
                "disposal": round(disposal_total, 2),
                "transportation": round(transport_total, 2),
                "processing": round(processing_total, 2),
                "other": round(other_total, 2),
            }
        }
        
        text = f"💸 *Cost Analytics*\n\n"
        summary = analytics.get('summary', {})
        text += f"*Total Expected:* {format_currency(summary.get('total_expected_cost', 0))}\n"
        text += f"*Total Actual:* {format_currency(summary.get('total_actual_cost', 0))}\n"
        text += f"*Variance:* {format_currency(summary.get('total_variance', 0))}\n\n"
        
        # Cost breakdown
        breakdown = analytics.get('cost_breakdown', {})
        if breakdown:
            text += "*Cost Breakdown:*\n"
            text += f"Disposal: {format_currency(breakdown.get('disposal', 0))}\n"
            text += f"Transportation: {format_currency(breakdown.get('transportation', 0))}\n"
            text += f"Processing: {format_currency(breakdown.get('processing', 0))}\n"
            text += f"Other: {format_currency(breakdown.get('other', 0))}\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")
    finally:
        db.close()

# ==================== COLLECTION POINTS ====================

async def collection_points_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List collection points"""
    if not context.args:
        await update.message.reply_text("Usage: /collection_points <company_id>")
        return
    
    company_id = context.args[0]
    db = SessionLocal()
    try:
        points = await sync_to_async(list)(db.query(CollectionPoint).filter(
            CollectionPoint.company_id == company_id,
            CollectionPoint.is_active == True
        ).all())
        
        if not points:
            await update.message.reply_text(f"No collection points found for company `{company_id}`.", parse_mode='Markdown')
            return
        
        text = f"📍 *Collection Points*\n\n"
        for cp in points:
            text += f"*{cp.name}*\n"
            text += f"ID: {cp.id}\n"
            text += f"Location: {cp.location}\n\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    finally:
        db.close()

async def create_collection_point_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start collection point creation"""
    if not context.args:
        await update.message.reply_text("Usage: /create_collection_point <company_id>")
        return ConversationHandler.END
    
    company_id = context.args[0]
    db = SessionLocal()
    try:
        company = await sync_to_async(db.query(Company).filter(Company.id == company_id).first)()
        if not company:
            await update.message.reply_text(f"❌ Company `{company_id}` not found.", parse_mode='Markdown')
            db.close()
            return ConversationHandler.END
    finally:
        db.close()
    
    context.user_data['cp_company_id'] = company_id
    await update.message.reply_text("Enter collection point name:")
    return WAITING_COLLECTION_POINT_NAME

async def handle_collection_point_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle collection point name"""
    context.user_data['cp_name'] = update.message.text.strip()
    await update.message.reply_text("Enter collection point location:")
    return WAITING_COLLECTION_POINT_LOCATION

async def handle_collection_point_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle collection point location and create"""
    location = update.message.text.strip()
    
    db = SessionLocal()
    try:
        cp = CollectionPoint(
            company_id=context.user_data['cp_company_id'],
            name=context.user_data['cp_name'],
            location=location
        )
        
        await sync_to_async(db.add)(cp)
        await sync_to_async(db.commit)()
        await sync_to_async(db.refresh)(cp)
        
        text = f"✅ *Collection Point Created!*\n\n"
        text += f"*Name:* {cp.name}\n"
        text += f"*ID:* {cp.id}\n"
        text += f"*Location:* {cp.location}\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
        context.user_data.clear()
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")
        db.rollback()
    finally:
        db.close()
    
    return ConversationHandler.END

# ==================== MAIN APPLICATION ====================

def main():
    """Main function to start the bot"""
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        print("ERROR: TELEGRAM_BOT_TOKEN not found in environment variables!")
        print("Please set TELEGRAM_BOT_TOKEN in your .env file")
        sys.exit(1)
    
    # Initialize database - create all tables if they don't exist
    print("Initializing database...")
    try:
        Base.metadata.create_all(bind=engine)
        print("[OK] Database tables initialized")
    except Exception as e:
        print(f"[WARNING] Database initialization error: {e}")
        print("Continuing anyway...")
    
    # Create application
    application = Application.builder().token(token).build()
    
    # Add command handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("cancel", cancel_command))
    
    # Company management
    application.add_handler(CommandHandler("companies", list_companies_command))
    application.add_handler(CommandHandler("company_info", company_info_command))
    
    company_conv = ConversationHandler(
        entry_points=[CommandHandler("create_company", create_company_start)],
        states={
            WAITING_COMPANY_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_company_id)],
            WAITING_COMPANY_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_company_name)],
            WAITING_COMPANY_LOCATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_company_location)],
            WAITING_COMPANY_INDUSTRY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_company_industry)],
        },
        fallbacks=[CommandHandler("cancel", cancel_command)]
    )
    application.add_handler(company_conv)
    
    # Transaction management
    application.add_handler(CommandHandler("transactions", transactions_command))
    
    transaction_conv = ConversationHandler(
        entry_points=[CommandHandler("transaction", transaction_start)],
        states={
            WAITING_TRANSACTION_MATERIAL: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_transaction_company)],
            WAITING_TRANSACTION_CATEGORY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_transaction_material)],
            WAITING_TRANSACTION_QUANTITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_transaction_category)],
            WAITING_TRANSACTION_COLLECTION_POINT: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_transaction_quantity)],
            WAITING_TRANSACTION_QUALITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_transaction_collection_point)],
        },
        fallbacks=[CommandHandler("cancel", cancel_command)],
        name="transaction_creation"
    )
    application.add_handler(transaction_conv)
    
    # Bulk transaction conversation
    bulk_transaction_conv = ConversationHandler(
        entry_points=[CommandHandler("bulk_transaction", bulk_transaction_start)],
        states={
            WAITING_BULK_COMPANY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_bulk_company)],
            WAITING_BULK_TRANSACTIONS: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_bulk_transactions)],
        },
        fallbacks=[CommandHandler("cancel", cancel_command), CommandHandler("done", handle_bulk_transactions)],
        name="bulk_transaction"
    )
    application.add_handler(bulk_transaction_conv)
    
    # Financial reports - direct command handler handles args, conversation handler for step-by-step
    # Add conversation handler FIRST so it can handle step-by-step flow
    report_conv = ConversationHandler(
        entry_points=[CommandHandler("report", report_start)],
        states={
            WAITING_REPORT_COMPANY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_report_company)],
            WAITING_REPORT_START_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_report_start_date)],
            WAITING_REPORT_END_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_report_end_date)],
        },
        fallbacks=[CommandHandler("cancel", cancel_command)],
        name="report_generation"
    )
    application.add_handler(report_conv)
    
    # Add direct command handler AFTER - it will handle cases with args
    # Note: This will only trigger if conversation handler doesn't match (which shouldn't happen for /report)
    # Actually, let's remove this and fix report_start to handle both cases properly
    application.add_handler(CommandHandler("pdf_report", pdf_report_command))
    application.add_handler(CommandHandler("analysis", analysis_command))
    application.add_handler(CommandHandler("dashboard", dashboard_command))
    
    # Analytics
    application.add_handler(CommandHandler("trends", trends_command))
    application.add_handler(CommandHandler("forecast", forecast_command))
    application.add_handler(CommandHandler("optimizations", optimizations_command))
    
    # Revenue entries
    revenue_conv = ConversationHandler(
        entry_points=[CommandHandler("revenue_entry", revenue_entry_start)],
        states={
            WAITING_REVENUE_TRANSACTION_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_revenue_transaction_id)],
            WAITING_REVENUE_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_revenue_amount)],
        },
        fallbacks=[CommandHandler("cancel", cancel_command)]
    )
    application.add_handler(revenue_conv)
    application.add_handler(CommandHandler("revenue_analytics", revenue_analytics_command))
    
    # Cost entries
    cost_conv = ConversationHandler(
        entry_points=[CommandHandler("cost_entry", cost_entry_start)],
        states={
            WAITING_COST_TRANSACTION_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_cost_transaction_id)],
            WAITING_COST_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_cost_amount)],
        },
        fallbacks=[CommandHandler("cancel", cancel_command)]
    )
    application.add_handler(cost_conv)
    application.add_handler(CommandHandler("cost_analytics", cost_analytics_command))
    
    # Collection points
    application.add_handler(CommandHandler("collection_points", collection_points_command))
    
    cp_conv = ConversationHandler(
        entry_points=[CommandHandler("create_collection_point", create_collection_point_start)],
        states={
            WAITING_COLLECTION_POINT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_collection_point_name)],
            WAITING_COLLECTION_POINT_LOCATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_collection_point_location)],
        },
        fallbacks=[CommandHandler("cancel", cancel_command)]
    )
    application.add_handler(cp_conv)
    
    # Add handler for plain text messages (catch-all, should be last, but before error handler)
    # This will catch messages that don't match any conversation state
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND & ~filters.Regex('^/'), handle_plain_text))
    
    # Add error handler
    async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Log the error and send a message to the user"""
        import traceback
        error_msg = f"Exception while handling an update: {context.error}"
        print(error_msg)
        traceback.print_exc()
        
        # Try to send error message to user if update exists
        if update and isinstance(update, Update) and update.effective_chat:
            try:
                await update.effective_message.reply_text(
                    "❌ Sorry, an error occurred. Please try again or use /cancel to start over."
                )
            except:
                pass  # If we can't send error message, just log it
    
    application.add_error_handler(error_handler)
    
    # Start bot
    print("=" * 60)
    print("Financial Ledger Telegram Bot Starting...")
    print("=" * 60)
    print("Bot is running! Send /start to your bot on Telegram.")
    print("Press Ctrl+C to stop")
    print("=" * 60)
    
    application.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()

