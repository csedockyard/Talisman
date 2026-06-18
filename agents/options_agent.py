# CHANGE TO THIS
from tools.search_tools import search_multiple

def options_agent(ticker: str):
    print(f"  [Options Agent] Fetching options and microstructure data for {ticker}...")
    
    queries = [
        f"{ticker} options chain OR put call ratio OR PCR",
        f"{ticker} OI buildup OR options open interest",
        f"{ticker} implied volatility OR options activity"
    ]
    
    results = search_multiple(queries, max_results_per_query=5)
    return results
