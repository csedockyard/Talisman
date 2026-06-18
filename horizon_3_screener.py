import os
import json
import numpy as np
import pandas as pd
from datetime import datetime
import warnings
import logging
from tqdm import tqdm
import concurrent.futures

from nselib import capital_market

# Mute the noisy yfinance "delisted" warnings
logging.getLogger('yfinance').setLevel(logging.CRITICAL)
import yfinance as yf

warnings.filterwarnings("ignore")

def get_dynamic_universe():
    print("  [NETWORK] Connecting to NSE India backend to fetch live ticker master list...")
    try:
        df = capital_market.equity_list()
        raw_symbols = df['SYMBOL'].dropna().tolist()
        # Add .NS back for yfinance
        live_tickers = [f"{str(sym).strip()}.NS" for sym in raw_symbols if str(sym).strip() != '']
        print(f"  [NETWORK SUCCESS] Acquired {len(live_tickers)} active Indian equities.")
        return live_tickers
    except Exception as e:
        print(f"  [FALLBACK] Engaging emergency core universe due to error: {str(e)}")
        return ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS"]

def compute_hurst_exponent(series, max_lag=20):
    try:
        lags = range(2, max_lag)
        tau = [np.sqrt(np.std(np.subtract(series[lag:], series[:-lag]))) for lag in lags]
        poly = np.polyfit(np.log(lags), np.log(tau), 1)
        return float(poly[0] * 2.0)
    except:
        return 0.5 

def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / (loss + 1e-9)
    return 100 - (100 / (1 + rs))

def process_ticker(ticker, min_liquidity):
    """Worker function to process a single ticker cleanly."""
    try:
        # yfinance handles HTTP nicely, so no WebSocket crashes
        df = yf.download(ticker, period="6mo", progress=False)
        
        if df.empty or len(df) < 50:
            return None
            
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[0] for col in df.columns]

        # 1. Base Metrics
        df['RSI'] = calculate_rsi(df['Close'])
        df['Vol_SMA_20'] = df['Volume'].rolling(window=20).mean()
        latest = df.iloc[-1]
        
        if float(latest['Close']) < 20.0 or float(latest['Vol_SMA_20']) < min_liquidity:
            return None

        # 2. FACTOR 1: Cross-Sectional Vol Return Covariance
        log_returns = np.log(df['Close'] / df['Close'].shift(1)).fillna(0)
        vol_delta = (df['Volume'] / df['Vol_SMA_20']).fillna(1)
        covariance_matrix = np.cov(log_returns[-20:], vol_delta[-20:])
        factor_covariance = float(covariance_matrix[0, 1])

        # 3. FACTOR 2: Parkinson Volatility Squeeze
        df['Parkinson'] = np.log(df['High'] / df['Low']) ** 2
        parkinson_vol = np.sqrt(df['Parkinson'].rolling(20).mean() / (4 * np.log(2)))
        current_vol_pct = float((parkinson_vol.iloc[-1] / parkinson_vol.rolling(90).max().iloc[-1]) * 100)

        # 4. FACTOR 3: Structural Trend Persistence
        hurst_val = compute_hurst_exponent(df['Close'].values[-50:])

        # --- BREAKOUT ALPHA SELECTION MATRIX ---
        # volume_surge = float(latest['Volume']) > (1.5 * float(latest['Vol_SMA_20']))
        
        # is_momentum_breakout = (volume_surge and float(latest['RSI']) > 65 and hurst_val > 0.55 and factor_covariance > 0.001)
        # --- BREAKOUT ALPHA SELECTION MATRIX (DIAGNOSTIC MODE) ---
        # Relaxed volume to 1.2x, RSI to 60, Hurst to 0.52, and lowered covariance requirement
        volume_surge = float(latest['Volume']) > (1.2 * float(latest['Vol_SMA_20']))
        
        is_momentum_breakout = (volume_surge and float(latest['RSI']) > 60 and hurst_val > 0.52 and factor_covariance > 0.0005)
        is_oversold_reversion = (float(latest['RSI']) < 30 and current_vol_pct < 25 and hurst_val < 0.45)

        if is_momentum_breakout or is_oversold_reversion:
            setup_type = "MOMENTUM_BREAKOUT" if is_momentum_breakout else "OVERSOLD_REVERSION"
            
            alpha_score = 5.0
            if is_momentum_breakout:
                alpha_score += (hurst_val * 3) + (min(factor_covariance * 1000, 2.0))
            else:
                alpha_score += (40 - float(latest['RSI'])) / 10 + (30 - current_vol_pct) / 10

            result = {
                "ticker": ticker,
                "setup_type": setup_type,
                "trigger_price": round(float(latest['Close']), 2),
                "rsi": round(float(latest['RSI']), 2),
                "volume_surge_multiplier": round(float(latest['Volume'] / latest['Vol_SMA_20']), 2),
                "matrix_metrics": {
                    "hurst_exponent": round(hurst_val, 2),
                    "covariance_alpha": round(factor_covariance, 5),
                    "volatility_compression_pct": round(current_vol_pct, 1),
                    "composite_alpha_score": round(min(alpha_score, 10.0), 2)
                }
            }
            # Use tqdm.write so we don't break the progress bar visual
            tqdm.write(f"  🔥 [MATRIX ACQUIRED] {ticker} | {setup_type} | Alpha Score: {round(alpha_score, 1)}/10")
            return result

        return None
    except Exception:
        return None

def run_screener():
    universe = get_dynamic_universe()
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] [HORIZON 3] Launching Stealth Multithreaded Matrix via yfinance...")
    
    try:
        with open("state/global_macro.json", "r") as f:
            gov_state = json.load(f)
    except FileNotFoundError:
        print("  [ERROR] global_macro.json missing.")
        return

    params = gov_state.get("screener_parameters", {})
    MIN_LIQUIDITY = params.get("min_daily_volume", 500000)

    active_watchlist = []

    print("\n  [SCANNING THE MARKET]")
    # 10 workers is the sweet spot for yfinance. Fast enough, but won't get IP banned.
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(process_ticker, ticker, MIN_LIQUIDITY): ticker for ticker in universe}
        
        # Wrap the completion tracker in tqdm to render the progress bar
        for future in tqdm(concurrent.futures.as_completed(futures), total=len(universe), desc="Crunching Vectors", unit="stock"):
            result = future.result()
            if result:
                active_watchlist.append(result)

    # Write to State
    os.makedirs("state", exist_ok=True)
    with open("state/active_watchlist.json", "w") as f:
        json.dump({
            "scan_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "targets": active_watchlist
        }, f, indent=4)
        
    print(f"\n  [HORIZON 3 COMPLETE] Matrix isolated {len(active_watchlist)} institutionally backed structures.")

if __name__ == "__main__":
    run_screener()
    