from tools.data_tools import get_macro_data

def macro_agent():
    print("  [Macro Agent] Assessing broader market regime (Nifty 50 & VIX)...")
    return get_macro_data()