import os
import json
from datetime import datetime
import warnings

warnings.filterwarnings("ignore")

# Import our Horizon engines
from horizon_4_governor import run_governor
from horizon_3_screener import run_screener
from horizon_2_filter import run_watchlist_filter
from horizon_1_assassin import run_assassin

def load_portfolio():
    try:
        with open("state/portfolio.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        print("[Controller Error] portfolio.json missing! Re-initializing template.")
        return {"account": {"available_cash": 100000.0}}

def run_talisman_pipeline():
    print("=" * 60)
    print(f"STARTING FULL AUTONOMOUS PIPELINE RUN: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # Load live cash status to display at launch
    portfolio = load_portfolio()
    cash = portfolio["account"]["available_cash"]
    print(f"[PORTFOLIO STATUS] Available Trading Capital: ₹{cash:,.2f}")

    # ---- HORIZON 4: GLOBAL GOVERNOR ----
    # run_governor()
    
    try:
        with open("state/global_macro.json", "r") as f:
            macro_state = json.load(f)
    except FileNotFoundError:
        pass # Handle gracefully if file doesn't exist
    
    # if macro_state.get("veto_active", False):
    #     print("\n[PIPELINE HALTED] Horizon 4 Veto triggered. Exiting safe.")
    #     return

    # ---- HORIZON 3: MULTI-CAP SCREENER ----
    run_screener()

    # ---- HORIZON 2: CATALYST FILTER ----
    run_watchlist_filter()

    # ---- HORIZON 1: TARGET ASSASSIN ----
    # Re-verify cash limits in portfolio right before execution triggers
    print(f"\n[PRE-FLIGHT] Verifying final cash liquidity...")
    if cash < 5000:
        print("[ABORT] Insufficient cash reserves to back an order allocation tier.")
        return
        
    run_assassin()

    # =========================================================================
    # THE ROUTING BRIDGE: Executions -> Active Portfolio Vault
    # =========================================================================
    print("\n[ROUTING] Bridging executed trades to Active Portfolio Ledger...")
    
    today_str = datetime.now().strftime("%Y%m%d")
    execution_log_path = f"logs/executions_{today_str}.json"
    portfolio_path = "state/active_portfolio.json"

    if os.path.exists(execution_log_path):
        with open(execution_log_path, "r") as f:
            todays_trades = json.load(f)
            
        if todays_trades:
            # Load existing portfolio
            # Load existing portfolio safely
            portfolio_data = {"positions": []}
            if os.path.exists(portfolio_path):
                try:
                    with open(portfolio_path, "r") as f:
                        loaded_data = json.load(f)
                        # Handle if JSON is a dictionary
                        if isinstance(loaded_data, dict):
                            portfolio_data = loaded_data
                        # Handle if JSON was saved as a raw list
                        elif isinstance(loaded_data, list):
                            portfolio_data = {"positions": loaded_data}
                except json.JSONDecodeError:
                    pass

            added_count = 0
            existing_tickers = [pos.get("ticker", "").replace(".NS", "") for pos in portfolio_data.get("positions", [])]

            for trade in todays_trades:
                # Dynamically catch the ticker format
                raw_ticker = trade.get("ticker", trade.get("symbol", ""))
                clean_ticker = raw_ticker.replace(".NS", "")
                
                # Check if it's genuinely a new asset
                if clean_ticker and clean_ticker not in existing_tickers:
                    # Construct the Horizon 4 compatible asset block
                    new_position = {
                        "ticker": f"{clean_ticker}.NS",
                        "entry_price": trade.get("execution_price", trade.get("price", 0.0)),
                        "quantity": trade.get("quantity", trade.get("shares", 0)),
                        "entry_date": datetime.now().strftime("%Y-%m-%d"),
                        "setup": trade.get("setup_type", "MOMENTUM_BREAKOUT")
                    }
                    portfolio_data["positions"].append(new_position)
                    existing_tickers.append(clean_ticker)
                    added_count += 1
                    print(f"  [VAULT ADDITION] Secured {new_position['quantity']} shares of {new_position['ticker']} at ₹{new_position['entry_price']}")

            # Save the updated portfolio
            if added_count > 0:
                with open(portfolio_path, "w") as f:
                    json.dump(portfolio_data, f, indent=4)
                print(f"  [ROUTING COMPLETE] {added_count} new assets successfully secured in the vault.")
            else:
                print("  [ROUTING] No new unique assets added to the ledger.")
        else:
            print("  [ROUTING] Execution log is empty. Nothing to bridge.")
    else:
         print("  [ROUTING] No execution log found for today.")

    print("\n" + "=" * 60)
    print("AUTONOMOUS PIPELINE CYCLE RUN COMPLETE.")
    print("=" * 60)

if __name__ == "__main__":
    run_talisman_pipeline()