from tools.data_tools import get_technical_data

def technical_agent(ticker: str):
    print(f"  [Technical Agent] Fetching technical indicators for {ticker}...")
    return get_technical_data(ticker)
