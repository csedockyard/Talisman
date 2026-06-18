import os
import json
import time
from datetime import datetime
import warnings

warnings.filterwarnings("ignore", category=UserWarning)

# Import the tools we built yesterday
from tools.data_tools import get_macro_data
from agents.geopolitics_agent import geopolitics_agent
from agents.synthesis_agent import run_synthesis

GOVERNOR_PROMPT = """You are the Horizon 4 Global Macro Governor for a quantitative fund.
You are reviewing live global financial data and breaking geopolitical news.

Your MANDATE: Dictate the global risk environment AND generate the dynamic quantitative parameters for the Horizon 3 stock screener.

Rules for Screener Parameters:
1. If market is Bullish/Risk-On: Lower min_volume_surge (e.g., 1.3), expand RSI bounds (oversold: 45, overbought: 65) to catch more setups.
2. If market is Choppy/Cautious: Demand stricter math. Raise min_volume_surge (e.g., 2.0), tighten RSI bounds (oversold: 30, overbought: 75).
3. If CAPITAL_PRESERVATION: Parameters don't matter, veto will halt trading.

Respond ONLY with valid JSON in this exact format, no markdown wrapping:
{
    "global_state": "RISK_ON | CAUTIOUS | CAPITAL_PRESERVATION",
    "market_regime": "[Brief description]",
    "geopolitical_status": "[Brief description]",
    "veto_active": false,
    "screener_parameters": {
        "min_volume_surge_multiplier": 1.5,
        "oversold_rsi_threshold": 35,
        "overbought_rsi_threshold": 70,
        "min_daily_volume": 750000
    }
}"""

def run_governor():
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] [HORIZON 4] Initiating Global Macro Sweep...")
    
    # 1. Fetch live math and news
    macro_math = get_macro_data()
    geo_news = geopolitics_agent()
    
    payload = f"Macro Math:\n{macro_math}\n\nGeopolitical News:\n{geo_news}"
    
    # 2. Synthesize the State using the fast Flash model
    try:
        raw_response = run_synthesis(
            GOVERNOR_PROMPT,
            "gemini-2.5-flash",
            "", payload, {}, [], [], [], [], "GLOBAL_MACRO", "latest"
        )
        
        # Clean the response to ensure pure JSON
        clean_json = raw_response.replace('```json', '').replace('```', '').strip()
        state_data = json.loads(clean_json)
        
        # Add timestamp
        state_data["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 3. Write to the central state file
        os.makedirs("state", exist_ok=True)
        with open("state/global_macro.json", "w") as f:
            json.dump(state_data, f, indent=4)
            
        print(f"  -> State Updated: {state_data['global_state']} | Veto Active: {state_data['veto_active']}")
        
    except Exception as e:
        print(f"  [ERROR] Governor synthesis failed: {str(e)}")

if __name__ == "__main__":
    # Run once immediately for testing
    run_governor()