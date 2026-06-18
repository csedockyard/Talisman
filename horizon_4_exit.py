import os
import json
import warnings
import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime

warnings.filterwarnings("ignore")

PORTFOLIO_FILE = "state/active_portfolio.json"
ATR_MULTIPLIER = 2.5 # Institutional standard for swing momentum

def calculate_atr(df, period=14):
    """Calculates Average True Range using pandas for volatility measurement."""
    high_low = df['High'] - df['Low']
    high_close = np.abs(df['High'] - df['Close'].shift())
    low_close = np.abs(df['Low'] - df['Close'].shift())
    
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    return true_range.rolling(period).mean()

def run_exit_engine():
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] [HORIZON 4] Activating The Risk Manager...")
    
    if not os.path.exists(PORTFOLIO_FILE):
        print("  [ERROR] active_portfolio.json not found in state directory.")
        return
        
    with open(PORTFOLIO_FILE, "r") as f:
        portfolio = json.load(f)
        
    updated_portfolio = []
    
    for pos in portfolio:
        ticker = pos['ticker']
        entry_price = float(pos['entry_price'])
        high_water_mark = float(pos.get('highest_price_since_entry', entry_price))
        
        print(f"  -> Computing ATR Volatility Chandelier for {ticker}...")
        
        try:
            # Download recent data to calculate accurate ATR
            df = yf.download(ticker, period="3mo", progress=False)
            if df.empty:
                print(f"     [WARNING] Could not fetch data for {ticker}.")
                updated_portfolio.append(pos)
                continue
            
            current_price = float(df['Close'].iloc[-1].item() if isinstance(df['Close'].iloc[-1], pd.Series) else df['Close'].iloc[-1])
            
            # Calculate ATR
            df['ATR'] = calculate_atr(df, 14)
            current_atr = float(df['ATR'].iloc[-1].item() if isinstance(df['ATR'].iloc[-1], pd.Series) else df['ATR'].iloc[-1])
            
            # 1. Update High Water Mark (For Trailing)
            if current_price > high_water_mark:
                high_water_mark = current_price
                
            # 2. Calculate Trailing Stop (Dynamic Brake)
            trailing_stop = high_water_mark - (current_atr * ATR_MULTIPLIER)
            
            # 3. Calculate Hard Stop (Bleed Cutter: Max -12% allowed from entry regardless of ATR)
            hard_stop = entry_price * 0.88
            
            # The active stop is whichever is higher. 
            # If stock drops fast early, hard stop saves us. If stock moons, trailing stop locks profit.
            active_stop = max(trailing_stop, hard_stop)
            pnl_pct = ((current_price - entry_price) / entry_price) * 100
            
            # Verdict Logic
            action = "HOLD"
            if current_price < active_stop:
                action = "SELL"
                print(f"     🚨 [SELL INITIATED] {ticker} | Structural support broken. Active Stop: ₹{active_stop:.2f}")
            else:
                print(f"     ✅ [HOLD] {ticker} | PnL: {pnl_pct:+.2f}% | Stop Loss trailing at: ₹{active_stop:.2f}")
            
            # Update state dictionary
            pos['current_price'] = round(current_price, 2)
            pos['highest_price_since_entry'] = round(high_water_mark, 2)
            pos['active_stop_loss'] = round(active_stop, 2)
            pos['action'] = action
            
            updated_portfolio.append(pos)
            
        except Exception as e:
            print(f"     [ERROR] Processing {ticker}: {e}")
            updated_portfolio.append(pos)
            
    # Write updated positions back to state
    with open(PORTFOLIO_FILE, "w") as f:
        json.dump(updated_portfolio, f, indent=4)
        
    print("\n  [HORIZON 4 COMPLETE] Portfolio Ledger updated. Risk managed.")

if __name__ == "__main__":
    run_exit_engine()