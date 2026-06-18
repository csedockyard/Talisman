import yfinance as yf
import pandas as pd
import numpy as np

def calculate_rsi(df, length=14):
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=length).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=length).mean()
    rs = gain / (loss + 1e-9) # Prevent division by zero
    return 100 - (100 / (1 + rs))

def calculate_macd(df, fast=12, slow=26, signal=9):
    exp1 = df['Close'].ewm(span=fast, adjust=False).mean()
    exp2 = df['Close'].ewm(span=slow, adjust=False).mean()
    macd = exp1 - exp2
    macd_signal = macd.ewm(span=signal, adjust=False).mean()
    return macd, macd_signal

def calculate_bollinger_bands(df, length=20, std_dev=2):
    sma = df['Close'].rolling(window=length).mean()
    rstd = df['Close'].rolling(window=length).std()
    upper = sma + (std_dev * rstd)
    lower = sma - (std_dev * rstd)
    pct_b = (df['Close'] - lower) / (upper - lower)
    return upper, lower

def calculate_obv(df):
    # On-Balance Volume: Adds volume on up days, subtracts on down days. Tracks smart money.
    obv = (np.sign(df['Close'].diff()) * df['Volume']).fillna(0).cumsum()
    return obv

def calculate_atr(df, length=14):
    high_low = df['High'] - df['Low']
    high_close = np.abs(df['High'] - df['Close'].shift())
    low_close = np.abs(df['Low'] - df['Close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = ranges.max(axis=1)
    return true_range.rolling(window=length).mean()

def get_technical_data(ticker: str):
    try:
        df = yf.download(ticker, period="1y", progress=False)
        if df.empty:
            return {"error": "No data found"}
        
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[0] for col in df.columns]

        info = yf.Ticker(ticker).info

        df['RSI'] = calculate_rsi(df)
        df['MACD'], df['MACD_Signal'] = calculate_macd(df)
        df['BB_Upper'], df['BB_Lower'], df['Pct_B'] = calculate_bollinger_bands(df)
        df['OBV'] = calculate_obv(df)
        
        # Calculate OBV Slope over last 10 days to see if volume is trending up while price drops
        obv_slope = df['OBV'].iloc[-1] - df['OBV'].iloc[-10]

        latest = df.iloc[-1]
        
        return {
            "price": round(float(latest['Close']), 2),
            "rsi": round(float(latest.get('RSI', 0)), 1),
            "macd": round(float(latest.get('MACD', 0)), 2),
            "bb_upper": round(float(latest.get('BB_Upper', 0)), 2),
            "bb_lower": round(float(latest.get('BB_Lower', 0)), 2),
            "bb_pct_b": round(float(latest.get('Pct_B', 0)), 3), # < 0 is severely oversold, > 1 is overbought
            "obv_10d_trend": "Accumulation (Smart Money Buying)" if obv_slope > 0 else "Distribution (Smart Money Selling)",
            "change_1m": round(float(((latest['Close'] - df['Close'].iloc[-20]) / df['Close'].iloc[-20]) * 100), 1),
            "volume": info.get("volume", "N/A")
        }
    except Exception as e:
        return {"error": str(e)}

def get_macro_data():
    """Fetches global macro metrics and calculates systemic risk for Indian markets."""
    try:
        # Define the global tickers
        tickers = {
            "Nifty50": "^NSEI",
            "IndiaVIX": "^INDIAVIX",
            "SP500": "^GSPC",
            "US_10Y_Yield": "^TNX",
            "Brent_Crude": "BZ=F",
            "USD_INR": "INR=X"
        }
        
        data = {}
        for name, ticker in tickers.items():
            # Fetch last 5 days to calculate short-term trend
            hist = yf.Ticker(ticker).history(period="5d")
            if not hist.empty:
                current_close = round(hist['Close'].iloc[-1], 2)
                prev_close = round(hist['Close'].iloc[-2], 2)
                change_pct = round(((current_close - prev_close) / prev_close) * 100, 2)
                data[name] = {"close": current_close, "change_pct": change_pct}
            else:
                data[name] = {"close": "N/A", "change_pct": "N/A"}

        # Basic Global Regime Logic for Talisman
        regime = "Stable / Risk-On"
        risk_score = 0
        
        # Add risk points for dangerous global conditions
        if data.get("IndiaVIX", {}).get("close", 0) > 18: risk_score += 1
        if data.get("Nifty50", {}).get("change_pct", 0) < -1.0: risk_score += 1
        if data.get("SP500", {}).get("change_pct", 0) < -1.5: risk_score += 1
        if data.get("Brent_Crude", {}).get("change_pct", 0) > 2.0: risk_score += 1
        if data.get("US_10Y_Yield", {}).get("change_pct", 0) > 3.0: risk_score += 1

        if risk_score >= 3:
            regime = "High Volatility / Extreme Caution"
        elif risk_score >= 1:
            regime = "Mixed / Cautious"

        return {
            "global_metrics": data,
            "systemic_risk_score": f"{risk_score}/5",
            "market_regime": regime
        }
    except Exception as e:
        return {"error": f"Global Macro fetch failed: {str(e)}"}
    

def get_fundamental_data(ticker: str):
    """Fetches deep institutional metrics, multiples, and balance sheet data."""
    try:
        tkr = yf.Ticker(ticker)
        info = tkr.info
        
        return {
            "market_cap_bn": round(info.get("marketCap", 0) / 1e9, 2),
            "trailing_pe": info.get("trailingPE", "N/A"),
            "forward_pe": info.get("forwardPE", "N/A"),
            "price_to_book": info.get("priceToBook", "N/A"),
            "revenue_growth_yoy": info.get("revenueGrowth", "N/A"),
            "earnings_growth_yoy": info.get("earningsGrowth", "N/A"),
            "ebitda_margin": info.get("ebitdaMargins", "N/A"),
            "profit_margin": info.get("profitMargins", "N/A"),
            "debt_to_equity": info.get("debtToEquity", "N/A"),
            "operating_cashflow": info.get("operatingCashflow", "N/A"),
            "analyst_target_mean": info.get("targetMeanPrice", "N/A"),
            "analyst_target_high": info.get("targetHighPrice", "N/A"),
            "recommendation_consensus": info.get("recommendationKey", "N/A")
        }
    except Exception as e:
        return {"error": f"Fundamental fetch failed: {str(e)}"}