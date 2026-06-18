# CHANGE TO THIS
from tools.search_tools import search_multiple

def flows_agent(ticker: str):
    print(f"  [Flows Agent] Analyzing institutional flows for {ticker}...")
    
    queries = [
        f"{ticker} FII DII flows OR institutional holding change",
        f"{ticker} FII selling OR buying pressure",
        f"{ticker} institutional positioning OR shareholding pattern"
    ]
    
    results = search_multiple(queries, max_results_per_query=5)
    return results
