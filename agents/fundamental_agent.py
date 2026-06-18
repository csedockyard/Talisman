from tools.data_tools import get_fundamental_data

def fundamental_agent(ticker: str):
    print(f"  [Fundamental Agent] Pulling deep balance sheet and valuation metrics for {ticker}...")
    return get_fundamental_data(ticker)