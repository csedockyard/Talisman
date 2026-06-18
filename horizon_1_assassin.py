import os
import json
from datetime import datetime
import warnings
import time

warnings.filterwarnings("ignore")

# Import the massive multi-agent Brain we built earlier
from research import research_stock

# Mock Portfolio Constants
TOTAL_CAPITAL = 100000.0  # ₹1 Lakh
MAX_RISK_PER_TRADE = 0.05 # 5% allocation per trade

def generate_broker_payload(ticker, action, quantity, price):
    """Formats the order perfectly for a broker API (like Zerodha Kite Connect or Upstox)."""
    return {
        "variety": "regular",
        "tradingsymbol": ticker.replace(".NS", ""),
        "exchange": "NSE",
        "transaction_type": action,
        "order_type": "MARKET",
        "quantity": quantity,
        "price": price, # Optional for LIMIT orders
        "product": "CNC", # Cash and Carry (Delivery)
        "validity": "DAY"
    }

def run_assassin():
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] [HORIZON 1] The Assassin is awake.")
    
    # 1. Final Safety Check (The Veto)
    try:
        with open("state/global_macro.json", "r") as f:
            gov_state = json.load(f)
            if gov_state.get("veto_active", False):
                print("  [CRITICAL HALT] Global Macro Veto is ACTIVE. All executions aborted.")
                return
    except FileNotFoundError:
        pass

    # 2. Load the approved targets
    try:
        with open("state/prioritized_targets.json", "r") as f:
            execution_data = json.load(f)
    except FileNotFoundError:
        print("  [ERROR] No prioritized_targets.json found. Run Horizon 2 first.")
        return

    targets = execution_data.get("approved_targets", [])
    if not targets:
        print("  [HORIZON 1] No approved targets available. Standing down.")
        return

    executed_orders = []

    # 3. Fire the Dual-Engine AI at the survivors
    for target in targets:
        ticker = target['ticker']
        current_price = target['trigger_price']
        
        print(f"\n  -> [ENGAGING TARGET] Initiating Dual-Engine deep analysis on {ticker}...")
        
        # This calls your heavy agents (Pro + Flash)
        ai_report = research_stock(ticker, "latest")
        analysis_text = ai_report['analysis']
        
        # 4. Parse the CIO's final decision
        # We look for the exact string format we commanded the CIO to output
        if "CIO FINAL DECISION: HIGH CONVICTION BUY" in analysis_text or "STAGGERED ACCUMULATION" in analysis_text:
            print(f"     [CIO APPROVED] Green light received for {ticker}.")
            
            # 5. Position Sizing Math
            allocation = TOTAL_CAPITAL * MAX_RISK_PER_TRADE
            quantity = int(allocation / current_price)
            
            if quantity > 0:
                # 6. Generate Broker API Payload
                broker_order = generate_broker_payload(ticker, "BUY", quantity, current_price)
                
                executed_orders.append({
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "ticker": ticker,
                    "order": broker_order,
                    "cio_justification": "Parsed from deep analysis."
                })
                print(f"     [ORDER ROUTED] {quantity} shares of {ticker} queued for execution.")
            else:
                print(f"     [ORDER FAILED] Capital allocation too small to buy 1 share of {ticker}.")
        else:
            print(f"     [CIO ABORTED] CIO rejected {ticker} after deep analysis.")
        print("     [API COOL DOWN] Pausing for 5 seconds to prevent Resource Exhaustion...")
        time.sleep(5)

    # 7. Log the day's trades
    if executed_orders:
        os.makedirs("logs", exist_ok=True)
        log_file = f"logs/executions_{datetime.now().strftime('%Y%m%d')}.json"
        
        with open(log_file, "w") as f:
            json.dump(executed_orders, f, indent=4)
        print(f"\n  [HORIZON 1 COMPLETE] {len(executed_orders)} orders generated and logged to {log_file}.")
        bridge_executions_to_ledger(log_file)
    else:
        print(f"\n  [HORIZON 1 COMPLETE] No trades executed today.")


if __name__ == "__main__":
    run_assassin()

def bridge_executions_to_ledger(execution_file):
    """
    Intercepts the CIO's daily execution log and automatically routes 
    the acquired assets into the active portfolio for Horizon 4 tracking.
    """
    print("\n[ROUTING] Bridging executed trades to Active Portfolio Ledger...")
    PORTFOLIO_FILE = "state/active_portfolio.json"
    
    # 1. Load the executed trades from today's log
    try:
        with open(execution_file, "r") as f:
            executions = json.load(f)
    except FileNotFoundError:
        print(f"  [ERROR] Execution log {execution_file} not found. Bridge failed.")
        return

    if not executions:
        print("  [ROUTING] No executions to bridge today.")
        return

    # 2. Load the current portfolio (or initialize an empty one)
    portfolio = []
    if os.path.exists(PORTFOLIO_FILE):
        try:
            with open(PORTFOLIO_FILE, "r") as f:
                portfolio = json.load(f)
        except json.JSONDecodeError:
            pass # If file is empty or corrupted, start fresh

    # Create a quick map of currently held tickers to prevent duplicate entries
    held_tickers = {pos['ticker']: pos for pos in portfolio}
    
    added_count = 0
    today_date = datetime.now().strftime("%Y-%m-%d")

    # 3. Route new trades into the ledger
    for trade in executions:
        ticker = trade.get('ticker')
        
        # Depending on how your Horizon 1 JSON is structured, extract price and size
        # Assuming fallback to current_price if execution_price isn't explicitly defined
        entry_price = trade.get('execution_price', trade.get('current_price', 0.0))
        quantity = trade.get('quantity', 0)
        
        if not ticker or quantity == 0:
            continue
            
        if ticker not in held_tickers:
            new_position = {
                "ticker": ticker,
                "entry_price": round(float(entry_price), 2),
                "quantity": quantity,
                "entry_date": today_date,
                "highest_price_since_entry": round(float(entry_price), 2)
            }
            portfolio.append(new_position)
            held_tickers[ticker] = new_position
            added_count += 1
            print(f"  -> [LEDGER UPDATED] Added {quantity} shares of {ticker} at ₹{entry_price}")

    # 4. Save the unified ledger
    if added_count > 0:
        os.makedirs("state", exist_ok=True)
        with open(PORTFOLIO_FILE, "w") as f:
            json.dump(portfolio, f, indent=4)
        print(f"  [SUCCESS] {added_count} new assets successfully routed to Horizon 4 Risk Tracking.")
    else:
        print("  [ROUTING] No new unique assets added to the ledger.")
    